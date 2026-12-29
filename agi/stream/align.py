# -*- coding: utf-8 -*-
"""Согласка: сопоставление слов вопроса словам услышанного предложения.

Порядок слов вопроса и ответа различен («что видит зула?» — «зула видит
ток»), поэтому согласка НЕ требует порядка: каждое слово вопроса ищет
своё слово в эпизоде — сначала равное, затем сходное по основе (stems).
Незакрытые слова вопроса — это СПРОС; незакрытые слова эпизода — это
ОТВЕТ. Где именно ответ, говорит соседство: незакрытому слову вопроса
соответствует отрезок эпизода между его согласованными соседями.

Вход — два списка номеров токенов и Matcher; выход — Pairing (пары
позиций, покрытие, запросы и заполнители).

Кирпичики: pair (вопрос, эпизод, matcher -> Pairing), Pairing.cover,
Pairing.gaps, Pairing.fillers, Pairing.all_exact.
"""
from __future__ import annotations

from typing import List, Sequence, Tuple

from .stems import Matcher


class Pairing:
    """Результат согласки: пары (позиция вопроса, позиция эпизода, точно ли)."""

    __slots__ = ("pairs", "asked", "heard", "_q_at", "_s_at")

    def __init__(self, asked: Sequence[int], heard: Sequence[int],
                 pairs: List[Tuple[int, int, bool]]) -> None:
        self.asked = list(asked)
        self.heard = list(heard)
        self.pairs = sorted(pairs)
        self._q_at = {i: j for i, j, _ in pairs}
        self._s_at = {j for _, j, _ in pairs}

    def cover(self) -> float:
        """Доля слов вопроса, нашедших своё слово в эпизоде."""
        return len(self.pairs) / len(self.asked) if self.asked else 0.0

    def heard_cover(self) -> float:
        """Доля слов эпизода, покрытых вопросом."""
        return len(self.pairs) / len(self.heard) if self.heard else 0.0

    def all_exact(self) -> bool:
        """Все пары равные (без сходства по основе)."""
        return all(exact for _, _, exact in self.pairs)

    def gaps(self) -> List[int]:
        """Позиции незакрытых слов вопроса (в порядке вопроса)."""
        return [i for i in range(len(self.asked)) if i not in self._q_at]

    def _region(self, at: int) -> Tuple[int, int]:
        """Отрезок эпизода между согласованными соседями слова вопроса at."""
        left = max((self._q_at[i] for i in self._q_at if i < at), default=-1)
        right = min((self._q_at[i] for i in self._q_at if i > at), default=len(self.heard))
        if left > right:      # соседи в эпизоде стоят наоборот — порядок слов различен
            left, right = -1, len(self.heard)
        return left + 1, right

    def region(self, at: int) -> Tuple[int, int]:
        """Отрезок эпизода, отвечающий слову вопроса at (публичный вид _region)."""
        return self._region(at)

    def filler_runs(self) -> List[List[int]]:
        """Ответ на спрос ЦЕЛЫМИ отрезками эпизода (слова подряд): [[в, океане]], [[киты], [дельфины]].

        Слова одного отрезка — одна фраза ответа («в океане»), а не список слов.
        """
        return [[self.heard[j] for j in run] for run in self._runs()]   # позиции -> номера слов

    def _runs(self) -> List[Tuple[int, ...]]:
        gaps = self.gaps()
        unclosed = [j for j in range(len(self.heard)) if j not in self._s_at]
        if len(gaps) == 1 and len(unclosed) > 1 and unclosed[-1] - unclosed[0] == len(unclosed) - 1:
            return [tuple(unclosed)]
        runs: List[Tuple[int, ...]] = []
        for at in gaps:
            start, end = self._region(at)
            runs.append(tuple(j for j in range(start, end) if j not in self._s_at))
        runs = [run for run in runs if run]
        if not runs:
            return [tuple(unclosed)]
        return runs

    def fillers(self) -> List[int]:
        """Слова эпизода — ответ на спрос: один сплошной отрезок незакрытых слов — целиком; иначе отрезки запросов, иначе все незакрытые.

        Этап 483: один спрос и все незакрытые слова эпизода стоят подряд —
        это и есть ответ, где бы он ни стоял («где живут киты?» ->
        «киты живут в океане» -> «в океане»): прежнее правило соседства
        искало ответ только МЕЖДУ согласованными словами и молчало.
        """
        gaps = self.gaps()
        unclosed = [j for j in range(len(self.heard)) if j not in self._s_at]
        if len(gaps) == 1 and len(unclosed) > 1 and unclosed[-1] - unclosed[0] == len(unclosed) - 1:
            return [self.heard[j] for j in unclosed]
        out: List[int] = []
        for at in gaps:
            start, end = self._region(at)
            out.extend(self.heard[j] for j in range(start, end)
                        if j not in self._s_at and self.heard[j] not in out)
        if not out:
            out = [self.heard[j] for j in range(len(self.heard)) if j not in self._s_at]
        return out


def pair(asked: Sequence[int], heard: Sequence[int], matcher: Matcher) -> Pairing:
    """Согласовать вопрос с эпизодом: равные слова вперёд, затем сходные по основе."""
    taken = set()
    pairs: List[Tuple[int, int, bool]] = []
    real = matcher.real           # корзина редких слов — не слово: равные номера корзин не равенство
    for i, one in enumerate(asked):
        if not real(one):
            continue
        for j, two in enumerate(heard):
            if j not in taken and one == two:
                pairs.append((i, j, True))
                taken.add(j)
                break
    for i, one in enumerate(asked):
        if not real(one) or any(p[0] == i for p in pairs):
            continue
        best, distance = -1, 2.0
        for j, two in enumerate(heard):
            if j in taken or not matcher(one, two):
                continue
            apart = abs(j / max(1, len(heard)) - i / max(1, len(asked)))
            if apart < distance:   # ближе по относительному месту — вероятнее та же роль
                best, distance = j, apart
        if best >= 0:
            pairs.append((i, best, False))
            taken.add(best)
    return Pairing(asked, heard, pairs)
