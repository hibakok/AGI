# -*- coding: utf-8 -*-
"""Ядра AVX2+FMA для Мотора: 8 чисел за операцию и слитое умножение-сложение (этап 496).

Кирпичик: вход — Machine (исполняемая память) и ширины строк; выход — те же ядра, что
в kernels.py (block_matvec, block_rmatvec, block_rank1), но командами AVX2 (256-битные
регистры) и FMA (vfmadd231ps: a += b·c одной командой); функция — снимать потолок счёта
с тяжёлых блочных ядер Внимания (замер этапа 496: 55% времени шага приходится на них,
SSE2 там работает у предела — 4 произведения за две команды).

Правила:
- AVX2 и FMA есть на любом процессоре x86-64 с 2013 года; доступность проверяется
  командой CPUID (detect): лист 1 — OSXSAVE и AVX, XGETBV — операционная система
  разрешила состояние YMM, лист 7 — AVX2; лист 1 — FMA. Чего нет — ядра остаются SSE2.
- Команды VEX: трёхбайтовый префикс C4 (карта 0F / 0F38 / 0F3A, ширина L, префикс pp);
  используются только YMM0–YMM5 (их можно портить в обеих системах вызова);
  перед возвратом — VZEROUPPER (иначе legacy-SSE код Мотора платит за переход).
- Ширина строки кратна 8; иначе — возврат None, вызывающий оставляет ядро SSE2.
- Сверка с эталоном Python (ref.r_block_*) — upgrade(): расхождение выключает AVX2.
"""
from __future__ import annotations

import random
from array import array

from .jit import RAX, RCX, RDX, R8, R9, R10, R11, Asm, Kernel, Machine, _restore_mxcsr
from .kernels import Kernels
from .kparts import _pro
from .ref import close, r_block_matvec, r_block_rank1, r_block_rmatvec, rnd, zeros


# ---- команды VEX (трёхбайтовый префикс C4) ----

def _vex(a: Asm, r: bool, x: bool, b: bool, map_: int, w: int, v: int, L: int, pp: int) -> None:
    """Префикс VEX: r/x/b — поле reg/индекс/rm называет регистр 8–15; map_ — 1 (0F),
    2 (0F38) или 3 (0F3A); v — регистр второго операнда (vvvv, хранится инверсно)."""
    a.b(0xC4, (0x80 if not r else 0) | (0x40 if not x else 0) | (0x20 if not b else 0) | map_,
        (w << 7) | ((15 - v) << 3) | (L << 2) | pp)


def _vld(a: Asm, dst: int, base: int, disp: int) -> None:
    """ymm_dst = 8 чисел по адресу base + disp."""
    _vex(a, False, False, base >> 3, 1, 0, 0, 1, 0)
    a.b(0x10)
    a.modrm(2, dst, base)
    a.u32(disp)


def _vst(a: Asm, src: int, base: int, disp: int) -> None:
    """8 чисел по адресу base + disp = ymm_src."""
    _vex(a, False, False, base >> 3, 1, 0, 0, 1, 0)
    a.b(0x11)
    a.modrm(2, src, base)
    a.u32(disp)


def _vfma(a: Asm, dst: int, src: int, base: int, disp: int) -> None:
    """ymm_dst += ymm_src · 8 чисел по адресу base + disp (vfmadd231ps, карта 0F38)."""
    _vex(a, False, False, base >> 3, 2, 0, src, 1, 1)
    a.b(0xB8)
    a.modrm(2, dst, base)
    a.u32(disp)


def _vbc(a: Asm, dst: int, base: int) -> None:
    """ymm_dst = одно число по адресу base, повторённое 8 раз (vbroadcastss, карта 0F38)."""
    _vex(a, False, False, base >> 3, 2, 0, 0, 1, 1)
    a.b(0x18)
    a.modrm(2, dst, base)
    a.u32(0)


def _vop(a: Asm, opcode: int, dst: int, s1: int, s2: int, L: int = 1) -> None:
    """ymm/xmm_dst = s1 ОПЕРАЦИЯ s2 (карта 0F; L = 0 — 128 бит)."""
    _vex(a, False, False, False, 1, 0, s1, L, 0)
    a.b(opcode)
    a.modrm(3, dst, s2)


def _vextract(a: Asm, dst: int, src: int, imm: int) -> None:
    """xmm_dst = половина imm регистра ymm_src (vextractf128, карта 0F3A: у этой команды
    источник — поле reg, приёмник — rm)."""
    _vex(a, False, False, False, 3, 0, src, 1, 1)
    a.b(0x19)
    a.modrm(3, src, dst)
    a.b(imm)


def _vshuf(a: Asm, dst: int, s1: int, s2: int, imm: int) -> None:
    """vshufps xmm_dst, xmm_s1, xmm_s2, imm (карта 0F, 128 бит)."""
    _vex(a, False, False, False, 1, 0, s1, 0, 0)
    a.b(0xC6)
    a.modrm(3, dst, s2)
    a.b(imm)


def _vzero(a: Asm, x: int) -> None:
    _vop(a, 0x57, x, x, x)


def _yhsum(a: Asm, x: int) -> None:
    """Сумма 8 чисел ymm_x — во всех числах xmm_x (xmm5 — черновик)."""
    _vextract(a, 5, x, 1)
    _vop(a, 0x58, x, x, 5, 0)
    _vshuf(a, 5, x, x, 0x4E)
    _vop(a, 0x58, x, x, 5, 0)
    _vop(a, 0x28, 5, x, x, 0)               # копия новой суммы — в черновик
    _vshuf(a, 5, 5, 5, 0xB1)
    _vop(a, 0x58, x, x, 5, 0)


def _vret(a: Asm) -> None:
    _restore_mxcsr(a)
    a.b(0xC5, 0xF8, 0x77)                  # vzeroupper
    a.ret()


# ---- определение процессора ----

_DETECTED: list | None = None


def detect(m: Machine) -> tuple[bool, bool]:
    """(AVX2, FMA) доступны ли процессору И разрешены ли системой. Одна проверка на процесс."""
    global _DETECTED
    if _DETECTED is None:
        try:
            _DETECTED = _cpuid(m)
        except Exception:                   # noqa: BLE001 — любая неудача: считаем, что AVX2 нет
            _DETECTED = (False, False)
    return _DETECTED[0], _DETECTED[1]


def _cpuid(m: Machine) -> tuple[bool, bool]:
    a = Asm()
    _pro(a)
    a.b(0x53)                               # push rbx (сохранить: rbx нельзя портить)
    a.b(0xB8, 1, 0, 0, 0)                   # eax = 1
    a.b(0x0F, 0xA2)                         # cpuid
    a.b(0x41, 0x89, 0xC8)                   # r8d = ecx  (лист 1: бит 12 — FMA)
    a.b(0x89, 0xCA)                         # edx = ecx
    a.b(0xC1, 0xEA, 27)                     # edx >>= 27  (бит OSXSAVE)
    a.b(0x85, 0xD2)                         # test edx, edx
    a.b(0x74, 0)                            # je нет_avx
    je = len(a.code) - 1
    a.b(0x31, 0xC9)                         # ecx = 0
    a.b(0x0F, 0x01, 0xD0)                   # xgetbv -> edx:eax
    a.b(0x83, 0xE0, 0x06)                   # eax &= 6 (состояния XMM и YMM разрешены)
    a.b(0x83, 0xF8, 0x06)                   # cmp eax, 6
    a.b(0x75, 0)                            # jne нет_avx
    jne = len(a.code) - 1
    a.b(0xB8, 7, 0, 0, 0)                   # eax = 7
    a.b(0x31, 0xC9)                         # ecx = 0
    a.b(0x0F, 0xA2)                         # cpuid
    a.b(0xC1, 0xEB, 5)                      # ebx >>= 5   (бит AVX2)
    a.b(0x83, 0xE3, 1)                      # ebx &= 1
    a.b(0x41, 0xC1, 0xE8, 12)               # r8d >>= 12
    a.b(0x41, 0x83, 0xE0, 1)                # r8d &= 1
    a.b(0x41, 0x89, 0x1B)                   # [r11 + 0] = ebx
    a.b(0x45, 0x89, 0x43, 8)                # [r11 + 8] = r8d
    a.b(0x5B, 0xC3)                         # pop rbx; ret
    no = len(a.code)
    a.b(0x49, 0xC7, 0x03, 0, 0, 0, 0)       # нет_avx: [r11 + 0] = 0
    a.b(0x49, 0xC7, 0x43, 8, 0, 0, 0, 0)    #           [r11 + 8] = 0
    a.b(0x5B, 0xC3)                         # pop rbx; ret
    a.code[je] = no - (je + 1)
    a.code[jne] = no - (jne + 1)
    k = m.load(a)
    k()
    return bool(k._block[0]), bool(k._block[1])


# ---- ядра ----

def _head(a: Asm) -> None:
    """Общее начало блочных ядер: RDX — матрица, R9 — строки входа, R10 — выход, RCX — блоки,
    R8 — строка матрицы; RAX — строки в блоке (перезаряжается на каждый блок)."""
    _pro(a)
    a.ld64(RDX, R11, 0)
    a.ld64(R9, R11, 8)
    a.ld64(R10, R11, 16)
    a.ld64(RCX, R11, 32)
    a.mov64(R8, RDX)


def block_matvec(m: Machine, cols: int):
    """(W, X, Y, rows, blocks): Y[j][r] = Σ_i W[r][i]·X[j][i] — как kernels.block_matvec, 8 чисел и FMA."""
    if cols % 8:
        return None
    a = Asm()
    _head(a)
    outer = a.here()
    a.ld64(RAX, R11, 24)
    top = a.here()
    for r in range(4):
        _vzero(a, r)
    for blk in range(cols // 8):
        _vld(a, 4, R9, 32 * blk)
        _vfma(a, blk % 4, 4, R8, 32 * blk)
    _vop(a, 0x58, 0, 0, 1)
    _vop(a, 0x58, 2, 2, 3)
    _vop(a, 0x58, 0, 0, 2)
    _yhsum(a, 0)
    a.stss(0, R10)
    a.add64(R10, 4)
    a.add64(R8, 4 * cols)
    a.dec64(RAX)
    a.jnz(top)
    a.add64(R9, 4 * cols)
    a.mov64(R8, RDX)
    a.dec64(RCX)
    a.jnz(outer)
    _vret(a)
    return m.load(a)


def block_rmatvec(m: Machine, cols: int):
    """(W, A, Y, rows, blocks): Y[j][i] += Σ_r A[j][r]·W[r][i] — как kernels.block_rmatvec, 8 чисел и FMA."""
    if cols % 8:
        return None
    a = Asm()
    _head(a)
    outer = a.here()
    a.ld64(RAX, R11, 24)
    top = a.here()
    _vbc(a, 0, R9)
    for blk in range(cols // 8):
        _vld(a, 4, R10, 32 * blk)
        _vfma(a, 4, 0, R8, 32 * blk)
        _vst(a, 4, R10, 32 * blk)
    a.add64(R8, 4 * cols)
    a.add64(R9, 4)
    a.dec64(RAX)
    a.jnz(top)
    a.add64(R10, 4 * cols)
    a.mov64(R8, RDX)
    a.dec64(RCX)
    a.jnz(outer)
    _vret(a)
    return m.load(a)


def block_rank1(m: Machine, cols: int):
    """(W, A, X, rows, blocks): W[r][i] += Σ_j A[j][r]·X[j][i] — как kernels.block_rank1, 8 чисел и FMA."""
    if cols % 8:
        return None
    a = Asm()
    _head(a)
    outer = a.here()
    a.ld64(RAX, R11, 24)
    top = a.here()
    _vbc(a, 0, R9)
    for blk in range(cols // 8):
        _vld(a, 4, R8, 32 * blk)
        _vfma(a, 4, 0, R10, 32 * blk)
        _vst(a, 4, R8, 32 * blk)
    a.add64(R8, 4 * cols)
    a.add64(R9, 4)
    a.dec64(RAX)
    a.jnz(top)
    a.add64(R10, 4 * cols)
    a.mov64(R8, RDX)
    a.dec64(RCX)
    a.jnz(outer)
    _vret(a)
    return m.load(a)


# ---- проверка и подключение ----

def selftest(m: Machine) -> list[str]:
    """Сверить AVX2-ядра с эталоном Python на случайных числах (шаг 4 и 8 чисел). Возврат — ошибки."""
    random.seed(496)
    bad: list[str] = []
    for cols in (32, 64):
        rows, blocks = 6, 3
        w = rnd(rows * cols)
        xb, ab = rnd(blocks * cols), rnd(blocks * rows)
        y1, y2 = zeros(blocks * rows), zeros(blocks * rows)
        block_matvec(m, cols)(w, xb, y1, rows, blocks)
        r_block_matvec(w, xb, y2, rows, cols, blocks)
        if close(y1, y2) > 2e-4:
            bad.append("avx2 block_matvec cols=%d" % cols)
        w1, w2 = array("f", w), array("f", w)
        g1, g2 = zeros(blocks * cols), zeros(blocks * cols)
        block_rmatvec(m, cols)(w, ab, g1, rows, blocks)
        r_block_rmatvec(w, ab, g2, rows, cols, blocks)
        if close(g1, g2) > 2e-4:
            bad.append("avx2 block_rmatvec cols=%d" % cols)
        block_rank1(m, cols)(w1, ab, xb, rows, blocks)
        r_block_rank1(w2, ab, xb, rows, cols, blocks)
        if close(w1, w2) > 2e-4:
            bad.append("avx2 block_rank1 cols=%d" % cols)
    return bad




_VERDICT: list[str] | None = None
_FLAG: dict = {}


def upgrade(k, m: Machine):
    """Заменить в объекте ядер три блочных ядра на AVX2-версии, если процессор и система их дают
    и они сошлись с эталоном; иначе вернуть ядра прежними (SSE2)."""
    global _VERDICT
    if _VERDICT is None:
        try:
            _VERDICT = [] if detect(m) == (True, True) and not selftest(m) else ["AVX2/FMA недоступны или не сошлись"]
        except Exception as exc:            # noqa: BLE001
            _VERDICT = ["%s: %s" % (type(exc).__name__, exc)]
    if _VERDICT:
        return k
    from . import gemm                   # этап 500: ядра «записанными блоками» (16 регистров, панели под кэш) —
    if gemm.upgrade(k, m):               # быстрее этих в 1,6–2,8 раза; не сошлись с эталоном — прежние AVX2-ядра
        return k
    for name, make in (("block_matvec", block_matvec), ("block_rmatvec", block_rmatvec), ("block_rank1", block_rank1)):
        setattr(k, name, _pick(k, m, name, make))
    return k


def _pick(k, m: Machine, name: str, make):
    def run(cols: int):
        fn = make(m, cols)
        return fn if fn is not None else getattr(Kernels, name)(k, cols)
    return run

