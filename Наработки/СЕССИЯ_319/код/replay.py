# -*- coding: utf-8 -*-
"""КОПИРУЮЩЕЕ ПОВТОРЕНИЕ: какие места услышанного учат кору читать контекст (этап 560).

Зачем: кора выучивает копировать из контекста только там, где опыт НЕЛЬЗЯ заучить по
частям. Живая проба (scripts/probe560_copy.py): 18 запоминаемых предметов — 0/5
невиданных при любом числе шагов; 300 разных предметов — 5/5 уже к 6000 шагов, и слова
из букв, которых кора не видела. В живом потоке (файлы, диалог, искатель) такие места
редки, и повтор по порядку их размывает. Трекер помечает позиции, где сочетание
«предыдущая строка + текущая» уже слышано внутри SPAN строк и при этом РЕДКО за жизнь
(не более RARE_MAX раз; мера — собственный счёт сочетаний, без списков слов). Только в
окнах с таким повтором копирование из контекста вознаграждается — и схеме копирования
выгодно выучиться. Опыт — собственный опыт ума, никаких синтетических уроков.

Кирпичики: push(row, at) — строка услышана на абсолютной позиции at; forget(before) —
позиции раньше before покинули кольцо; count() — сколько помечено; pick(rng) ->
случайная помеченная позиция (-1 — пусто); window(ring, base, span, rng) -> окно учёбы
с повтором внутри или None; scan(rows, base, start, chunk) -> новая позиция сканирования
(после чтения с диска кольцо сканируется кусками, чтобы не замедлять старт).
"""
from __future__ import annotations

import random
from array import array
from typing import Dict, List, Optional, Tuple

SPAN = 48             # повтор засчитывается, если сочетание слышано не далее стольких строк назад
RARE_MAX = 5          # сочетание редко, если слышано не более стольких раз за жизнь
COPY_SHARE = 0.5      # доля шагов повтора на окнах с повтором (когда помечено не меньше MIN_MARKS)
MIN_MARKS = 64        # меньше помеченных мест — повтор по порядку, как прежде
KEYS_CAP = 400_000    # сколько разных сочетаний помним (дальше счёт начинается заново)
MARKS_CAP = 200_000   # сколько помеченных мест храним (дальше старейшая половина уходит)
TWO = (1, 2)


class Replay:
    """Трекер редких повторов в услышанном потоке строк Башни."""

    def __init__(self) -> None:
        self.seen: Dict[Tuple[int, int], List[int]] = {}   # сочетание -> [сколько раз, где в последний раз]
        self.marks = array("q")                            # абсолютные позиции повторов, по возрастанию
        self.start = 0                                     # первая живая пометка в marks
        self.prev = -1                                     # предыдущая строка потока (-1 — поток начался)

    def push(self, row: int, at: int) -> None:
        """Строка услышана на абсолютной позиции at: сочетание с предыдущей строкой — редкий повтор?"""
        key = (self.prev, row)
        self.prev = row
        hit = self.seen.get(key)
        if hit is None:
            if len(self.seen) >= KEYS_CAP:
                self.seen.clear()
            self.seen[key] = [1, at]
            return
        if hit[0] <= RARE_MAX and at - hit[1] <= SPAN:
            self.marks.append(at)
            if len(self.marks) - self.start > MARKS_CAP:
                del self.marks[:MARKS_CAP // 2]
                self.start = 0
        hit[0] = min(hit[0] + 1, RARE_MAX + 1)
        hit[1] = at

    def forget(self, before: int) -> None:
        """Позиции раньше before покинули кольцо повтора."""
        while self.start < len(self.marks) and self.marks[self.start] < before:
            self.start += 1
        if self.start > MARKS_CAP // 2:
            del self.marks[:self.start]
            self.start = 0

    def count(self, before: int = 0) -> int:
        """Сколько живых помеченных мест не раньше позиции before."""
        self.forget(before)
        return len(self.marks) - self.start

    def pick(self, rng: random.Random, before: int = 0) -> int:
        """Случайная помеченная позиция не раньше before; -1 — помеченного нет."""
        live = self.count(before)
        if live <= 0:
            return -1
        return self.marks[self.start + rng.randrange(live)]

    def window(self, ring: array, base: int, span: int, rng: random.Random) -> Optional[array]:
        """Окно учёбы span строк с повтором внутри: помеченная позиция стоит предпоследним входом
        окна, первое появление сочетания (не далее SPAN назад) — тоже внутри. None — помеченного нет."""
        live = self.count(base)
        if live < MIN_MARKS or len(ring) < span:
            return None
        at = self.marks[self.start + rng.randrange(live)]
        first = max(0, at - base - span + TWO[1])
        if first + span > len(ring):
            return None
        return ring[first:first + span]

    def scan(self, rows: array, base: int, start: int, chunk: int) -> int:
        """Разметить кольцо, прочитанное с диска: строки rows[start:start + chunk] — с позиции base + start.
        -> новая позиция сканирования."""
        end = min(len(rows), start + chunk)
        for i in range(start, end):
            self.push(rows[i], base + i)
        return end
