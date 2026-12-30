# -*- coding: utf-8 -*-
"""Ядра Мотора: векторные операции над float32 машинным кодом (этап 494).

Кирпичик: вход — Machine (исполняемая память) и ширины строк; выход — объект
Kernels с готовыми ядрами; функция — один раз собрать машинный код каждой
операции и давать его Python-функциями. Эталон для сверки — ref.py.

Обозначения: W, U, E — матрицы, строка лежит подряд; a, x, h, g — векторы;
idx — номера строк (array('q')); «собрать» (gather) — взять строки по
номерам. Ширины строк кратны 4. У матриц с «хвостом-единицей» последний
столбец — смещение (bias): вектор справа содержит 1, и смещение учится тем
же шагом, что и веса.

Аргументы ядер — массивы array('f'), array('q'), целые и вещественные числа:
- matvec(cols)(W, x, y, rows):          y[j] = Σ_i W[j][i]·x[i]
- rank1(cols)(W, a, x, rows):           W[j][i] += a[j]·x[i]
- rmatvec(cols)(W, a, y, rows):         y[i] += Σ_j a[j]·W[j][i]
- gather_add(d)(dst, T, idx, n):        dst[i] += Σ_k T[idx[k]][i]
- gather_put(d)(dst, T, idx, n):        dst[k][i] = T[idx[k]][i] (строки в ряд)
- gather_matvec(d)(U, idx, h, out, n):  out[c] = U[idx[c]]·h
- rmatvec_gather(d)(U, idx, g, y, n):   y[i] += Σ_c g[c]·U[idx[c]][i]
- adam_rank1(d, om, ov)(U, idx, g, h, n, α, ε): шаг Адама строк idx[c] матрицы U
                                        по градиенту g[c]·h; моменты m и v лежат
                                        в том же массиве U со смещениями om, ov (байты)
- adam_dense(om, ov)(W, g, n, α, ε):    шаг Адама n весов матрицы W по градиенту g
- expsum()(src, dst, n, m) -> float:    dst[i] = exp(src[i] − m), вернуть сумму dst
- maxv()(src, n) -> float:              наибольшее из n чисел
- mulv()(x, n, s):                      x[i] *= s
- addv()(x, y, n):                      x[i] += y[i]
- relu(src, dst, n):                    dst[i] = max(0, src[i])
- relu_mask(g, h, n):                   g[i] = 0 там, где h[i] ≤ 0

Здесь α = шаг обучения с поправкой на номер шага, ε = малая добавка с той же
поправкой (обе считает net.py): вес ← вес − α·m/(√v + ε).
"""
from __future__ import annotations

from .jit import ARG, RAX, RCX, RDX, R8, R9, R10, R11, Asm, Kernel, Machine, _restore_mxcsr, _save_mxcsr

B1, B2 = 0.9, 0.999      # параметры Адама (зашиты в код ядер)


def _pro(a: Asm) -> None:
    a.mov64(R11, ARG)
    _save_mxcsr(a)


def _hsum(a: Asm, x: int, s: int, op: int = 0x58) -> None:
    """x[0] = сумма (op = 0x58) или максимум (0x5F) четырёх чисел x; s — свободный регистр.
    Перестановка shufps: сначала складываются дальние пары (0 с 2, 1 с 3), затем ближние."""
    a.op(0x28, s, x)
    a.opimm(0xC6, s, x, 0x4E)                      # [x2, x3, x0, x1]
    a.op(op, x, s)
    a.op(0x28, s, x)
    a.opimm(0xC6, s, s, 0xB1)                      # [a1, a0, a3, a2]
    a.op(op, x, s)


def _splat(a: Asm, x: int, off: int) -> None:
    """xmm = вещественное число из ячейки аргументов с байтовым смещением off, повторённое 4 раза."""
    a.ldss(x, R11, off)
    a.opimm(0xC6, x, x, 0)


def _adam_consts(a: Asm) -> None:
    a.const4("b1", B1)
    a.const4("b1c", 1.0 - B1)
    a.const4("b2", B2)
    a.const4("b2c", 1.0 - B2)


def _adam_tail(a: Asm, w: int, base: int, disp: int, idx: int | None, om: int, ov: int) -> None:
    """Общее окончание шага Адама для 4 весов. На входе: xmm_w = градиент, xmm2 = v,
    xmm3 — свободен, xmm4 = α, xmm5 = ε. Адреса: вес base(+idx)+disp, m — +om, v — +ov."""
    a.op(0x28, 3, w)
    a.op(0x59, 3, 3)                              # grad²
    a.opmem(0x59, 2, "b2")
    a.opmem(0x59, 3, "b2c")
    a.op(0x58, 2, 3)
    a.stps(2, base, disp + ov, idx)               # v ← b2·v + (1−b2)·grad²
    a.ldps(3, base, disp + om, idx)               # m
    a.opmem(0x59, 3, "b1")
    a.opmem(0x59, w, "b1c")
    a.op(0x58, 3, w)
    a.stps(3, base, disp + om, idx)               # m ← b1·m + (1−b1)·grad
    a.op(0x51, 2, 2)                              # √v
    a.op(0x58, 2, 5)                              # + ε
    a.op(0x5E, 3, 2)                              # m / (√v + ε)
    a.op(0x59, 3, 4)                              # · α
    a.ldps(w, base, disp, idx)                    # вес
    a.op(0x5C, w, 3)
    a.stps(w, base, disp, idx)                    # вес ← вес − α·m/(√v + ε)


def _jnz(a: Asm, top: int) -> None:
    a.dec64(RAX)
    a.jnz(top)
    _restore_mxcsr(a)
    a.ret()


class Kernels:
    """Ядра Мотора. Ширины строк фиксируются при сборке, длины — при вызове."""

    def __init__(self, m: Machine) -> None:
        self.m = m

    def matvec(self, cols: int) -> Kernel:
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(R10, R11, 16)
        a.ld64(RAX, R11, 24)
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
        _jnz(a, top)
        return self.m.load(a)

    def rank1(self, cols: int) -> Kernel:
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(R10, R11, 16)
        a.ld64(RAX, R11, 24)
        top = a.here()
        a.ldss(0, R9)
        a.opimm(0xC6, 0, 0, 0)
        for blk in range(cols // 4):
            a.ldps(1, R10, 16 * blk)
            a.op(0x59, 1, 0)                       # a[j]·x[i]
            a.ldps(2, R8, 16 * blk)
            a.op(0x58, 2, 1)
            a.stps(2, R8, 16 * blk)
        a.add64(R8, 4 * cols)
        a.add64(R9, 4)
        _jnz(a, top)
        return self.m.load(a)

    def rmatvec(self, cols: int) -> Kernel:
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(R10, R11, 16)
        a.ld64(RAX, R11, 24)
        top = a.here()
        a.ldss(0, R9)
        a.opimm(0xC6, 0, 0, 0)
        for blk in range(cols // 4):
            a.ldps(1, R8, 16 * blk)
            a.op(0x59, 1, 0)                       # a[j]·W[j][i]
            a.ldps(2, R10, 16 * blk)
            a.op(0x58, 2, 1)
            a.stps(2, R10, 16 * blk)
        a.add64(R8, 4 * cols)
        a.add64(R9, 4)
        _jnz(a, top)
        return self.m.load(a)

    def gather_add(self, d: int) -> Kernel:
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(R10, R11, 16)
        a.ld64(RAX, R11, 24)
        top = a.here()
        a.imul64(RCX, R10, 4 * d)
        a.addr64(RCX, R9)
        for blk in range(d // 4):
            a.ldps(0, RCX, 16 * blk)
            a.ldps(1, R8, 16 * blk)
            a.op(0x58, 1, 0)
            a.stps(1, R8, 16 * blk)
        a.add64(R10, 8)
        _jnz(a, top)
        return self.m.load(a)

    def gather_put(self, d: int) -> Kernel:
        """(dst, T, idx, n): dst[k][i] = T[idx[k]][i] — строки в ряд, каждая на своё место."""
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(R10, R11, 16)
        a.ld64(RAX, R11, 24)
        top = a.here()
        a.imul64(RCX, R10, 4 * d)
        a.addr64(RCX, R9)
        for blk in range(d // 4):
            a.ldps(0, RCX, 16 * blk)
            a.stps(0, R8, 16 * blk)
        a.add64(R8, 4 * d)
        a.add64(R10, 8)
        _jnz(a, top)
        return self.m.load(a)

    def gather_matvec(self, d: int) -> Kernel:
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(R10, R11, 16)
        a.ld64(RCX, R11, 24)
        a.ld64(RAX, R11, 32)
        top = a.here()
        a.imul64(RDX, R9, 4 * d)
        a.addr64(RDX, R8)
        for r in range(4):
            a.op(0x57, r, r)
        for blk in range(d // 4):
            a.ldps(4, RDX, 16 * blk)
            a.ldps(5, R10, 16 * blk)
            a.op(0x59, 4, 5)
            a.op(0x58, blk % 4, 4)
        a.op(0x58, 0, 1)
        a.op(0x58, 2, 3)
        a.op(0x58, 0, 2)
        _hsum(a, 0, 5)
        a.stss(0, RCX)
        a.add64(RCX, 4)
        a.add64(R9, 8)
        _jnz(a, top)
        return self.m.load(a)

    def rmatvec_gather(self, d: int) -> Kernel:
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(R10, R11, 16)
        a.ld64(RCX, R11, 24)
        a.ld64(RAX, R11, 32)
        top = a.here()
        a.imul64(RDX, R9, 4 * d)
        a.addr64(RDX, R8)
        a.ldss(0, R10)
        a.opimm(0xC6, 0, 0, 0)
        for blk in range(d // 4):
            a.ldps(1, RDX, 16 * blk)
            a.op(0x59, 1, 0)
            a.ldps(2, RCX, 16 * blk)
            a.op(0x58, 2, 1)
            a.stps(2, RCX, 16 * blk)
        a.add64(R9, 8)
        a.add64(R10, 4)
        _jnz(a, top)
        return self.m.load(a)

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

    def adam_dense(self, om: int, ov: int) -> Kernel:
        """(W, g, n, α, ε): n весов; m и v — в том же массиве W со смещениями om, ov."""
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(RAX, R11, 16)
        a.shr64(RAX, 2)
        _splat(a, 4, 24)
        _splat(a, 5, 32)
        top = a.here()
        a.ldps(0, R9)
        a.ldps(2, R8, ov)
        _adam_tail(a, 0, R8, 0, None, om, ov)
        a.add64(R8, 16)
        a.add64(R9, 16)
        _jnz(a, top)
        _adam_consts(a)
        return self.m.load(a)

    def adam_rank1(self, d: int, om: int, ov: int) -> Kernel:
        """(U, idx, g, h, n, α, ε): строки idx[c] матрицы U (ширина d), градиент g[c]·h.
        Регистры: R8 — U, R9 — idx, R10 — h, RCX — g, RAX — n, R11 — блок аргументов,
        RDX — смещение текущей строки."""
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(RCX, R11, 16)                          # g
        a.ld64(R10, R11, 24)                          # h
        a.ld64(RAX, R11, 32)
        _splat(a, 4, 40)
        _splat(a, 5, 48)
        top = a.here()
        a.imul64(RDX, R9, 4 * d)
        a.ldss(0, RCX)                                # g[c]
        a.opimm(0xC6, 0, 0, 0)
        for blk in range(d // 4):
            p = 16 * blk
            a.ldps(1, R10, p)
            a.op(0x59, 1, 0)                          # grad = g[c]·h[i]
            a.ldps(2, R8, ov + p, RDX)
            _adam_tail(a, 1, R8, p, RDX, om, ov)
        a.add64(R9, 8)
        a.add64(RCX, 4)
        _jnz(a, top)
        _adam_consts(a)
        return self.m.load(a)

    def expsum(self) -> Kernel:
        """(src, dst, n, m) -> сумма: dst[i] = exp(src[i] − m)."""
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(RAX, R11, 16)
        a.shr64(RAX, 2)
        _splat(a, 5, 24)
        a.op(0x57, 4, 4)
        top = a.here()
        a.ldps(0, R8)
        a.op(0x5C, 0, 5)                            # x − m
        a.opmem(0x59, 0, "log2e")
        a.opmem(0x5F, 0, "m126")                    # не ниже 2^−126
        a.op66(0x5B, 1, 0)                          # k = round(x·log2e), целые
        a.op(0x5B, 2, 1)                            # обратно в float
        a.op(0x5C, 0, 2)                            # r = x·log2e − k ∈ [−0,5; 0,5]
        a.opmem(0x59, 0, "ln2")                     # z = r·ln2
        a.ldconst(3, "c720")
        for name in ("c120", "c24", "c6", "c2", "c1", "c1"):
            a.op(0x59, 3, 0)
            a.opmem(0x58, 3, name)
        a.opmem(0xFE, 1, "i127", p66=True)          # k + 127
        a.opimm(0x72, 6, 1, 23, True)               # << 23 — степень двойки
        a.op(0x59, 3, 1)
        a.stps(3, R9)
        a.op(0x58, 4, 3)
        a.add64(R8, 16)
        a.add64(R9, 16)
        a.dec64(RAX)
        a.jnz(top)
        _hsum(a, 4, 0)
        a.op(0x28, 0, 4)
        _restore_mxcsr(a)
        a.ret()
        a.const4("log2e", 1.4426950408889634)
        a.const4("ln2", 0.6931471805599453)
        a.const4("m126", -126.0)
        a.const4("c720", 1.0 / 720)
        a.const4("c120", 1.0 / 120)
        a.const4("c24", 1.0 / 24)
        a.const4("c6", 1.0 / 6)
        a.const4("c2", 0.5)
        a.const4("c1", 1.0)
        a.const4i("i127", 127)
        return self.m.load(a, ret_float=True)

    def maxv(self) -> Kernel:
        """(src, n) -> наибольшее число."""
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(RAX, R11, 8)
        a.shr64(RAX, 2)
        a.ldconst(0, "ninf")
        top = a.here()
        a.ldps(1, R8)
        a.op(0x5F, 0, 1)
        a.add64(R8, 16)
        a.dec64(RAX)
        a.jnz(top)
        _hsum(a, 0, 1, 0x5F)
        _restore_mxcsr(a)
        a.ret()
        a.const4("ninf", float("-inf"))
        return self.m.load(a, ret_float=True)

    def mulv(self) -> Kernel:
        """(x, n, s): x[i] *= s."""
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(RAX, R11, 8)
        a.shr64(RAX, 2)
        _splat(a, 0, 16)
        top = a.here()
        a.ldps(1, R8)
        a.op(0x59, 1, 0)
        a.stps(1, R8)
        a.add64(R8, 16)
        _jnz(a, top)
        return self.m.load(a)

    def addv(self) -> Kernel:
        """(x, y, n): x[i] += y[i]."""
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(RAX, R11, 16)
        a.shr64(RAX, 2)
        top = a.here()
        a.ldps(0, R8)
        a.ldps(1, R9)
        a.op(0x58, 0, 1)
        a.stps(0, R8)
        a.add64(R8, 16)
        a.add64(R9, 16)
        _jnz(a, top)
        return self.m.load(a)

    def relu(self) -> Kernel:
        """(src, dst, n): dst[i] = max(0, src[i])."""
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(RAX, R11, 16)
        a.shr64(RAX, 2)
        a.op(0x57, 1, 1)
        top = a.here()
        a.ldps(0, R8)
        a.op(0x5F, 0, 1)
        a.stps(0, R9)
        a.add64(R8, 16)
        a.add64(R9, 16)
        _jnz(a, top)
        return self.m.load(a)

    def relu_mask(self) -> Kernel:
        """(g, h, n): g[i] = 0 там, где h[i] ≤ 0."""
        a = Asm()
        _pro(a)
        a.ld64(R8, R11, 0)
        a.ld64(R9, R11, 8)
        a.ld64(RAX, R11, 16)
        a.shr64(RAX, 2)
        a.op(0x57, 2, 2)
        top = a.here()
        a.ldps(0, R8)
        a.ldps(1, R9)
        a.opimm(0xC2, 1, 2, 6)                      # маска: h > 0
        a.op(0x54, 0, 1)
        a.stps(0, R8)
        a.add64(R8, 16)
        a.add64(R9, 16)
        _jnz(a, top)
        return self.m.load(a)
