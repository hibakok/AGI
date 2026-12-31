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

Заданные первые строки (этап 525): lead — строки, с которых продолжение обязано
начаться (альтернатива жадному началу); их вероятности читаются из хода, где они
выбраны, дальше — жадно. Так голос Башни предлагает ФОРМЫ, а не одно продолжение.

Кирпичики: _best (вероятности -> номер и вес сильнейшей строки), _push (окно, строка ->
вероятности следующей строки: одна позиция поверх кэша, полное окно — сдвиг и полный ход),
speak (Башня, окно строк, потолок, стоп-строка, заданные первые строки -> продолжение).
"""
from __future__ import annotations

from array import array
from typing import List, Optional, Tuple


def _best(each: list[float], live: int) -> Tuple[int, float]:
    """Сильнейшая строка среди живых: -> (номер, вероятность). max и index — циклы уровня C."""
    top = max(each[:live])
    return each.index(top, 0, live), top


def _push(tower, window: array, row: int) -> list:
    """Строка row — в окно; -> вероятности следующей строки (есть место — одна позиция поверх
    кэша ключей; окно полно — сдвиг на токен и полный ход)."""
    if len(window) >= tower.cfg.ctx:
        window.append(row)
        del window[0]
        return tower.probs_last(window)
    window.append(row)
    return tower.decode(row, len(window) - 1)


def speak(tower, rows: array, limit: int, stop: int, lead: Optional[array] = None) -> Tuple[array, List[float], bool]:
    """Породить продолжение окна rows до строки stop или limit строк; lead — заданные первые
    строки (этап 525), далее жадно (аргмакс). -> (строки продолжения, вероятности, был ли конец)."""
    ctx = tower.cfg.ctx
    window = array("q", rows[-ctx:]) if len(rows) > ctx else array("q", rows)
    out, probs = array("q"), []
    if not len(window):
        return out, probs, False
    each = tower.probs_last(window)                 # первый токен: полный ход — он же заполняет кэш ключей
    for row in list(lead or ()):                    # заданное начало альтернативы: вероятность — из хода, где она могла быть выбрана
        best, top = int(row), each[min(int(row), len(each) - 1)]
        out.append(best)
        probs.append(top)
        if best == stop:
            return out, probs, True
        each = _push(tower, window, best)
    for _ in range(max(0, limit - len(lead or ()))):
        best, top = _best(each, tower.live)
        out.append(best)
        probs.append(top)
        if best == stop:
            return out, probs, True
        each = _push(tower, window, best)
    return out, probs, False
