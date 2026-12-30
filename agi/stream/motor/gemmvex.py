# -*- coding: utf-8 -*-
"""Команды для ядер «записанными блоками» (этап 500): VEX-кодирование с регистрами 0–15,
целые команды и переходы, сохранение YMM6–YMM15 через стек.

Кирпичик: вход — сборщик Asm (jit.py); выход — машинные команды-«хвосты»; функция —
давать gemm.py (и будущим AVX-512-ядрам) то, чего нет в Asm и avx.py: обращение к
любому из 16 регистров YMM (avx.py умеет только 0–5), 128-битные варианты тех же
команд (L = 0 — хвост в 4 числа), адрес [base + RAX·2^scale + disp32], переходы
вперёд с метками (_jz/_to), «карманы» в блоке аргументов (ячейки 6–9).

Правила кодирования (уроки этапа 500, docs/части/Уроки_1.md): у регистровых команд
второй операнд — поле rm, расширяется битом B (не X); vextractf128 — источник в
reg, vvvv обязан быть 1111; поле scale — степень двойки; любая 128-битная VEX-
команда обнуляет старшую половину YMM-приёмника.
"""
from __future__ import annotations

from .jit import RAX, Asm, _restore_mxcsr

RSP, FRAME = 4, 328                 # 10 регистров YMM по 32 байта + 8 байтов выравнивания
PAN, BASEA, BASEX, STRIDE = 48, 56, 64, 72   # ячейки 6–9: счётчик, база A, база X, шаг


def _vex(a: Asm, r: int, x: int, b: int, map_: int, v: int, L: int, pp: int) -> None:
    """Трёхбайтовый префикс VEX: r/x/b — старшие регистры поля reg / индекса / rm (0 или 1);
    map_ — 1 (0F), 2 (0F38), 3 (0F3A); v — регистр второго операнда; L — 256 бит; pp — префикс."""
    a.b(0xC4, (0x80 if not r else 0) | (0x40 if not x else 0) | (0x20 if not b else 0) | map_,
        (15 - v) << 3 | L << 2 | pp)


def _mem(a: Asm, map_: int, L: int, pp: int, op: int, reg: int, base: int, disp: int = 0,
         scale: int | None = None, v: int = 0) -> None:
    """Команда с операндом памяти [base + disp32] (scale нет) или [base + RAX·2^scale]."""
    _vex(a, reg >> 3, 0 if scale is None else RAX >> 3, base >> 3, map_, v, L, pp)
    a.b(op)
    if scale is None:
        a.modrm(2, reg & 7, base & 7)
        if base & 7 == RSP:
            a.b(0x24)
        a.u32(disp)
    else:
        a.modrm(2, reg & 7, 4)
        a.b(scale << 6 | (RAX & 7) << 3 | (base & 7))
        a.u32(disp)


def _ld(a: Asm, dst: int, base: int, disp: int = 0, L: int = 1) -> None:
    _mem(a, 1, L, 0, 0x10, dst, base, disp)


def _st(a: Asm, src: int, base: int, disp: int = 0, L: int = 1) -> None:
    _mem(a, 1, L, 0, 0x11, src, base, disp)


def _fma(a: Asm, dst: int, src: int, x: int, L: int = 1) -> None:
    """вектор_dst += вектор_src · вектор_x (vfmadd231ps, регистры)."""
    _vex(a, dst >> 3, 0, x >> 3, 2, src, L, 1)         # регистр rm расширяется битом B
    a.b(0xB8)
    a.modrm(3, dst & 7, x & 7)


def _bc(a: Asm, dst: int, base: int, disp: int = 0, L: int = 1) -> None:
    _mem(a, 2, L, 1, 0x18, dst, base, disp)              # vbroadcastss: одно число во все lanes


def _rr(a: Asm, op: int, dst: int, s1: int, s2: int, L: int = 1, imm: int | None = None) -> None:
    """вектор_dst = s1 ОПЕРАЦИЯ s2 (регистры); imm — байт перестановки."""
    _vex(a, dst >> 3, 0, s2 >> 3, 1, s1, L, 0)
    a.b(op)
    a.modrm(3, dst & 7, s2 & 7)
    if imm is not None:
        a.b(imm)


def _zero(a: Asm, x: int) -> None:
    _rr(a, 0x57, x, x, x)


def _hsum(a: Asm, x: int) -> None:
    """Сумма 8 чисел вектора x — в его младшем числе (черновик — регистр 15)."""
    _vex(a, x >> 3, 0, 1, 3, 0, 1, 1)                    # vextractf128 xmm15, ymm_x, 1: источник — поле reg,
    a.b(0x19)                                            # vvvv зарезервировано (1111)
    a.modrm(3, x & 7, 15)
    a.b(1)
    _rr(a, 0x58, x, x, 15, 0)
    _rr(a, 0xC6, 15, x, x, 0, 0x4E)
    _rr(a, 0x58, x, x, 15, 0)
    _rr(a, 0xC6, 15, x, x, 0, 0xB1)
    _rr(a, 0x58, x, x, 15, 0)


# ---- целые команды, которых нет в Asm ----

def _st64(a: Asm, src: int, base: int, disp: int) -> None:
    a.rex(1, src >> 3, 0, base >> 3)
    a.b(0x89)
    a.modrm(2, src & 7, base & 7)
    a.u32(disp)


def _jz(a: Asm) -> int:
    """Условный переход вперёд по флагу нуля; возврат — метка для _to."""
    pos = len(a.code)
    a.b(0x0F, 0x84)
    a.u32(0)
    return pos


def _to(a: Asm, pos: int) -> None:
    a.code[pos + 2:pos + 6] = (len(a.code) - (pos + 6)).to_bytes(4, "little", signed=True)


def _test(a: Asm, r: int) -> None:
    a.rex(1, r >> 3, 0, r >> 3)                         # оба поля — один регистр
    a.b(0x85)
    a.modrm(3, r & 7, r & 7)


def _and(a: Asm, r: int, imm: int) -> None:
    a.rex(1, 0, 0, r >> 3)
    a.b(0x83)
    a.modrm(3, 4, r & 7)
    a.b(imm)


def _bit(a: Asm, slot: int, mask: int) -> int:
    """test qword [r11 + slot], mask; возврат — метка «бита нет» для _to."""
    a.b(0x49, 0xF7, 0x43, slot, mask, 0, 0, 0)
    return _jz(a)


def _addmem(a: Asm, dst: int, slot: int) -> None:
    """dst += 8 байт из ячейки slot (add r64, [r11 + slot])."""
    a.rex(1, dst >> 3, 0, 1)                            # add r64, [r11 + slot]: reg — приёмник, rm — память
    a.b(0x03)
    a.modrm(1, dst & 7, 3)
    a.b(slot)


def _push(a: Asm) -> None:
    a.b(0x48, 0x81, 0xEC)
    a.u32(FRAME)
    for k in range(10):
        _mem(a, 1, 1, 0, 0x11, 6 + k, RSP, 32 * k)


def _pop(a: Asm) -> None:
    for k in range(10):
        _mem(a, 1, 1, 0, 0x10, 6 + k, RSP, 32 * k)
    a.b(0x48, 0x81, 0xC4)
    a.u32(FRAME)
    _restore_mxcsr(a)
    a.b(0xC5, 0xF8, 0x77)                                # vzeroupper
    a.ret()


def _panels(cols: int, chunks: int) -> list:
    """Разбиение строки на панели: полные (список смещений векторов по chunks штук), затем остаток
    по одному вектору из 8 чисел, затем хвост из 4 чисел (L = 0). Элемент — (смещения, L)."""
    step, out = 8 * chunks, []
    for k in range(cols // step):
        out.append(([32 * (k * chunks + c) for c in range(chunks)], 1))
    rest = (cols % step) // 8
    for c in range(rest):
        out.append(([32 * (cols // 8 - rest + c)], 1))
    if cols % 8:
        out.append(([32 * (cols // 8)], 0))
    return out
