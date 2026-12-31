# -*- coding: utf-8 -*-
"""Прототипы смысла: с какими предметами встречался данный предмет.

Смысл предмета — разреженный код-прототип: копия кода первого соседа, которая
при каждой новой встрече сдвигается к коду нового соседа (merge). У предметов,
встречавшихся в одних и тех же окрестностях, прототипы получаются похожими —
это и есть похожесть по смыслу, выученная только из опыта.

Кирпичики: observe(a, b) — «b встретился рядом с a» (один шаг учёбы); near(a)
-> [(номер, похожесть)] — самые близкие по смыслу предметы; to_lines()/
load_lines() -> сохранение и восстановление (коды — шестнадцатеричные).
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Tuple

from . import bits
from .lexicon import Lexicon


class Meaning:
    """Прототипы смысла предметов."""

    def __init__(self, lex: Lexicon, k: int = bits.K, alpha: float = 0.6) -> None:
        self.lex = lex
        self.protos: Dict[int, int] = {}
        self.k = k
        self.alpha = alpha

    def observe(self, a: int, b: int) -> None:
        """Предмет b встретился в окрестности предмета a: сдвинуть смысл a к коду b."""
        old = self.protos.get(a)
        code = self.lex.code_of(b)
        self.protos[a] = code if old is None else bits.merge(old, code, self.k, self.alpha)

    def near(self, a: int, top: int = 5) -> List[Tuple[int, float]]:
        """Самые близкие по смыслу предметы: [(номер, похожесть 0..1)]."""
        mine = self.protos.get(a)
        if mine is None:
            return []
        ranked = []
        for other, code in self.protos.items():
            if other != a:
                ranked.append((bits.similar(mine, code), other))
        ranked.sort(reverse=True)
        return [(o, s) for s, o in ranked[:top]]

    def to_lines(self) -> List[str]:
        """Состояние в виде строк: «номер код»."""
        return ["{} {:x}".format(i, code) for i, code in self.protos.items()]

    def load_lines(self, lines: Iterable[str]) -> None:
        """Восстановить состояние с диска."""
        self.protos = {}
        for line in lines:
            parts = line.split()
            if len(parts) == 2:
                self.protos[int(parts[0])] = int(parts[1], 16)
