# -*- coding: utf-8 -*-
"""Ядра разреженного слоя: строки по номерам со своим весом (этап 557).

Кирпичик: вход — Machine (исполняемая память Мотора) или ничего, ширины строк;
выход — объект Sparse с тремя операциями; функция — те операции слоя «смесь
экспертов» (transformer/moe.py), которых нет в kernels.py:
- dotrows(x, y, out, n):            out[i] = Σ_c x[i][c]·y[i][c] — произведение каждой строки x с её же строкой y;
- gather_scale(dst, T, idx, g, n):  dst[i] = g[i]·T[idx[i]] — собрать строки таблицы T по номерам, каждую со своим весом;
- scatter_scale(dst, S, idx, g, n): dst[idx[i]] += g[i]·S[i] — прибавить строки буфера S на места их номеров с весом.
Ширины (cols — для dotrows, d — для двух других) кратны 4 и задаются при
рождении. Машинный код собирается по правилам jit.py (SSE2, только
разрешённые регистры, стек не трогается); при сборке каждая операция
сверяется с эталоном на Python, при расхождении или сбое объект работает
эталоном (медленно, но верно) — как весь Мотор.
"""
from __future__ import annotations

import random
from array import array
from operator import mul

from .jit import RAX, RCX, RDX, R8, R9, R10, R11, Asm
from .kparts import _hsum, _jnz, _pro
from .ref import close, rnd, zeros

TOL = 1e-4      # допуск сверки машинного кода с эталоном (float32 против float64)


class _Machine:
    """Машинные версии трёх операций (собираются один раз на ширину)."""

    def __init__(self, m, d: int, cols: int) -> None:
        dot, blocks = self._dot(m, cols), cols // 4
        self.dotrows = lambda x, y, out, n: dot(x, y, out, n, blocks)
        self.gather_scale = self._rows(m, d, False)
        self.scatter_scale = self._rows(m, d, True)

    def _dot(self, m, cols: int):
        """(x, y, out, n, blocks): out[i] = Σ_c x[i][c]·y[i][c]; blocks — четвёрок чисел в строке."""
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)                 # x
        a.ld64(R9, R11, 8)                 # y
        a.ld64(RCX, R11, 16)               # out
        a.ld64(RAX, R11, 24)               # n строк
        top = a.here()
        a.op(0x57, 0, 0)                   # сумма = 0
        a.ld64(R10, R11, 32)               # счётчик четвёрок в строке
        inner = a.here()
        a.ldps(1, R8)
        a.ldps(2, R9)
        a.op(0x59, 1, 2)                   # x·y
        a.op(0x58, 0, 1)                   # сумма +=
        a.add64(R8, 16)
        a.add64(R9, 16)
        a.dec64(R10)
        a.jnz(inner)
        _hsum(a, 0, 3)
        a.stss(0, RCX)
        a.add64(RCX, 4)
        _jnz(a, top)
        return m.load(a)

    def _rows(self, m, d: int, scatter: bool):
        """(dst, src, idx, g, n): scatter — dst[idx[i]] += g[i]·src[i]; иначе dst[i] = g[i]·src[idx[i]].
        Регистры: R8 — приёмник (scatter: таблица; gather: подряд), R9 — источник, R10 — номера,
        RDX — веса, RAX — счётчик, RCX — адрес строки по номеру."""
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(R10, R11, 16)
        a.ld64(RDX, R11, 24)
        a.ld64(RAX, R11, 32)
        top = a.here()
        a.imul64(RCX, R10, 4 * d)
        if scatter:
            a.addr64(RCX, R8)              # строка приёмника по номеру
            src, moving = R9, R9
        else:
            a.addr64(RCX, R9)              # строка таблицы по номеру
            src, moving = RCX, R8
        a.ldss(2, RDX)                     # вес
        a.opimm(0xC6, 2, 2, 0)             # повторён в четырёх числах
        for blk in range(d // 4):
            a.ldps(0, src, 16 * blk)
            a.op(0x59, 0, 2)               # · вес
            if scatter:
                a.ldps(1, RCX, 16 * blk)
                a.op(0x58, 1, 0)           # приёмник +=
                a.stps(1, RCX, 16 * blk)
            else:
                a.stps(0, R8, 16 * blk)
        a.add64(moving, 4 * d)
        a.add64(R10, 8)
        a.add64(RDX, 4)
        _jnz(a, top)
        return m.load(a)


def _py_dotrows(cols: int):
    def run(x, y, out, n: int) -> None:
        for i in range(n):
            b = i * cols
            out[i] = sum(map(mul, x[b:b + cols], y[b:b + cols]))
    return run


def _py_gather_scale(d: int):
    def run(dst, table, idx, g, n: int) -> None:
        for i in range(n):
            s, b, gi = idx[i] * d, i * d, g[i]
            dst[b:b + d] = array("f", [v * gi for v in table[s:s + d]])
    return run


def _py_scatter_scale(d: int):
    def run(dst, src, idx, g, n: int) -> None:
        for i in range(n):
            b, s, gi = idx[i] * d, i * d, g[i]
            dst[b:b + d] = array("f", [a + gi * v for a, v in zip(dst[b:b + d], src[s:s + d])])
    return run


class Sparse:
    """Три операции разреженного слоя. machine задана — машинный код, иначе эталон на Python."""

    def __init__(self, d: int, cols: int, machine=None) -> None:
        if machine is None:
            self.dotrows, self.gather_scale, self.scatter_scale = _py_dotrows(cols), _py_gather_scale(d), _py_scatter_scale(d)
        else:
            k = _Machine(machine, d, cols)
            self.dotrows, self.gather_scale, self.scatter_scale = k.dotrows, k.gather_scale, k.scatter_scale


def build(machine, d: int, cols: int) -> tuple[Sparse, list[str]]:
    """Собрать операции; сверить машинный код с эталоном на случайных строках (номера повторяются —
    проверяется накопление); -> (Sparse, ошибки): при любой неудаче — эталон на Python и причина."""
    ref = Sparse(d, cols)
    if machine is None:
        return ref, ["нет исполняемой памяти"]
    try:
        cand = Sparse(d, cols, machine)
        rng, n = random.Random(557), 7
        x, y, table, src = rnd(n * cols), rnd(n * cols), rnd(n * d), rnd(n * d)
        idx = array("q", [rng.randrange(n) for _ in range(n)])
        g = rnd(n)
        o1, o2, d1, d2 = zeros(n), zeros(n), zeros(n * d), zeros(n * d)
        ref.dotrows(x, y, o1, n)
        cand.dotrows(x, y, o2, n)
        worst = close(o1, o2, TOL)
        ref.gather_scale(d1, table, idx, g, n)
        cand.gather_scale(d2, table, idx, g, n)
        worst = max(worst, close(d1, d2, TOL))
        ref.scatter_scale(d1, src, idx, g, n)
        cand.scatter_scale(d2, src, idx, g, n)
        worst = max(worst, close(d1, d2, TOL))
        if worst > TOL:
            raise ValueError(f"сверка с эталоном: расхождение {worst:.2e}")
        return cand, []
    except Exception as exc:                      # noqa: BLE001 — любая поломка включает эталон
        return ref, [f"{type(exc).__name__}: {exc}"]
