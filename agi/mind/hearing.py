# -*- coding: utf-8 -*-
"""Слух ума: звук -> предметы того же потока, что слова (этап 537).

Звук для программы — поток громкости: окно 100 мс, громкость 0..1
(agi/perception/wav.py, Listened). Ум слышит его как несколько предметов:
пять предметов «u:TB» — средняя громкость в каждой из TIME долей записи
(T — доля времени, B — корзина громкости 0..3), и два предмета ритма:
«u:dN» — доля пауз (тихих окон) и «u:cN» — доля смен отрезка (нарастаний и
спадов), корзинами по четвертям. Этап 547: «u:pN» — корзина высоты тона в каждой
доле времени, если декодер измерил частоту. Никаких знаний о звуках: «стук»,
«шум» и ноты различимы только потому, что человек называл записи словами.

Кирпичек: items(listened) -> [(предмет, род 'p')] — предметы звука.
"""
from __future__ import annotations

from typing import List, Tuple

TIME = 5     # на сколько долей по времени делится запись
LOUD = 4     # корзины громкости: тишина … громко
QUARTERS = 4  # корзины долей (паузы, смены)
SILENCE = 0.02  # тише этого окна высота тона не извлекается (совпадает с порогом wav)


def _quarter(part: float) -> str:
    """Доля 0..1 -> номер корзины."""
    return str(min(QUARTERS - 1, int(part * QUARTERS)))


def items(listened) -> List[Tuple[str, str]]:
    """Предметы звука: громкость по долям времени и два признака ритма."""
    levels = list(listened.levels)
    if not levels:
        return []
    out: List[Tuple[str, str]] = []
    span = max(1, -(-len(levels) // TIME))
    for part in range(TIME):
        window = levels[part * span:(part + 1) * span]
        if not window:
            break
        mean = sum(window) / len(window)
        out.append(("u:{}{}".format(part, min(LOUD - 1, int(mean * LOUD))), "p"))
    count = len(levels)
    pitches = listened.pitches
    if pitches and len(pitches) == len(levels):  # этап 547: высота тона; у старых записей поля нет
        for part in range(TIME):
            window = pitches[part * span:(part + 1) * span]
            if window and any(level >= SILENCE for level in levels[part * span:(part + 1) * span]):
                pitch = max(set(window), key=window.count)
                out.append(("u:p" + str(pitch), "p"))
                for neighbor in (pitch - 1, pitch + 1):   # мягкая корзина: близкая высота — общий предмет
                    if 0 <= neighbor < 8:
                        out.append(("u:p" + str(neighbor), "p"))
    out.append(("u:d" + _quarter(len(listened.pauses) / count), "p"))
    out.append(("u:c" + _quarter(max(0, len(listened.segments) - 1) / count), "p"))
    return out
