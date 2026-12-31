# -*- coding: utf-8 -*-
"""Огибающая звука — слова для Потока (этап 518): сам звук как последовательность токенов.

Как и пиксели картинки (perception/pixels.py), звук входит в единую модель не только
рукописными словами признаков («громкий», «ровный»; perception/words.py), но и сам:
огибающая громкости — SIZE отсчётов средней громкости по порядку времени, 16 уровней,
одна шестнадцатеричная цифра на отсчёт, с открывающим словом «звук». Ритм, удары,
нарастания и паузы видны счёту и глубоким взглядам (сон учится «звук -> описание»).

Запись — ДАННЫЕ ЧУВСТВ (core/streammind.hear_sound -> Stream.picture): частотная
таблица словаря и очередь весов её не получают (урок проверки 518 о вытеснении слов).

Кирпичики (вход → выход → функция): bins (громкости окон -> [число] — SIZE уровней
0..15), words (громкости окон -> [слово] — «звук» и цифры).
"""
from __future__ import annotations

from typing import List, Sequence

from .pixels import LEVELS, hexes

SIZE = 64        # отсчётов огибающей
OPEN = "звук"


def bins(levels: Sequence[float], size: int = SIZE) -> List[int]:
    """Огибающая: size средних громкостей (0..15) по порядку времени; пусто — тишина."""
    if not levels:
        return [0] * size
    out = []
    for at in range(size):
        start, stop = at * len(levels) // size, max(at * len(levels) // size + 1, (at + 1) * len(levels) // size)
        part = levels[start:stop] or levels[min(start, len(levels) - 1):min(start, len(levels) - 1) + 1]
        mean = sum(part) / len(part) if part else 0.0
        out.append(int(round(max(0.0, min(1.0, mean)) * (LEVELS - 1))))
    return out


def words(levels: Sequence[float]) -> List[str]:
    """Звук -> слова Потока: «звук» и SIZE цифр огибающей."""
    return [OPEN] + hexes(bins(levels))
