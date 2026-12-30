# -*- coding: utf-8 -*-
"""Эталон Глубокого Потока двойной точности — независимая проверка прямого хода (этап 498).

Кирпичик: вход — веса модели (словарь массивов), TowerConfig, число строк
словаря и окно токенов; выход — потеря окна; функция — теми же формулами, но
вещественными числами Python и без машинного кода, посчитать потерю окна.
Сверка с Tower.loss — доказательство, что машинный путь (в том числе ядра
нормы и окна внимания с набивкой) считает ровно ту математику.

Урок сессии 280: любую упакованную или машинную арифметику сверять с
вещественным эталоном ДО замеров. Градиенты сверяются конечными разностями
самой модели (tools/stage498_check.py).
"""
from __future__ import annotations

import math

from .config import TowerConfig


def ref_loss(p: dict, cfg: TowerConfig, rows: int, ids, eps: float | None = None) -> float:
    """Потеря окна (среднее −log p следующего токена) — эталон двойной точности."""
    eps = cfg.norm_eps if eps is None else eps
    d, dff, H, L = cfg.d, cfg.dff, cfg.heads, cfg.layers
    dh, live, T = d // H, rows - 4, len(ids) - 1     # входы — все токены кроме последнего; цель t — ids[t + 1]
    scale, slopes = 1.0 / math.sqrt(dh), [2.0 ** (-8.0 / (h + 1)) for h in range(H)]

    def norm(x, g):
        s = 1.0 / math.sqrt(sum(v * v for v in x) / d + eps)
        return [x[i] * s * g[i] for i in range(d)]

    def dot(w, off, x, n):
        return sum(w[off + i] * x[i] for i in range(n))

    X = [[p["E"][ids[t] * d + i] + p["P"][t * d + i] for i in range(d)] for t in range(T)]
    for l in range(L):
        n1 = [norm(X[t], p[f"{l}.G1"]) for t in range(T)]
        K = [[dot(p[f"{l}.Wkv"], r * d, n1[t], d) for r in range(d)] for t in range(T)]
        V = [[dot(p[f"{l}.Wkv"], (d + r) * d, n1[t], d) for r in range(d)] for t in range(T)]
        for t in range(T):
            q = [dot(p[f"{l}.Wq"], r * d, n1[t], d) for r in range(d)]
            out = [0.0] * d
            for h in range(H):
                sc = [scale * sum(q[h * dh + i] * K[j][h * dh + i] for i in range(dh)) - slopes[h] * (t - j)
                      for j in range(t + 1)]
                mx = max(sc)
                w = [math.exp(v - mx) for v in sc]
                z = sum(w)
                for i in range(dh):
                    out[h * dh + i] = sum(w[j] * V[j][h * dh + i] for j in range(t + 1)) / z
            o = [dot(p[f"{l}.Wo"], r * d, out, d) for r in range(d)]
            X[t] = [X[t][i] + o[i] for i in range(d)]
        n2 = [norm(X[t], p[f"{l}.G2"]) for t in range(T)]
        for t in range(T):
            f = [max(0.0, dot(p[f"{l}.W1"], r * d, n2[t], d)) for r in range(dff)]
            o = [dot(p[f"{l}.W2"], r * dff, f, dff) for r in range(d)]
            X[t] = [X[t][i] + o[i] for i in range(d)]
    tot = 0.0
    for t in range(T):
        xf = norm(X[t], p["Gf"]) + [1.0, 0.0, 0.0, 0.0]
        lg = [dot(p["U"], r * (d + 4), xf, d + 4) for r in range(live)]
        mx = max(lg)
        tot += mx + math.log(sum(math.exp(v - mx) for v in lg)) - lg[min(ids[t + 1], live - 1)]
    return tot / T
