# -*- coding: utf-8 -*-
"""Блочные ядра Мотора: одна матрица на блок строк входа (этап 495; вынесены этапом 496).

Кирпичик: вход — Machine (исполняемая память), ширина строки cols (кратна 4);
выход — ядро; функция — считать сразу все позиции окна внимания одним вызовом
(вместо цикла вызовов из Python). Примесь класса Kernels (kernels.py):
- block_matvec(cols)(W, X, Y, rows, blocks):   Y[j][r] = Σ_i W[r][i]·X[j][i]
- block_rmatvec(cols)(W, A, Y, rows, blocks):  Y[j][i] += Σ_r A[j][r]·W[r][i]
- block_rank1(cols)(W, A, X, rows, blocks):    W[r][i] += Σ_j A[j][r]·X[j][i]
Регистры: RDX — матрица, R8 — строка матрицы, R9 — строка входа (или коэффициенты),
R10 — выход (или строка X), RAX — строки в блоке, RCX — блоки.
"""
from __future__ import annotations

from .jit import RAX, RCX, RDX, R8, R9, R10, R11, Asm, Kernel, Machine, _restore_mxcsr
from .kparts import _hsum, _pro


class BlockKernels:
    """Примесь: блочные ядра для класса Kernels."""

    def block_matvec(self, cols: int) -> Kernel:
        """(W, X, Y, rows, blocks): Y[j][r] = Σ_i W[r][i]·X[j][i] — одна матрица на блок строк входа
        (окно внимания: все позиции одним вызовом). Регистры: RDX — начало W, R8 — строка W,
        R9 — строка X, R10 — выход, RAX — строки в блоке, RCX — блоки."""
        a = Asm()
        _pro(a)
        a.ld64(RDX, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(R10, R11, 16)
        a.ld64(RCX, R11, 32)                           # блоки (внешний цикл)
        a.mov64(R8, RDX)
        outer = a.here()
        a.ld64(RAX, R11, 24)                           # строки в блоке (внутренний)
        top = a.here()
        for r in range(4):
            a.op(0x57, r, r)
        for blk in range(cols // 4):
            a.ldps(4, R9, 16 * blk)
            a.ldps(5, R8, 16 * blk)
            a.op(0x59, 4, 5)
            a.op(0x58, blk % 4, 4)
        a.op(0x58, 0, 1)
        a.op(0x58, 2, 3)
        a.op(0x58, 0, 2)
        _hsum(a, 0, 5)
        a.stss(0, R10)
        a.add64(R10, 4)
        a.add64(R8, 4 * cols)
        a.dec64(RAX)
        a.jnz(top)
        a.add64(R9, 4 * cols)
        a.mov64(R8, RDX)
        a.dec64(RCX)
        a.jnz(outer)
        _restore_mxcsr(a)
        a.ret()
        return self.m.load(a)

    def block_rmatvec(self, cols: int) -> Kernel:
        """(W, A, Y, rows, blocks): Y[j][i] += Σ_r A[j][r]·W[r][i] — одна матрица, свои коэффициенты
        и свой выход у каждого блока (градиент входа-тройки по всем позициям окна)."""
        a = Asm()
        _pro(a)
        a.ld64(RDX, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(R10, R11, 16)
        a.ld64(RCX, R11, 32)                           # блоки (внешний цикл)
        a.mov64(R8, RDX)
        outer = a.here()
        a.ld64(RAX, R11, 24)                           # строки в блоке (внутренний)
        top = a.here()
        a.ldss(0, R9)
        a.opimm(0xC6, 0, 0, 0)
        for blk in range(cols // 4):
            a.ldps(1, R8, 16 * blk)
            a.op(0x59, 1, 0)
            a.ldps(2, R10, 16 * blk)
            a.op(0x58, 2, 1)
            a.stps(2, R10, 16 * blk)
        a.add64(R8, 4 * cols)
        a.add64(R9, 4)
        a.dec64(RAX)
        a.jnz(top)
        a.add64(R10, 4 * cols)
        a.mov64(R8, RDX)
        a.dec64(RCX)
        a.jnz(outer)
        _restore_mxcsr(a)
        a.ret()
        return self.m.load(a)

    def block_rank1(self, cols: int) -> Kernel:
        """(W, A, X, rows, blocks): W[r][i] += Σ_j A[j][r]·X[j][i] — сумма внешних произведений по блокам
        (градиент матрицы проекции окна: все позиции накапливаются в одну матрицу).
        RDX — начало W, R8 — строка W (с начала на каждом блоке), R9 — коэффициенты A
        (непрерывно), R10 — строка X блока, RAX — строки в блоке, RCX — блоки."""
        a = Asm()
        _pro(a)
        a.ld64(RDX, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(R10, R11, 16)
        a.ld64(RCX, R11, 32)
        a.mov64(R8, RDX)
        outer = a.here()
        a.ld64(RAX, R11, 24)
        top = a.here()
        a.ldss(0, R9)
        a.opimm(0xC6, 0, 0, 0)
        for blk in range(cols // 4):
            a.ldps(1, R10, 16 * blk)
            a.op(0x59, 1, 0)
            a.ldps(2, R8, 16 * blk)
            a.op(0x58, 2, 1)
            a.stps(2, R8, 16 * blk)
        a.add64(R8, 4 * cols)
        a.add64(R9, 4)
        a.dec64(RAX)
        a.jnz(top)
        a.add64(R10, 4 * cols)
        a.mov64(R8, RDX)                           # матрица — с начала (накопление живёт в памяти)
        a.dec64(RCX)
        a.jnz(outer)
        _restore_mxcsr(a)
        a.ret()
        return self.m.load(a)
