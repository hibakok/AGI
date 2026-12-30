# -*- coding: utf-8 -*-
"""Общие команды сборки ядер Мотора (этап 494; вынесены этапом 496 — гигиена потолка 500 строк).

Кирпичик: вход — сборщик Asm (jit); выход — машинные команды-«хвосты», общие всем
ядрам; функция — одна запись на каждую повторяющуюся часть кода: начало ядра
(_pro: регистр аргументов и сохранение управления числами), сумма или максимум
четырёх чисел регистра (_hsum), повторение числа 4 раза (_splat), константы и
окончание шага Адама для 4 весов (_adam_consts, _adam_tail), конец цикла (_jnz).
Пользуются: kernels.py, kernels_block.py, avx.py, attnk.py.
"""
from __future__ import annotations

from .jit import ARG, RAX, R11, Asm, _restore_mxcsr, _save_mxcsr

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
