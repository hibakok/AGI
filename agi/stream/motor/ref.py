# -*- coding: utf-8 -*-
"""Эталон ядер Мотора на чистом Python и самопроверка машинного кода (этап 494).

Кирпичик: вход — ядра (kernels.Kernels); выход — отчёт selftest(): список
ошибок (пустой — все ядра верны); функция — (1) считать те же операции
циклами Python (ref.py — вещественный эталон; он же — запасной путь, если
Мотор недоступен), (2) сверять с ним каждое ядро на случайных числах.

Урок сессии 280: любую упакованную арифметику сверять с вещественным
эталоном ДО замеров. Здесь это правило — сама конструкция: Мотор включается
только если selftest вернул пустой список. Этап 496: при наличии AVX2+FMA
(avx.py: проверка CPUID и сверка с эталоном) три блочных ядра заменяются
8-числовыми версиями; иначе остаются SSE2.
"""
from __future__ import annotations

import ctypes
import math
import random
from array import array

from .jit import Kernel, Machine
from .kernels import B1, B2, Kernels
from .kernels_norm import RefNorm, norm_selftest

TOL = 2e-4          # допуск: относительная ошибка float32 против Python (float64)


def rnd(n: int, lo: float = -1.0, hi: float = 1.0) -> array:
    return array("f", [random.uniform(lo, hi) for _ in range(n)])


def zeros(n: int) -> array:
    return array("f", bytes(4 * n))


def zero(a: array) -> None:
    """Обнулить массив на месте (memset стандартной библиотеки ctypes): вместо присваивания шаблона
    нулей — того же размера, что сам массив (этап 511: у большой Башни шаблоны градиентов стоили
    треть памяти весов)."""
    ctypes.memset(a.buffer_info()[0], 0, a.buffer_info()[1] * a.itemsize)


def close(a: array, b: array, tol: float = TOL) -> float:
    """Наибольшая относительная погрешность двух массивов (0 — равны)."""
    worst = 0.0
    for x, y in zip(a, b):
        worst = max(worst, abs(x - y) / (1.0 + abs(y)))
    return worst


# ---- эталон: те же операции циклами Python ----

def r_matvec(w: array, x: array, y: array, rows: int, cols: int) -> None:
    for j in range(rows):
        row = j * cols
        y[j] = sum(w[row + i] * x[i] for i in range(cols))


def r_rank1(w: array, a: array, x: array, rows: int, cols: int) -> None:
    for j in range(rows):
        row = j * cols
        for i in range(cols):
            w[row + i] += a[j] * x[i]


def r_rmatvec(w: array, a: array, y: array, rows: int, cols: int) -> None:
    for j in range(rows):
        row = j * cols
        for i in range(cols):
            y[i] += a[j] * w[row + i]


def r_gather_add(dst: array, t: array, idx: array, d: int) -> None:
    for k in idx:
        for i in range(d):
            dst[i] += t[k * d + i]


def r_block_matvec(w: array, x: array, y: array, rows: int, cols: int, blocks: int) -> None:
    for j in range(blocks):
        for r in range(rows):
            y[j * rows + r] = sum(w[r * cols + i] * x[j * cols + i] for i in range(cols))


def r_block_rmatvec(w: array, a: array, y: array, rows: int, cols: int, blocks: int) -> None:
    for j in range(blocks):
        for r in range(rows):
            for i in range(cols):
                y[j * cols + i] += a[j * rows + r] * w[r * cols + i]


def r_block_rank1(w: array, a: array, x: array, rows: int, cols: int, blocks: int) -> None:
    for j in range(blocks):
        for r in range(rows):
            for i in range(cols):
                w[r * cols + i] += a[j * rows + r] * x[j * cols + i]


def r_adam(w: array, m: array, v: array, g: array, n: int, alpha: float, eps: float) -> None:
    for i in range(n):
        m[i] = B1 * m[i] + (1 - B1) * g[i]
        v[i] = B2 * v[i] + (1 - B2) * g[i] * g[i]
        w[i] -= alpha * m[i] / (math.sqrt(v[i]) + eps)


class Ref(RefNorm):
    """Мотор на чистом Python (запасной путь): те же методы, что у Kernels, с шириной при вызове."""

    def __init__(self) -> None:
        self.ref = True

    def matvec(self, cols: int):
        return lambda w, x, y, rows: r_matvec(w, x, y, rows, cols)

    def rank1(self, cols: int):
        return lambda w, a, x, rows: r_rank1(w, a, x, rows, cols)

    def rmatvec(self, cols: int):
        return lambda w, a, y, rows: r_rmatvec(w, a, y, rows, cols)

    def block_matvec(self, cols: int):
        return lambda w, x, y, rows, blocks: r_block_matvec(w, x, y, rows, cols, blocks)

    def block_rmatvec(self, cols: int):
        return lambda w, a, y, rows, blocks: r_block_rmatvec(w, a, y, rows, cols, blocks)

    def block_rank1(self, cols: int):
        return lambda w, a, x, rows, blocks: r_block_rank1(w, a, x, rows, cols, blocks)

    def gather_add(self, d: int):
        return r_gather_add

    def gather_put(self, d: int):
        def run(dst, t, idx, n):
            for k, q in enumerate(idx[:n]):
                dst[k * d: k * d + d] = t[q * d: q * d + d]
        return run

    def gather_matvec(self, d: int):
        def run(u, idx, h, out, n):
            for c in range(n):
                row = idx[c] * d
                out[c] = sum(u[row + i] * h[i] for i in range(d))
        return run

    def rmatvec_gather(self, d: int):
        def run(u, idx, g, y, n):
            for c in range(n):
                row = idx[c] * d
                for i in range(d):
                    y[i] += g[c] * u[row + i]
        return run

    def adam_dense(self, om: int, ov: int):
        def run(w, g, n, alpha, eps):
            m = memoryview(w)[om // 4: om // 4 + n]
            v = memoryview(w)[ov // 4: ov // 4 + n]
            ma, va = array("f", m), array("f", v)
            r_adam(memoryview(w)[0:n], ma, va, g, n, alpha, eps)
            m[:] = ma
            v[:] = va
        return run

    def adam_rank1(self, d: int, om: int, ov: int):
        def run(u, idx, g, h, n, alpha, eps):
            for c in range(n):
                row = idx[c] * d
                size = len(u) // 3
                grad = array("f", [g[c] * h[i] for i in range(d)])
                w = u[row: row + d]
                m = u[size + row: size + row + d]
                v = u[2 * size + row: 2 * size + row + d]
                r_adam(w, m, v, grad, d, alpha, eps)
                u[row: row + d] = w
                u[size + row: size + row + d] = m
                u[2 * size + row: 2 * size + row + d] = v
        return run

    def adam_rows(self, d: int, om: int, ov: int):
        """Строки idx[c] матрицы U (ширина d) с СВОИМ плотным градиентом g[c]·h[c·d + i] (этап 508)."""
        def run(u, idx, g, h, n, alpha, eps):
            for c in range(n):
                row = idx[c] * d
                size = len(u) // 3
                grad = array("f", [g[c] * h[c * d + i] for i in range(d)])
                w = u[row: row + d]
                m = u[size + row: size + row + d]
                v = u[2 * size + row: 2 * size + row + d]
                r_adam(w, m, v, grad, d, alpha, eps)
                u[row: row + d] = w
                u[size + row: size + row + d] = m
                u[2 * size + row: 2 * size + row + d] = v
        return run

    def expsum(self):
        def run(src, dst, n, m):
            s = 0.0
            for i in range(n):
                dst[i] = math.exp(src[i] - m)
                s += dst[i]
            return s
        return run

    def maxv(self):
        def run(src, n):
            return max(src[:n])
        return run

    def mulv(self):
        def run(x, n, s):
            for i in range(n):
                x[i] *= s
        return run

    def addv(self):
        def run(x, y, n):
            for i in range(n):
                x[i] += y[i]
        return run

    def relu(self):
        def run(src, dst, n):
            for i in range(n):
                dst[i] = src[i] if src[i] > 0 else 0.0
        return run

    def relu_mask(self):
        def run(g, h, n):
            for i in range(n):
                if h[i] <= 0:
                    g[i] = 0.0
        return run


def selftest(k: Kernels, ref: Ref | None = None) -> list[str]:
    """Сверить каждое ядро с эталоном. Возврат — список ошибок (пустой — всё верно)."""
    random.seed(494)
    bad: list[str] = []

    def chk(name: str, got: array, want: array, tol: float = TOL) -> None:
        err = close(got, want)
        if err > tol:
            bad.append(f"{name}: погрешность {err:.2e}")

    def chkf(name: str, got: float, want: float) -> None:
        if abs(got - want) > 1e-4 * (1 + abs(want)):
            bad.append(f"{name}: {got} против {want}")

    rows, cols, d = 6, 12, 8
    w, x, a = rnd(rows * cols), rnd(cols), rnd(rows)
    y1, y2 = zeros(rows), zeros(rows)
    k.matvec(cols)(w, x, y1, rows)
    r_matvec(w, x, y2, rows, cols)
    chk("matvec", y1, y2)
    w1, w2 = array("f", w), array("f", w)
    k.rank1(cols)(w1, a, x, rows)
    r_rank1(w2, a, x, rows, cols)
    chk("rank1", w1, w2)
    y1, y2 = zeros(cols), zeros(cols)
    k.rmatvec(cols)(w, a, y1, rows)
    r_rmatvec(w, a, y2, rows, cols)
    chk("rmatvec", y1, y2)
    blocks = 3
    xb, yb1, yb2 = rnd(blocks * cols), zeros(blocks * rows), zeros(blocks * rows)
    k.block_matvec(cols)(w, xb, yb1, rows, blocks)
    r_block_matvec(w, xb, yb2, rows, cols, blocks)
    chk("block_matvec", yb1, yb2)
    ab, gb1, gb2 = rnd(blocks * rows), zeros(blocks * cols), zeros(blocks * cols)
    k.block_rmatvec(cols)(w, ab, gb1, rows, blocks)
    r_block_rmatvec(w, ab, gb2, rows, cols, blocks)
    chk("block_rmatvec", gb1, gb2)
    wb1, wb2 = array("f", w), array("f", w)
    k.block_rank1(cols)(wb1, ab, xb, rows, blocks)
    r_block_rank1(wb2, ab, xb, rows, cols, blocks)
    chk("block_rank1", wb1, wb2)
    dst1 = rnd(d)
    dst2 = array("f", dst1)
    t, idx = rnd(5 * d), array("q", [4, 0, 3, 0])
    k.gather_add(d)(dst1, t, idx, len(idx))
    r_gather_add(dst2, t, idx, d)
    chk("gather_add", dst1, dst2)
    put1, put2 = zeros(4 * d), zeros(4 * d)
    k.gather_put(d)(put1, t, idx, len(idx))
    for c, q in enumerate(idx):
        put2[c * d: c * d + d] = t[q * d: q * d + d]
    chk("gather_put", put1, put2)
    h = rnd(d)
    out1, out2 = zeros(len(idx)), zeros(len(idx))
    k.gather_matvec(d)(t, idx, h, out1, len(idx))
    for c, q in enumerate(idx):
        out2[c] = sum(t[q * d + i] * h[i] for i in range(d))
    chk("gather_matvec", out1, out2)
    g = rnd(len(idx))
    y1, y2 = zeros(d), zeros(d)
    k.rmatvec_gather(d)(t, idx, g, y1, len(idx))
    for c, q in enumerate(idx):
        for i in range(d):
            y2[i] += g[c] * t[q * d + i]
    chk("rmatvec_gather", y1, y2)
    n = 16
    om, ov = 4 * n, 8 * n
    wd = rnd(n) + zeros(2 * n)
    wd2 = array("f", wd)
    grad = rnd(n)
    k.adam_dense(om, ov)(wd, grad, n, 0.01, 1e-8)
    wv, mv, vv = array("f", wd2[:n]), array("f", wd2[n:2 * n]), array("f", wd2[2 * n:])
    r_adam(wv, mv, vv, grad, n, 0.01, 1e-8)
    chk("adam_dense", wd, array("f", wv + mv + vv))
    size = 5 * d
    ud = rnd(size) + zeros(2 * size)
    ud2 = array("f", ud)
    gc = rnd(len(idx))
    k.adam_rank1(d, 4 * size, 8 * size)(ud, idx, gc, h, len(idx), 0.01, 1e-8)
    for c, q in enumerate(idx):
        wv = array("f", ud2[q * d: q * d + d])
        mv = array("f", ud2[size + q * d: size + q * d + d])
        vv = array("f", ud2[2 * size + q * d: 2 * size + q * d + d])
        r_adam(wv, mv, vv, array("f", [gc[c] * h[i] for i in range(d)]), d, 0.01, 1e-8)
        ud2[q * d: q * d + d] = wv
        ud2[size + q * d: size + q * d + d] = mv
        ud2[2 * size + q * d: 2 * size + q * d + d] = vv
    chk("adam_rank1", ud, ud2)
    ud3, ud4 = array("f", ud), array("f", ud2)            # adam_rows: у каждой строки свой градиент
    hd = rnd(len(idx) * d)
    k.adam_rows(d, 4 * size, 8 * size)(ud3, idx, gc, hd, len(idx), 0.01, 1e-8)
    for c, q in enumerate(idx):
        wv = array("f", ud4[q * d: q * d + d])
        mv = array("f", ud4[size + q * d: size + q * d + d])
        vv = array("f", ud4[2 * size + q * d: 2 * size + q * d + d])
        r_adam(wv, mv, vv, array("f", [gc[c] * hd[c * d + i] for i in range(d)]), d, 0.01, 1e-8)
        ud4[q * d: q * d + d] = wv
        ud4[size + q * d: size + q * d + d] = mv
        ud4[2 * size + q * d: 2 * size + q * d + d] = vv
    chk("adam_rows", ud3, ud4)
    src = rnd(20, -30.0, 3.0)
    dst1, dst2 = zeros(20), zeros(20)
    chkf("expsum", k.expsum()(src, dst1, 20, 3.0), sum(math.exp(v - 3.0) for v in src))
    for i in range(20):
        dst2[i] = math.exp(src[i] - 3.0)
    chk("exp", dst1, dst2, 1e-5)
    chkf("maxv", k.maxv()(src, 20), max(src))
    x1, x2 = array("f", src), array("f", src)
    k.mulv()(x1, 20, 0.5)
    for i in range(20):
        x2[i] *= 0.5
    chk("mulv", x1, x2)
    k.addv()(x1, src, 20)
    for i in range(20):
        x2[i] += src[i]
    chk("addv", x1, x2)
    r1, r2 = zeros(20), zeros(20)
    k.relu()(src, r1, 20)
    for i in range(20):
        r2[i] = src[i] if src[i] > 0 else 0.0
    chk("relu", r1, r2)
    g1 = rnd(20)
    g2 = array("f", g1)
    k.relu_mask()(g1, src, 20)
    for i in range(20):
        if src[i] <= 0:
            g2[i] = 0.0
    chk("relu_mask", g1, g2)
    bad += norm_selftest(k)          # этап 498: ядра RMS-нормы
    return bad


_MACHINE: Machine | None = None     # исполняемая память — одна на процесс
_SHARED: dict = {}                   # ядра одного размера — общие для всех Моторов
_VERDICT: list[str] | None = None    # итог самопроверки (None — ещё не было)


def build() -> tuple[Kernels | Ref, list[str]]:
    """Собрать Мотор; при любой неудаче — эталон на Python и сообщение. Возврат (ядра, ошибки).
    Память машинного кода и ядра одного размера общие для всех Моторов процесса."""
    global _MACHINE, _VERDICT
    if _unsupported():
        return Ref(), ["иная архитектура"]
    if _VERDICT is not None and _VERDICT:
        return Ref(), _VERDICT
    try:
        if _MACHINE is None:
            _MACHINE = Machine(1 << 22)
            _VERDICT = selftest(Kernels(_MACHINE))
            if _VERDICT:
                _MACHINE.close()
                _MACHINE = None
                return Ref(), _VERDICT
        k = Kernels(_MACHINE)
        from . import avx                   # этап 496: блочные ядра — AVX2+FMA, если процессор и система дают
        k = avx.upgrade(k, _MACHINE)
        for name in ("matvec", "rank1", "rmatvec", "gather_add", "gather_put", "gather_matvec", "rmatvec_gather",
                     "adam_dense", "adam_rank1", "adam_rows", "expsum", "maxv", "mulv", "addv", "relu", "relu_mask",
                     "block_matvec", "block_rmatvec", "block_rank1", "rmsnorm", "rmsnorm_bwd"):
            k.__dict__[name] = _shared(getattr(k, name), name)
        return k, []
    except Exception as exc:                        # noqa: BLE001 — любая поломка выключает Мотор
        _VERDICT = [f"{type(exc).__name__}: {exc}"]
        return Ref(), _VERDICT


def _shared(make, name: str):
    """Ядро заданного размера собирается один раз за процесс."""
    def run(*args):
        key = (name, args)
        if key not in _SHARED:
            _SHARED[key] = make(*args)
        return _SHARED[key]
    return run


def _unsupported() -> bool:
    import platform
    return platform.machine().lower() not in ("x86_64", "amd64", "x64")
