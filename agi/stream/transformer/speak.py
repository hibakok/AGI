# -*- coding: utf-8 -*-
"""ГОЛОС БАШНИ: порождение продолжения силами одной модели. Этап 510.

Вход — Башня (Tower), окно номерами СТРОК (слова ниже vocab_max — свои номера,
куски подслов — vocab_max + номер куска, END_ID — конец реплики), потолок длины
и строка конца; выход — (строки продолжения, вероятность каждой, был ли конец);
функция — дать обучаемой модели собственный голос: она говорит то, что выучила,
а не только сверяется с учителем дословно (этап 490).

Правило: на каждом шаге прямой ход по всему окну даёт вероятности всех живых
строк; выбирается самая вероятная (аргмакс — без случайности: уверенность
измеряется честно, повтор проверяет вызывающий). Конец — строка stop или
потолок. Кэша ключей нет: окно короткое (ctx), шаг дешёвый (миллисекунды).

Кирпичики: speak (Башня, окно строк, потолок, стоп-строка -> продолжение).
"""
from __future__ import annotations

from array import array
from typing import List, Tuple


def speak(tower, rows: array, limit: int, stop: int) -> Tuple[array, List[float], bool]:
    """Породить продолжение окна rows (жадно, аргмакс) до строки stop или limit строк.
    -> (строки продолжения, вероятности, был ли конец)."""
    ctx = tower.cfg.ctx
    window = array("q", rows[-ctx:]) if len(rows) > ctx else array("q", rows)
    out, probs = array("q"), []
    if not len(window):
        return out, probs, False
    for _ in range(max(0, limit)):
        each = tower.probs_last(window)                 # вероятности живых строк после окна
        best, top = 0, each[0]
        for row in range(1, tower.live):
            if each[row] > top:
                best, top = row, each[row]
        out.append(best)
        probs.append(top)
        if best == stop:
            return out, probs, True
        window.append(best)
        if len(window) > ctx:
            del window[0]
    return out, probs, False
