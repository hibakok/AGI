# -*- coding: utf-8 -*-
"""Параметры Потока и оптимизатор Адама.

Параметр — матрица (список строк; вектор — одна строка) с градиентом
и моментами той же формы. Вложение токенов (Emb) — строки, растущие со
словарём; его градиент и моменты хранятся только для тронутых строк
(ленивый Адам: шаги считаются по общему счётчику).

Кирпичики: Param (плотный параметр), Emb (вложение), Adam.step
(клипинг нормы + шаг Адама + обнуление градиента), Adam.norm.
"""
from __future__ import annotations

from math import sqrt
from typing import List

BETA1, BETA2, EPS = 0.9, 0.999, 1e-8


def _zeros(rows: int, cols: int) -> List[List[float]]:
    return [[0.0] * cols for _ in range(rows)]


class Param:
    """Плотный параметр: веса w, градиент g, моменты m и v."""

    def __init__(self, rows: int, cols: int, scale: float, rng,
                 fill: float = None) -> None:
        if fill is None:
            self.w = [[rng.gauss(0.0, scale) for _ in range(cols)]
                      for _ in range(rows)]
        else:
            self.w = [[fill] * cols for _ in range(rows)]
        self.g = _zeros(rows, cols)
        self.m = _zeros(rows, cols)
        self.v = _zeros(rows, cols)
        self.cols = list(zip(*self.w))   # столбцы: для обратного хода

    def refresh(self) -> None:
        """Пересобрать столбцы после смены весов."""
        self.cols = list(zip(*self.w))

    def add_grad(self, grad: List[List[float]]) -> None:
        """g += grad (поэлементно)."""
        for row, other in zip(self.g, grad):
            for j, value in enumerate(other):
                row[j] += value


class Emb:
    """Вложение токенов: строки = номера; градиент и моменты — лениво."""

    def __init__(self, rows: int, cols: int, scale: float, rng) -> None:
        self.cols = cols
        self.scale = scale
        self.w: List[List[float]] = []
        self.g = {}
        self.m = {}
        self.v = {}
        self.grow(rows, rng)

    def grow(self, rows: int, rng) -> None:
        """Достроить строки до rows (новые слова словаря)."""
        while len(self.w) < rows:
            self.w.append([rng.gauss(0.0, self.scale) for _ in range(self.cols)])

    def touch(self, index: int) -> List[float]:
        """Градиент строки index (создаётся при первом касании)."""
        row = self.g.get(index)
        if row is None:
            row = self.g[index] = [0.0] * self.cols
        return row


def _adam(w, g, m, v, lr: float, bc1: float, bc2: float, scale: float) -> None:
    """Стаг Адама по одной строке; нулевые градиенты пропущены и обнулены."""
    for j, raw in enumerate(g):
        if raw == 0.0:
            continue
        value = raw * scale
        mean = BETA1 * m[j] + (1.0 - BETA1) * value
        var = BETA2 * v[j] + (1.0 - BETA2) * value * value
        m[j] = mean
        v[j] = var
        w[j] -= lr * (mean / bc1) / (sqrt(var / bc2) + EPS)
        g[j] = 0.0


class Adam:
    """Оптимизатор над списком плотных параметров и одним вложением."""

    def __init__(self, params: List[Param], emb: Emb, lr: float, clip: float) -> None:
        self.params = params
        self.emb = emb
        self.lr = lr
        self.clip = clip
        self.step = 0

    def zero(self) -> None:
        """Обнулить градиенты (плотные — новые нули, вложение — пусто)."""
        for p in self.params:
            p.g = [[0.0] * len(row) for row in p.w]
        self.emb.g = {}

    def norm(self) -> float:
        """Глобальная норма градиента."""
        total = 0.0
        for p in self.params:
            for row in p.g:
                total += sum(g * g for g in row if g != 0.0)
        for row in self.emb.g.values():
            total += sum(g * g for g in row if g != 0.0)
        return sqrt(total)

    def update(self) -> None:
        """Один шаг: клипинг нормы, Адам, обнуление градиента."""
        self.step += 1
        norm = self.norm()
        scale = 1.0 if norm <= self.clip or norm == 0.0 else self.clip / norm
        bc1 = 1.0 - BETA1 ** self.step
        bc2 = 1.0 - BETA2 ** self.step
        lr = self.lr
        for p in self.params:
            for w, g, m, v in zip(p.w, p.g, p.m, p.v):
                _adam(w, g, m, v, lr, bc1, bc2, scale)
            p.refresh()
        emb = self.emb
        for index, g in list(emb.g.items()):
            if index not in emb.m:
                emb.m[index] = [0.0] * emb.cols
                emb.v[index] = [0.0] * emb.cols
            _adam(emb.w[index], g, emb.m[index], emb.v[index], lr, bc1, bc2, scale)
        emb.g = {}

    def state(self) -> dict:
        """Счётчик шагов (моменты не хранятся — переживают сессию в весах)."""
        return {"step": self.step}

    def load_state(self, data: dict) -> None:
        """Восстановить счётчик шагов (чужой формат — с нуля)."""
        try:
            self.step = int(data["step"])
        except (KeyError, TypeError, ValueError):
            self.step = 0
