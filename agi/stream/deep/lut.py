# -*- coding: utf-8 -*-
"""Таблицы выбора: умножение двоичной матрицы на двоичный вектор функциями C.

Матрица весов ±1 (n_in столбцов, n_out строк), вход x_j = ±1. Сумма
y_i = Σ_j w_ij x_j считается группами: для каждой группы из radix = 8 (или 4)
входов заранее сложены все 2^radix частичных сумм — по клетке (16 бит) на
строку i: r + Σ_{группа} w_ij x_j (r — сдвиг, клетки неотрицательны).
Прямой ход — n_in/radix выборок из таблиц и столько же сложений больших
целых: замер (сессия 271) — 0,08 нс на умножение, в 800 раз быстрее
суммы произведений в цикле Python. Пересборка таблиц — 2^radix − 1 сложений
на группу; её делают один раз на шаг обучения (не на токен).

Кирпичики: Lut.build (столбцы клеток -> таблицы), Lut.forward (байты входа
-> сумма клеток), Lut.cells (сумма -> список клеток), Lut.base/top (сдвиг и
потолок клеток).
"""
from __future__ import annotations

from array import array
from typing import List

from .bits import wide

ONE16 = b"\x01\x00"     # клетка из 16 бит: единица в младшем байте (вес 256^2i)


class Lut:
    """Таблицы выбора одной двоичной матрицы."""

    def __init__(self, n_in: int, n_out: int, radix: int = 8) -> None:
        if radix not in (4, 8) or n_in % 8 or n_out % 8:
            raise ValueError("размеры Глубины кратны восьми, radix 4 или 8")
        self.n_in = n_in
        self.n_out = n_out
        self.radix = radix
        self.groups = n_in // radix
        self.one = int.from_bytes(ONE16 * n_out, "little")   # клетки из единиц
        self.base = radix * self.groups     # сдвиг клетки: y_i = клетка_i − base
        self.top = 2 * self.base             # наибольшая возможная клетка
        self.tables: List[List[int]] = []

    def build(self, cols: List[int]) -> None:
        """Собрать таблицы. cols[j] — столбец: клетки 16 бит, 1 = вес +1."""
        radix, one, two = self.radix, self.one, 2 * self.one
        sized = [cell << 2 for cell in cols]      # 4·«вес +1»: добавление бита
        tables = []
        for group in range(self.groups):
            size = 1 << radix
            table = [0] * size
            start = radix * group
            cell = radix * 2 * one
            for j in range(start, start + radix):
                cell -= 2 * cols[j]
            table[0] = cell
            for index in range(1, size):
                low = index & -index
                c = low.bit_length() - 1
                table[index] = table[index ^ low] + sized[start + c] - two
            tables.append(table)
        self.tables = tables

    def forward(self, xb: bytes) -> int:
        """Сумма клеток по байтам входа (восемь битов на байт)."""
        acc = 0
        if self.radix == 8:
            for table, index in zip(self.tables, xb):
                acc += table[index]
            return acc
        for group in range(0, self.groups, 2):
            byte = xb[group // 2]
            acc += self.tables[group][byte & 15] + self.tables[group + 1][byte >> 4]
        return acc

    def cells(self, acc: int) -> List[int]:
        """Сумма клеток -> список клеток по строкам."""
        return list(array("H", acc.to_bytes(2 * self.n_out, "little")))
