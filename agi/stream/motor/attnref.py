# -*- coding: utf-8 -*-
"""Эталон слитых ядер окна ВНИМАНИЯ на Python и их самопроверка (этап 496).

Кирпичик: вход — ядра Мотора (kernels.Kernels или эталон), ошибки базы, сборщик
машинных ядер; выход — объект Window (пять ядер циклами Python — запасной путь,
когда машинного кода нет) или список ошибок selftest; функция — (1) считать
циклами Python то, что машинный код attnk.py исполняет одним вызовом, (2) сверять
с ним машинные ядра на случайных числах (два размера окна, все варианты пустой
набивки). Урок сессии 280: любую упакованную арифметику сверять с вещественным
эталоном ДО замеров — здесь это сама конструкция (attnk.verdict).
"""
from __future__ import annotations

import math
import random
from array import array
from typing import Callable, NamedTuple

from .ref import close, r_adam, rnd, zeros

NEG = -1e9                      # оценка пустой позиции окна (внимание никогда не выбирает её)


# ---- эталон на Python (он же — запасной путь без машинного кода) ----

def slopes_of(heads: int) -> list[float]:
    """Наклоны ALiBi: голова h смотрит на дальности 2^(8/(h+1)) (Press et al., 2022)."""
    return [2.0 ** (-8.0 / (h + 1)) for h in range(heads)]


def r_triples(x: array, inn: array, t: int, d: int) -> None:
    for j in range(t):
        r = j * 4 * d
        inn[r:r + d] = zeros(d) if not j else x[(j - 1) * d: j * d]
        inn[r + d:r + 2 * d] = x[j * d:(j + 1) * d]
        inn[r + 2 * d:r + 3 * d] = zeros(d) if j == t - 1 else x[(j + 1) * d:(j + 2) * d]
        inn[r + 3 * d:r + 4 * d] = zeros(d)


def r_attn_fwd(kv: array, q: array, p: array, out: array, s: array, t: int, npad: int,
               d: int, heads: int, scale: float, slopes: list[float]) -> None:
    dh, far = d // heads, t - 1
    for hh in range(heads):
        off = hh * dh
        for j in range(t):
            s[j] = NEG if j < npad else scale * sum(kv[j * 2 * d + off + i] * q[off + i] for i in range(dh)) \
                - slopes[hh] * (far - j)
        mx = max(s[:t])
        z = sum(math.exp(v - mx) for v in s[:t])
        for j in range(t):
            p[hh * t + j] = math.exp(s[j] - mx) / z
        for i in range(dh):
            out[off + i] = sum(p[hh * t + j] * kv[j * 2 * d + d + off + i] for j in range(npad, t))


def r_attn_bwd(kv: array, p: array, gout: array, q: array, dq: array, dkv: array, s: array,
               t: int, npad: int, d: int, heads: int, ctx: int, scale: float = 1.0) -> None:
    dh = d // heads
    for hh in range(heads):
        off, base = hh * dh, hh * t
        centre = 0.0
        for j in range(npad, t):
            s[j] = sum(kv[j * 2 * d + d + off + i] * gout[off + i] for i in range(dh))
            centre += p[base + j] * s[j]
        for j in range(npad, t):
            ds = p[base + j] * (s[j] - centre) * scale      # этап 499: масштаб 1/sqrt(dh) — как в прямом ходе
            s[j] = ds
            for i in range(dh):
                dq[off + i] += ds * kv[j * 2 * d + off + i]
                dkv[j * 2 * d + off + i] += ds * q[off + i]
        for j in range(npad, t):
            for i in range(dh):
                dkv[j * 2 * d + d + off + i] += p[base + j] * gout[off + i]


def r_scatter(gin: array, gx: array, t: int, d: int) -> None:
    for j in range(t):
        for i in range(d):
            v = gin[j * 4 * d + d + i]
            if j:
                v += gin[(j - 1) * 4 * d + 2 * d + i]
            if j < t - 1:
                v += gin[(j + 1) * 4 * d + i]
            gx[j * d + i] = v


def r_adam_rows(e: array, idx: array, g: array, n: int, d: int, om: int, ov: int, alpha: float, eps: float) -> None:
    size = len(e) // 3
    for c in range(n):
        row = idx[c] * d
        w, m, v = array("f", e[row:row + d]), array("f", e[size + row:size + row + d]), array("f", e[2 * size + row:2 * size + row + d])
        r_adam(w, m, v, g[c * d:(c + 1) * d], d, alpha, eps)
        e[row:row + d], e[size + row:size + row + d], e[2 * size + row:2 * size + row + d] = w, m, v


class Window(NamedTuple):
    """Пять ядер окна одной конфигурации (машинный код или эталон Python)."""
    d: int
    heads: int
    ctx: int
    triples: Callable
    fwd: Callable
    bwd: Callable
    scatter: Callable
    adam_rows: Callable


def python(d: int, heads: int, ctx: int, scale: float, slopes: list[float], om: int, ov: int) -> Window:
    """Те же ядра циклами Python (запасной путь, когда машинный код недоступен)."""
    return Window(d, heads, ctx,
                  lambda x, inn, t: r_triples(x, inn, t, d),
                  lambda kv, q, p, out, s, t, npad: r_attn_fwd(kv, q, p, out, s, t, npad, d, heads, scale, slopes),
                  lambda kv, p, gout, q, dq, dkv, s, t, npad: r_attn_bwd(kv, p, gout, q, dq, dkv, s, t, npad, d, heads, ctx, scale),
                  lambda gin, gx, t: r_scatter(gin, gx, t, d),
                  lambda e, idx, g, n, alpha, eps: r_adam_rows(e, idx, g, n, d, om, ov, alpha, eps))


# ---- самопроверка машинных ядер ----

def selftest(k, errs: list[str], make) -> list[str]:
    """Сверить машинные ядра окна с эталоном Python на случайных числах (два размера окна,
    все варианты пустой набивки). Возврат — список ошибок (пустой — всё верно)."""
    if errs:
        return list(errs)
    random.seed(496)
    bad: list[str] = []

    def chk(name: str, got: array, want: array) -> None:
        err = close(got, want)
        if err > 2e-4:
            bad.append("%s: погрешность %.2e" % (name, err))

    for d, heads, ctx in ((16, 2, 12), (8, 2, 8)):
        sl, om, ov = slopes_of(heads), 4 * 5 * d, 8 * 5 * d
        mc, py = make(k, d, heads, ctx, 0.5, sl, om, ov), python(d, heads, ctx, 0.5, sl, om, ov)
        for t, npad in ((ctx, 0), (ctx, 1), (ctx, 2), (ctx, 3), (4, 3), (8, 1), (ctx, ctx - 1)):
            tag = "d%d T%d pad%d" % (d, t, npad)
            x, kv, q, p, gout = rnd(t * d), rnd(t * 2 * d), rnd(d), rnd(heads * t), rnd(d)
            i1, i2 = zeros(t * 4 * d), zeros(t * 4 * d)
            mc.triples(x, i1, t)
            py.triples(x, i2, t)
            chk("triples " + tag, i1, i2)
            outs = zeros(d), zeros(d)
            ps = zeros(heads * ctx), zeros(heads * ctx)
            mc.fwd(kv, q, ps[0], outs[0], zeros(ctx + 4), t, npad)
            py.fwd(kv, q, ps[1], outs[1], zeros(ctx + 4), t, npad)
            chk("внимание веса " + tag, ps[0], ps[1])
            chk("внимание выход " + tag, outs[0], outs[1])
            dqs, dks = (zeros(d), zeros(d)), (array("f", kv), array("f", kv))
            mc.bwd(kv, p, gout, q, dqs[0], dks[0], zeros(ctx + 4), t, npad)
            py.bwd(kv, p, gout, q, dqs[1], dks[1], zeros(ctx + 4), t, npad)
            chk("градиент запроса " + tag, dqs[0], dqs[1])
            chk("градиент ключей " + tag, dks[0], dks[1])
            g1, g2 = zeros(t * d), zeros(t * d)
            gin = rnd(t * 4 * d)
            mc.scatter(gin, g1, t)
            py.scatter(gin, g2, t)
            chk("разбор троек " + tag, g1, g2)
            idx = array("q", [random.randrange(5) for _ in range(4)])
            e1 = rnd(5 * d) + zeros(2 * 5 * d)
            e2 = array("f", e1)
            g = rnd(4 * d)
            mc.adam_rows(e1, idx, g, 4, 0.01, 1e-8)
            py.adam_rows(e2, idx, g, 4, 0.01, 1e-8)
            chk("адам строк " + tag, e1, e2)
    return bad
