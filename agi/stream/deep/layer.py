# -*- coding: utf-8 -*-
"""Двоичный слой Глубины: y_i = sign(Σ_j w_ij x_j) — веса ±1, вход ±1.

Прямой ход — таблицами выбора (lut.py): выход — знаки суммы, упакованные в
биты. Обратный ход — прямолинейная оценка (STE): знак пропускает градиент
как тождество, градиент по входу — W^T·dy таблицами транспонированной матрицы
(dy = «уровни» −1/0/+1: два взгляда — плюс и минус — их разность). Голоса
весов копятся большими целыми: для строки i считается, сколько раз вход x_j
совпал по знаку с dy_i (широкие клетки-байты, до 250 голосов на шаг).
Переворот — после шага (bits.decide): вес «+1» переворачивается, когда вход
почти всегда голосует против него, «−1» — когда почти всегда за (порог
flip доли голосов, бюджет — 2% строки за шаг); затем таблицы
пересобираются. Опыт (hysteresis=True): переворот только по двум
соседним окнам — на повторяющемся тексте точнее, на живом хуже (6б). Веса живут в двух видах: по столбцам (прямой ход)
и по строкам (обратный), каждый переворот меняет оба.

Кирпичики: BitLayer.rebuild (пересборка таблиц), BitLayer.wide_x (байты
входа -> широкий вектор), BitLayer.forward (байты входа -> широкие байты
выхода, упакованный int), BitLayer.backward (уровни -> градиент по входу),
BitLayer.vote (голоса одного токена), BitLayer.apply (перевороты -> число).
"""
from __future__ import annotations

import random
from typing import List, Tuple

from .bits import bits_of, cells16, decide, pack, popcount, spread, wide, wide16
from .lut import Lut


class BitLayer:
    """Слой двоичной матрицы: прямой ход, обратный, голоса, перевороты."""

    def __init__(self, n_in: int, n_out: int, rng: random.Random,
                 radix: int = 8, flip: float = 0.3, hysteresis: bool = False) -> None:
        self.n_in = n_in
        self.n_out = n_out
        self.flip = flip
        self.hysteresis = hysteresis     # перевороты только по двум соседним окнам (опыт)
        self.forward_lut = Lut(n_in, n_out, radix)
        self.back_lut = Lut(n_out, n_in, radix)
        self.one_w = wide(n_in)                  # маска широкого входа
        self.masks = [1 << (16 * i) for i in range(n_out)]   # клетка строки в столбце
        self.colp = [0] * n_in                   # столбцы: клетки по строкам (1 = +1)
        self.colt = [0] * n_out                  # строки: клетки по столбцам (1 = +1)
        for i in range(n_out):
            row = rng.getrandbits(n_in)
            self.colt[i] = cells16(spread(row, n_in))
            for j in bits_of(row):
                self.colp[j] |= self.masks[i]
        self.A = [0] * n_out                     # голоса «вход совпал с dy»
        self.N = [0] * n_out                     # сколько голосов у строки
        self.prev = None                         # голоса прежнего окна (гистерезис)
        self.prev_n = None
        self.flips = 0
        self.stale = False
        self.prev = None
        self.rebuild()

    def rebuild(self) -> None:
        """Пересобрать таблицы обоих ходов."""
        self.forward_lut.build(self.colp)
        self.back_lut.build(self.colt)

    def wide_x(self, xb: bytes) -> int:
        """Байты входа -> широкий вектор (байт 0x01 = плюс)."""
        acc = 0
        raw = int.from_bytes(xb, "little")
        for c in range(8):
            acc += (raw >> c) & self.one_w
        return acc

    def forward(self, xb: bytes) -> Tuple[bytes, int]:
        """Прямой ход: -> (широкие байты выхода, упакованные биты выхода)."""
        cells = self.forward_lut.cells(self.forward_lut.forward(xb))
        hb = bytes(cell > self.forward_lut.base for cell in cells)
        return hb, pack(hb)

    def backward(self, dypos: bytes, dyneg: bytes) -> List[int]:
        """Градиент по входу: W^T·dy, где dy = плюс-биты − минус-биты."""
        lut = self.back_lut
        acc = lut.forward(dypos) - lut.forward(dyneg) + 2 * self.n_out * lut.one
        return [(cell - 2 * self.n_out) // 2 for cell in lut.cells(acc)]

    def vote(self, xw: int, dypos: bytes, dyneg: bytes) -> None:
        """Голоса одного токена: строки с уровнем +1 — вход как есть, с −1 — перевёрнутый."""
        if _alive(dypos):
            plus = int.from_bytes(dypos, "little")
            while plus:
                low = plus & -plus
                plus ^= low
                i = low.bit_length() - 1
                self.A[i] += xw
                self.N[i] += 1
        if _alive(dyneg):
            xneg = xw ^ self.one_w
            minus = int.from_bytes(dyneg, "little")
            while minus:
                low = minus & -minus
                minus ^= low
                i = low.bit_length() - 1
                self.A[i] += xneg
                self.N[i] += 1

    def apply(self) -> int:
        """Перевернуть веса по накопленным голосам; -> число переворотов. Пересобрать таблицы."""
        n, one = self.n_in, wide(self.n_in)
        cut = 0
        persistent = self.prev is not None
        for i in range(self.n_out):
            count = self.N[i]
            if count == 0:
                continue
            weights = int.from_bytes(wide16(self.colt[i], n), "little")
            mask = decide(self.A[i], n, count, self.flip, weights, max(1, n // 50))
            if self.hysteresis and mask:      # гистерезис: переворачиваются только биты,
                if not persistent or not self.prev[i]:   # сильные в ДВУХ соседних окнах
                    mask = 0
                else:
                    mask &= decide(self.prev[i], n, self.prev_n[i], self.flip, weights, max(1, n // 50))
            if mask:
                raw = mask.to_bytes(n, "little")
                cut += mask.bit_count()
                self.colt[i] ^= cells16(raw)
                for j in bits_of(pack(raw)):
                    self.colp[j] ^= self.masks[i]
        self.prev, self.prev_n = ((self.A, self.N) if self.hysteresis else (None, None))   # свидетель следующего окна
        self.A = [0] * self.n_out
        self.N = [0] * self.n_out
        self.flips += cut
        self.stale = self.stale or bool(cut)   # таблицы устарели: пересборка — реже шага
        return cut


def _alive(packed: bytes) -> bool:
    """В упакованных битах есть хоть одна единица."""
    return packed.count(0) != len(packed)
