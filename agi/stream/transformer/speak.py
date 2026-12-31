# -*- coding: utf-8 -*-
"""ГОЛОС БАШНИ: порождение продолжения силами одной модели. Этап 510; кэш ключей — этап 511.

Вход — Башня (Tower), окно номерами СТРОК (слова ниже vocab_max — свои номера,
куски подслов — vocab_max + номер куска, END_ID — конец реплики), потолок длины
и строка конца; выход — (строки продолжения, вероятность каждой, был ли конец);
функция — дать обучаемой модели собственный голос: она говорит то, что выучила,
а не только сверяется с учителем дословно (этап 490).

Правило: на каждом шаге прямым ходом получаем вероятности всех живых строк;
выбирается самая вероятная (аргмакс — без случайности: уверенность измеряется
честно, повтор проверяет вызывающий). Конец — строка stop или потолок.

Кэш ключей (этап 511): первый токен — полный ход по окну (probs_last), он
заполняет ключи и значения всех позиций; каждый следующий токен — ОДНА позиция
поверх кэша (Tower.decode), а не пересчёт всего окна. Окно заполнено (ctx
строк) — сдвиг на токен и новый полный ход: прежнее правило порождения, но
один раз на ctx токенов, а не на каждом. Порядок и числа те же, что у
пересчёта (проверка этапа 511 сверяет построчно).

Кирпичики: _best (вероятности -> номер и вес сильнейшей строки), speak
(Башня, окно строк, потолок, стоп-строка -> продолжение).
"""
from __future__ import annotations

from array import array
from typing import List, Tuple


def _best(each: list[float], live: int) -> Tuple[int, float]:
    """Сильнейшая строка среди живых: -> (номер, вероятность). max и index — циклы уровня C."""
    top = max(each[:live])
    return each.index(top, 0, live), top


def speak(tower, rows: array, limit: int, stop: int) -> Tuple[array, List[float], bool]:
    """Породить продолжение окна rows (жадно, аргмакс) до строки stop или limit строк.
    -> (строки продолжения, вероятности, был ли конец)."""
    ctx = tower.cfg.ctx
    window = array("q", rows[-ctx:]) if len(rows) > ctx else array("q", rows)
    out, probs = array("q"), []
    if not len(window):
        return out, probs, False
    each = tower.probs_last(window)                 # первый токен: полный ход — он же заполняет кэш ключей
    for _ in range(max(0, limit)):
        best, top = _best(each, tower.live)
        out.append(best)
        probs.append(top)
        if best == stop:
            return out, probs, True
        if len(window) >= ctx:                      # окно полно: сдвиг на токен — кэш заново, один полный ход
            window.append(best)
            del window[0]
            each = tower.probs_last(window)
        else:                                       # есть место: одна позиция поверх кэша
            window.append(best)
            each = tower.decode(best, len(window) - 1)
    return out, probs, False
