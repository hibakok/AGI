# -*- coding: utf-8 -*-
"""Двоичная арифметика Потока: знаки ±1, умножение подсчётом битов.

Первый кирпич быстрого трансформера чистого Python (исследование сессии
267, Наработки/СЕССИЯ_267/РАЗМЫШЛЕНИЯ_АКТ2_исследование_скорости.md):
скалярное произведение двоичных векторов равно d − 2·popcount(a ^ b) —
две операции C вместо d умножений Python; замер дал 11x при d=32 и 176x
при d=1024 против вещественного умножения. Веса и входы берутся знаками
(±1), масштаб слой держит отдельно (α = среднее |весов|).

СТАТУС: кирпич проверен и измерен, но в живую сеть ещё НЕ встроен —
встраивание требует кривых обучения «двоичная против вещественной»
(планы части 16, уровень 9). Живая модель пока вещественная.

Кирпичики: popcount (целое -> число единичных битов; в Python 3.10+
встроенный bit_count, раньше — через строку), pack (числа -> целое:
бит i равен 1, когда i-е число ≥ 0), pack_rows (матрица -> упакованные
строки), pack_cols (матрица -> упакованные столбцы, для обратного хода),
dot_packed (два целых длины size -> сумма произведений знаков),
matvec (упакованные строки и вход -> суммы знаков).
"""
from __future__ import annotations
from typing import Iterable, List

if hasattr(int, "bit_count"):           # Python 3.10+: аппаратный подсчёт
    def popcount(value: int) -> int:
        """Число единичных битов целого."""
        return value.bit_count()
else:                                   # Python 3.8–3.9: строка битов
    def popcount(value: int) -> int:
        """Число единичных битов целого."""
        return bin(value).count("1")


def pack(values: Iterable[float]) -> int:
    """Упаковать знаки: бит i = 1, если i-е число ≥ 0."""
    bits = 0
    for index, value in enumerate(values):
        if value >= 0:
            bits |= 1 << index
    return bits


def pack_rows(rows: List[List[float]]) -> List[int]:
    """Матрица -> упакованные строки (прямой ход)."""
    return [pack(row) for row in rows]


def pack_cols(rows: List[List[float]]) -> List[int]:
    """Матрица -> упакованные столбцы (обратный ход: транспонированная)."""
    return [pack([row[index] for row in rows]) for index in range(len(rows[0]))]


def dot_packed(a: int, b: int, size: int) -> int:
    """Сумма произведений знаков двух векторов длины size."""
    return size - 2 * popcount(a ^ b)


def matvec(rows: List[int], vector: int, size: int) -> List[int]:
    """Умножение двоичной матрицы на двоичный вектор: суммы знаков."""
    return [size - 2 * popcount(row ^ vector) for row in rows]


def sign_rows(rows: List[List[float]]) -> List[List[float]]:
    """Вещественный эталон: знаки матрицы (для проверки и градиента)."""
    return [[1.0 if value >= 0 else -1.0 for value in row] for row in rows]
