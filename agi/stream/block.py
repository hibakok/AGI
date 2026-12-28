# -*- coding: utf-8 -*-
"""Один слой трансформера Потока: внимание + FFN, вперёд и назад.

Вход позиции — вектор остаточного потока x. Вперёд (с кэшем K/V всех
предыдущих позиций окна) даёт x2 и сохранённое состояние для обратного
хода. Назад — градиент по x, при этом градиенты ключей и значений
предыдущих позиций (dK, dV) копятся общими списками слоя: позиции
обрабатываются в обратном порядке, поэтому к моменту обработки
позиции t её dK[t] и dV[t] уже полны.

Кирпичики: Block.params (список параметров), Block.forward (x, кэш ->
x2, состояние), Block.backward (состояние, dOut, кэш, dK, dV, t -> dx).
"""
from __future__ import annotations

from math import sqrt
from operator import mul
from typing import List, Tuple

from .grads import Param
from .linalg import (colsvec, dot, matvec, outer_add, quick_gelu,
                     quick_gelu_grad, rmsnorm, rmsnorm_back, rmsnorm_gain,
                     softmax)

Saved = tuple


class Block:
    """Слой: нормы с усилителями, четыре проекции внимания, FFN."""

    def __init__(self, d: int, dff: int, heads: int, rng) -> None:
        self.d = d
        self.heads = heads
        self.hd = d // heads
        self.scale = 1.0 / sqrt(self.hd)
        base = 1.0 / sqrt(d)
        self.wq = Param(d, d, base, rng)
        self.wk = Param(d, d, base, rng)
        self.wv = Param(d, d, base, rng)
        self.wo = Param(d, d, 0.02, rng)
        self.w1 = Param(dff, d, base, rng)
        self.b1 = Param(1, dff, 0.0, rng, fill=0.0)
        self.w2 = Param(d, dff, 0.02, rng)
        self.b2 = Param(1, d, 0.0, rng, fill=0.0)
        self.g1 = Param(1, d, 0.0, rng, fill=1.0)
        self.g2 = Param(1, d, 0.0, rng, fill=1.0)

    def params(self) -> List[Param]:
        """Параметры слоя для оптимизатора."""
        return [self.wq, self.wk, self.wv, self.wo, self.w1, self.b1,
                self.w2, self.b2, self.g1, self.g2]

    def forward(self, x: List[float], cache) -> Tuple[List[float], Saved]:
        """Вперёд одну позицию: кэш K/V растёт, x2 — выход слоя."""
        k_cache, v_cache = cache
        xn = rmsnorm(x, self.g1.w[0])
        q = matvec(self.wq.w, xn)
        k = matvec(self.wk.w, xn)
        v = matvec(self.wv.w, xn)
        k_cache.append(k)
        v_cache.append(v)
        count = len(k_cache)
        heads, hd, d = self.heads, self.hd, self.d
        out = [0.0] * d
        alphas = []
        for j in range(heads):
            a = j * hd
            b = a + hd
            qh = q[a:b]
            scores = [sum(map(mul, qh, ks[a:b])) * self.scale for ks in k_cache]
            alpha = softmax(scores)
            alphas.append(alpha)
            for s, weight in enumerate(alpha):
                vs = v_cache[s][a:b]
                for t in range(hd):
                    out[a + t] += weight * vs[t]
        attn = matvec(self.wo.w, out)
        x1 = [a + b for a, b in zip(x, attn)]
        y = rmsnorm(x1, self.g2.w[0])
        z = [a + b for a, b in zip(matvec(self.w1.w, y), self.b1.w[0])]
        act = [quick_gelu(a) for a in z]
        bias = self.b2.w[0]
        x2 = [a + b + c for a, b, c in zip(x1, matvec(self.w2.w, act), bias)]
        return x2, (x, xn, q, alphas, out, x1, y, z, act)

    def backward(self, saved: Saved, d_out: List[float],
                 k_cache, v_cache, dk, dv, t: int) -> List[float]:
        """Назад одну позицию: возвращает градиент по входу x."""
        x, xn, q, alphas, out, x1, y, z, act = saved
        outer_add(self.w2.g, d_out, act)
        self.b2.g[0] = [a + b for a, b in zip(self.b2.g[0], d_out)]
        d_act = colsvec(self.w2.cols, d_out)
        d_z = [g * quick_gelu_grad(a) for g, a in zip(d_act, z)]
        outer_add(self.w1.g, d_z, y)
        self.b1.g[0] = [a + b for a, b in zip(self.b1.g[0], d_z)]
        d_y = colsvec(self.w1.cols, d_z)
        self.g2.g[0] = [a + b for a, b in zip(self.g2.g[0], rmsnorm_gain(x1, d_y))]
        dx1 = [a + b for a, b in zip(
            d_out, rmsnorm_back(x1, self.g2.w[0], y, d_y))]
        d_attn = colsvec(self.wo.cols, dx1)
        outer_add(self.wo.g, dx1, out)
        heads, hd, scale = self.heads, self.hd, self.scale
        dq = [0.0] * self.d
        count = t + 1          # при прямом ходе позиции t кэш был короче
        slope = [0.0] * count
        for j in range(heads):
            a = j * hd
            b = a + hd
            g = d_attn[a:b]
            qh = q[a:b]
            alpha = alphas[j]
            total = 0.0
            for s in range(count):
                raw = dot(g, v_cache[s][a:b])
                slope[s] = raw
                total += alpha[s] * raw
            for s in range(count):
                weight = alpha[s]
                de = weight * (slope[s] - total) * scale
                vs = v_cache[s][a:b]
                ks = k_cache[s][a:b]
                dk_row = dk[s]
                dv_row = dv[s]
                for u in range(hd):
                    dv_row[a + u] += weight * g[u]
                    dk_row[a + u] += de * qh[u]
                    dq[a + u] += de * ks[u]
        dk_t = dk[t]
        dv_t = dv[t]
        outer_add(self.wk.g, dk_t, xn)
        outer_add(self.wv.g, dv_t, xn)
        outer_add(self.wq.g, dq, xn)
        dxn = [a + b + c for a, b, c in zip(colsvec(self.wk.cols, dk_t),
                                             colsvec(self.wv.cols, dv_t),
                                             colsvec(self.wq.cols, dq))]
        self.g1.g[0] = [a + b for a, b in zip(self.g1.g[0], rmsnorm_gain(x, dxn))]
        dx = [a + b for a, b in zip(
            dx1, rmsnorm_back(x, self.g1.w[0], xn, dxn))]
        return dx
