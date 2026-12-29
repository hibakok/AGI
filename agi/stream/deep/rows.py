# -*- coding: utf-8 -*-
"""Обучаемые двоичные строки по ключам: входные коды токенов и строки головки.

Строка — n битов (упакованный int и широкие байты). Голоса копятся широкими
целыми до 127 событий на строку, затем решение (bits.decide) и переворот
(бюджет 2% строки). Опыт (hysteresis=True): переворот только тех битов,
что сильны в ДВУХ соседних окнах подряд — частый токен собирает окно за
несколько токенов, одно окно шумно (на живом тексте хуже — 6б).
- коды токенов (absolute=True): A — сколько раз уровень входного бита был
  «+», B — сколько «−»; голос бита = A − B; переворот, когда голос достигает
  доли от числа событий (уровни у битов разные — порог один на строку);
- строки головки (absolute=False): A — сколько раз выход h совпал со знаком
  уровня; голос = 2A − N, порог — доля от числа голосов N строки.

Кирпичики: BitRows.row/row_bytes (ключ -> биты, новый ключ — случайные),
BitRows.agree (код: уровни битов), BitRows.push (головка: уровень, выход),
BitRows.apply (перевороты всех накопивших -> число).
"""
from __future__ import annotations

import random
from typing import Dict

from .bits import ceil_share, decide, pack, popcount, spread, wide

CAP = 127           # событий на строку до решения (клетка-байт не переполняется)
BIAS = 128          # смещение знакового голоса кода в байт


def decide_abs(votes: int, n: int, count: int, share: float, weights: int,
               budget: int = 0) -> int:
    """Широкая маска переворотов кода: голос ±tau относительно смещения 128
    (не больше budget битов за шаг)."""
    from .bits import _GE, _LE, _table
    raw = votes.to_bytes(n, "little")
    step = share
    while True:
        tau = ceil_share(count, step)
        m_hi = int.from_bytes(raw.translate(_table(_GE, BIAS + tau, True)), "little")
        m_lo = int.from_bytes(raw.translate(_table(_LE, BIAS - tau, False)), "little") if tau <= BIAS else 0
        mask = (weights & m_hi) | ((weights ^ wide(n)) & m_lo)
        if not budget or mask.bit_count() <= budget or step >= 0.95:
            return mask
        step = min(0.95, step + 0.2)


class BitRows:
    """Набор обучаемых битовых строк по ключам (номера токенов)."""

    def __init__(self, n: int, rng: random.Random, flip: float = 0.3,
                 absolute: bool = False, hysteresis: bool = False) -> None:
        self.n = n
        self.rng = rng
        self.flip = flip
        self.absolute = absolute
        self.hysteresis = hysteresis   # переворот только по двум соседним окнам (опыт)
        self.packed: Dict[int, int] = {}
        self.wideb: Dict[int, bytes] = {}
        self.A: Dict[int, int] = {}
        self.B: Dict[int, int] = {}
        self.N: Dict[int, int] = {}
        self.prev: Dict[int, int] = {}      # маска прежнего окна (гистерезис)
        self.flips = 0
        self.one = wide(n)
        self.bias = self.one * BIAS

    def row(self, key: int) -> int:
        """Биты строки (инт): новый ключ получает случайную строку."""
        found = self.packed.get(key)
        if found is None:
            found = self.rng.getrandbits(self.n)
            self.packed[key] = found
            self.wideb[key] = spread(found, self.n)
        return found

    def row_bytes(self, key: int) -> bytes:
        """Строка упакованными байтами (для входа таблиц выбора)."""
        return self.row(key).to_bytes(self.n // 8, "little")

    def _touch(self, key: int) -> None:
        if key not in self.A:
            self.A[key] = 0
            self.B[key] = 0
            self.N[key] = 0
        elif self.N[key] >= CAP:
            self.flips += self._flush(key)
            self.A[key] = 0
            self.B[key] = 0
            self.N[key] = 0

    def agree(self, key: int, pos: int, neg: int) -> None:
        """Код: уровни битов одного события (широкие векторы «+» и «−»)."""
        self._touch(key)
        self.A[key] += pos
        self.B[key] += neg
        self.N[key] += 1

    def push(self, key: int, level: int, x_wide: int, weight: int = 1) -> None:
        """Головка: уровень ±1, выход h (широкий) и вес голоса (единицы) — голос совпавших битов."""
        self._touch(key)
        self.A[key] += (x_wide if level > 0 else x_wide ^ self.one) * weight
        self.N[key] += weight

    def apply(self) -> int:
        """Решения по всем строкам с голосами; -> число переворотов."""
        cut = 0
        for key in list(self.A):
            cut += self._flush(key)
        self.flips += cut
        return cut

    def _flush(self, key: int) -> int:
        count = self.N.pop(key, 0)
        plus = self.A.pop(key, 0)
        if count == 0:
            self.B.pop(key, None)
            self.prev.pop(key, None)
            return 0
        weights = int.from_bytes(self.wideb[key], "little")
        if self.absolute:
            mask = decide_abs(plus + (self.bias - self.B.pop(key)), self.n, count, self.flip, weights,
                              max(1, self.n // 25))
        else:
            mask = decide(plus, self.n, count, self.flip, weights, max(1, self.n // 50))
            self.B.pop(key, None)
        if self.hysteresis:                  # гистерезис: два соседних окна подряд
            before = self.prev.pop(key, None)
            self.prev[key] = mask
            if before is None:
                return 0
            mask &= before
        if not mask:
            return 0
        raw = mask.to_bytes(self.n, "little")
        cut = popcount(pack(raw))
        self.packed[key] ^= pack(raw)
        self.wideb[key] = spread(self.packed[key], self.n)
        return cut
