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

    def fillers(self) -> List[int]:
        """Слова эпизода — ответ на спрос: в отрезках запросов, иначе все незакрытые."""
        out: List[int] = []
        for at in self.gaps():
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
