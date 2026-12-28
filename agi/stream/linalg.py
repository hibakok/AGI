# -*- coding: utf-8 -*-
"""Кирпичики векторной математики Потока (чистый Python, без библиотек).

Матрица — список строк; вектор — список. Здесь и только здесь живёт
арифметика модели: ускорение (например, умножение большими целыми)
меняет внутренности этих функций, не трогая модель.

Кирпичики: matvec (матрица·вектор), rmatvec (транспонированная·вектор),
outer_add (прибавить внешнее произведение к градиенту), rmsnorm и
rmsnorm_back (норма и её обратный ход), softmax, quick_gelu и его производная.
"""
from __future__ import annotations

from math import exp, sqrt
from operator import mul

Clip = 30.0


def matvec(rows, x):
    """Матрица·вектор: строка·вектор для каждой строки."""
    return [sum(map(mul, row, x)) for row in rows]


def rmatvec(rows, y):
    """Транспонированная матрица·вектор: сумма строк с весами y."""
    out = [0.0] * len(rows[0])
    for g, row in zip(y, rows):
        if g != 0.0:
            out = [a + g * b for a, b in zip(out, row)]
    return out


def outer_add(grad, dy, x):
    """grad[i][j] += dy[i] * x[j] — накопление градиента матрицы."""
    for row, g in zip(grad, dy):
        if g != 0.0:
            row[:] = [a + g * b for a, b in zip(row, x)]


def colsvec(cols, y):
    """Транспонированная матрица (список столбцов)·вектор."""
    return [sum(map(mul, col, y)) for col in cols]


def dot(a, b) -> float:
    """Скалярное произведение."""
    return sum(map(mul, a, b))


def rms(x) -> float:
    """Среднеквадратичная длина вектора."""
    return sqrt(sum(a * a for a in x) / len(x) + 1e-6)


def rmsnorm(x, g):
    """Норма вектора с усилителями g: x / rms(x) * g."""
    inv = 1.0 / rms(x)
    return [a * gi * inv for a, gi in zip(x, g)]


def rmsnorm_back(x, g, y, dy):
    """Обратный ход нормы: градиент по входу x (y = rmsnorm(x, g)).

    dx = (dy*g - (x/r)*mean(dy*y)) / r; градиент по усилителям g —
    отдельный кирпичик rmsnorm_gain.
    """
    mean = sum(map(mul, dy, y)) / len(x)
    inv = 1.0 / rms(x)
    return [(d * gi - a * inv * mean) * inv for d, gi, a in zip(dy, g, x)]


def rmsnorm_gain(x, dy):
    """Градиент по усилителям g: dy * x / r."""
    inv = 1.0 / rms(x)
    return [d * a * inv for d, a in zip(dy, x)]


def softmax(scores):
    """Распределение по оценкам (устойчивое к большой величине)."""
    top = max(scores)
    exps = [exp(s - top) for s in scores]
    total = sum(exps)
    return [e / total for e in exps]


def sigmoid(x) -> float:
    """Логистическая функция (аргумент ограничен от переполнения)."""
    if x > Clip:
        return 1.0
    if x < -Clip:
        return 0.0
    return 1.0 / (1.0 + exp(-x))


def quick_gelu(x) -> float:
    """Гладкая нелинейность: x * сигмоида(1.702 x)."""
    if x < -Clip:
        return 0.0
    return x / (1.0 + exp(-1.702 * x))


def quick_gelu_grad(x) -> float:
    """Производная quick_gelu в точке x."""
    s = sigmoid(1.702 * x)
    return s + 1.702 * x * s * (1.0 - s)

