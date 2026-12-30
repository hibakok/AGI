# -*- coding: utf-8 -*-
"""Слитые ядра окна ВНИМАНИЯ: циклы по окну и головам — одним вызовом машинного кода (этап 496).

Кирпичик: вход — Machine (исполняемая память) или эталон, размеры окна (d, heads, ctx,
масштаб, наклоны ALiBi); выход — объект Window (attnref) с пятью ядрами; функция —
исполнять за один вызов то, что в этапе 495 было сотнями вызовов ядер и тысячами
операций Python на каждый токен. Математика прежняя; сверка — attnref.selftest
(эталон — функции r_* этого файла) и независимый эталон двойной точности в
tools/stage495_check.py.

Ядра (d, heads, ctx, dh = d / heads ≤ 16 — при сборке; длины — при вызове):
- triples(X, IN, T):       IN[j] = [x_{j−1}; x_j; x_{j+1}; 0] — вход-тройки всех позиций
- fwd(KV, Q, P, OUT, S, T, npad):  оценки q·k, масштаб, ALiBi, softmax и взвешенная сумма
                           значений по ВСЕМ головам: P[голова·T + j] — веса внимания,
                           OUT — выход; позиции j < npad — пустые (внимания не получают)
- bwd(KV, P, GOUT, Q, DQ, DKV, S, T, npad):  обратный ход внимания по всем головам:
                           DQ — градиент запроса (пишется целиком), DKV — градиент ключей и
                           значений (прибавляется; пустые строки не трогает)
- scatter(GIN, GX, T):     градиент входа-тройки каждой позиции расходится трём соседям
- adam_rows(E, idx, G, n, α, ε):  шаг Адама n строк матрицы E по своим градиентам G
S — черновик из ctx + 4 чисел (обратный ход хранит в S[ctx] центр головы).
Правила машинного кода — jit.py (регистры RAX, RCX, RDX, R8–R11 и XMM0–XMM5, стек не тронут).
"""
from __future__ import annotations

from . import attnref
from .jit import R8, R9, R10, RAX, RCX, RDX, R11, Asm, Machine, _restore_mxcsr
from .kparts import _adam_consts, _adam_tail, _hsum, _pro, _splat

NEG = attnref.NEG
EXPS = ("c720", "c120", "c24", "c6", "c2", "c1", "c1")      # коэффициенты многочлена exp


# ---- мелкие команды, которых нет в jit.Asm ----

def _cvt(a: Asm, x: int, r: int) -> None:
    """xmm_x = вещественное значение 64-разрядного регистра r (младшее число)."""
    a.b(0xF3)
    a.rex(1, x >> 3, 0, r >> 3)
    a.b(0x0F, 0x2A)
    a.modrm(3, x, r & 7)


def _sub64(a: Asm, dst: int, src: int) -> None:
    """dst -= src (регистры)."""
    a.rex(1, dst >> 3, 0, src >> 3)
    a.b(0x2B)
    a.modrm(3, dst, src)              # у SUB поле reg — приёмник


def _immul(a: Asm, dst: int, base: int, disp: int, imm: int) -> None:
    """dst = 8 байт по адресу base + disp, умноженные на imm."""
    a.rex(1, dst >> 3, 0, base >> 3)
    a.b(0x69)
    a.modrm(2, dst, base)
    a.u32(disp)
    a.u32(imm)


def _opmem(a: Asm, opcode: int, dst: int, base: int, disp: int) -> None:
    """xmm_dst = xmm_dst ОПЕРАЦИЯ 4 числа по адресу base + disp."""
    a.rex(0, dst >> 3, 0, base >> 3)
    a.b(0x0F, opcode)
    a.modrm(2, dst, base)
    a.u32(disp)


def _bc(a: Asm, x: int, base: int, disp: int = 0) -> None:
    """xmm_x = число по адресу base + disp, повторённое 4 раза."""
    a.ldss(x, base, disp)
    a.opimm(0xC6, x, x, 0)


def _zero(a: Asm, x: int) -> None:
    a.op(0x57, x, x)


def _skip(a: Asm) -> int:
    """Пропустить следующий цикл, если RAX = 0 (иначе dec/jnz крутился бы 2^64 раз)."""
    a.b(0x48, 0x85, 0xC0)
    a.b(0x0F, 0x84)                        # je rel32: тело цикла бывает длиннее 127 байт
    a.u32(0)
    return len(a.code) - 4


def _patch(a: Asm, pos: int) -> None:
    a.code[pos:pos + 4] = (len(a.code) - (pos + 4)).to_bytes(4, "little", signed=True)


def _loop(a: Asm, top: int) -> None:
    a.dec64(RAX)
    a.jnz(top)


def _dot(a: Asm, nb: int, kb: int, off_b: int, off_k: int, chunks: int) -> None:
    """Скалярное произведение dh-полей: nb — строка KV (поле отступает на off_b байт),
    kb — вектор (на off_k). До вызова xmm0..3 обнулить; результат — во всех числах xmm0."""
    for c in range(chunks):
        a.ldps(4, nb, off_b + 16 * c)
        a.ldps(5, kb, off_k + 16 * c)
        a.op(0x59, 4, 5)
        a.op(0x58, c, 4)
    for k in range(1, chunks):
        a.op(0x58, 0, k)
    _hsum(a, 0, 5)


def _rows(a: Asm, body) -> None:
    """Обойти T строк: первая (без левого соседа), средние, последняя (без правого).
    body(left, right) — одна строка; R8 — строка входа, R9 — строка выхода; T ≥ 2."""
    body(False, True)
    a.b(0x48, 0x83, 0xE8, 2)                 # RAX -= 2
    pos = _skip(a)
    top = a.here()
    body(True, True)
    _loop(a, top)
    _patch(a, pos)
    body(True, False)


# ---- сборка машинного кода ----

def _m_triples(m: Machine, d: int):
    a = Asm()
    _pro(a)
    a.ld64(R8, R11, 0)
    a.ld64(R9, R11, 8)
    a.ld64(RAX, R11, 16)

    def body(left: bool, right: bool) -> None:
        for c in range(d // 4):
            if left:
                a.ldps(0, R8, 16 * c - 4 * d)
            else:
                _zero(a, 0)
            a.stps(0, R9, 16 * c)
            a.ldps(0, R8, 16 * c)
            a.stps(0, R9, 16 * c + 4 * d)
            if right:
                a.ldps(0, R8, 16 * c + 4 * d)
            else:
                _zero(a, 0)
            a.stps(0, R9, 16 * c + 8 * d)
            _zero(a, 0)
            a.stps(0, R9, 16 * c + 12 * d)
        a.add64(R8, 4 * d)
        a.add64(R9, 16 * d)

    _rows(a, body)
    _restore_mxcsr(a)
    a.ret()
    return m.load(a)


def _m_scatter(m: Machine, d: int):
    a = Asm()
    _pro(a)
    a.ld64(R8, R11, 0)
    a.ld64(R9, R11, 8)
    a.ld64(RAX, R11, 16)

    def body(left: bool, right: bool) -> None:
        for c in range(d // 4):
            a.ldps(0, R8, 16 * c + 4 * d)
            if left:
                _opmem(a, 0x58, 0, R8, 16 * c - 8 * d)
            if right:
                _opmem(a, 0x58, 0, R8, 16 * c + 16 * d)
            a.stps(0, R9, 16 * c)
        a.add64(R8, 16 * d)
        a.add64(R9, 4 * d)

    _rows(a, body)
    _restore_mxcsr(a)
    a.ret()
    return m.load(a)


def _m_adam_rows(m: Machine, d: int, om: int, ov: int):
    a = Asm()
    _pro(a)
    a.ld64(R8, R11, 0)
    a.ld64(R9, R11, 8)
    a.ld64(R10, R11, 16)
    a.ld64(RAX, R11, 24)
    _splat(a, 4, 32)
    _splat(a, 5, 40)
    top = a.here()
    a.imul64(RDX, R9, 4 * d)
    for c in range(d // 4):
        a.ldps(1, R10, 16 * c)
        a.ldps(2, R8, ov + 16 * c, RDX)
        _adam_tail(a, 1, R8, 16 * c, RDX, om, ov)
    a.add64(R9, 8)
    a.add64(R10, 4 * d)
    a.dec64(RAX)
    a.jnz(top)
    _restore_mxcsr(a)
    a.ret()
    _adam_consts(a)
    return m.load(a)


def _m_fwd(m: Machine, d: int, heads: int, dh: int, scale: float, slopes: list[float]):
    a = Asm()
    _pro(a)
    chunks = dh // 4
    a.ld64(RDX, R11, 24)                                 # OUT — на всё ядро
    for h in range(heads):
        ko, vo = h * dh * 4, (d + h * dh) * 4
        a.ld64(RCX, R11, 32)                             # S
        a.ld64(RAX, R11, 48)                             # npad
        pos = _skip(a)
        neg = a.here()
        a.ldconst(0, "neg")
        a.stss(0, RCX)
        a.add64(RCX, 4)
        _loop(a, neg)
        _patch(a, pos)
        a.ld64(R8, R11, 0)                               # KV + npad·2d
        _immul(a, RAX, R11, 48, 8 * d)
        a.addr64(R8, RAX)
        a.ld64(RAX, R11, 40)
        a.ld64(R9, R11, 48)
        _sub64(a, RAX, R9)
        a.ld64(R9, R11, 8)                               # Q
        sc = a.here()
        for c in range(chunks):
            _zero(a, c)
        _dot(a, R8, R9, ko, ko, chunks)
        a.opmem(0x59, 0, "s%d" % h)
        _zero(a, 1)
        _cvt(a, 1, RAX)
        a.opmem(0x5C, 1, "one")
        a.opmem(0x59, 1, "b%d" % h)
        a.op(0x5C, 0, 1)
        a.stss(0, RCX)
        a.add64(RCX, 4)
        a.add64(R8, 8 * d)
        _loop(a, sc)
        a.ld64(R10, R11, 16)                             # P + голова·T
        if h:
            _immul(a, RAX, R11, 40, 4 * h)
            a.addr64(R10, RAX)
        a.ld64(RCX, R11, 32)
        a.ld64(RAX, R11, 40)
        a.shr64(RAX, 2)
        a.ldconst(0, "ninf")
        mx = a.here()
        a.ldps(1, RCX)
        a.op(0x5F, 0, 1)
        a.add64(RCX, 16)
        _loop(a, mx)
        _hsum(a, 0, 1, 0x5F)
        a.op(0x28, 5, 0)                                  # максимум → xmm5
        a.ld64(RCX, R11, 32)
        a.mov64(R9, R10)
        a.ld64(RAX, R11, 40)
        a.shr64(RAX, 2)
        _zero(a, 4)
        ex = a.here()
        a.ldps(0, RCX)
        a.op(0x5C, 0, 5)
        a.opmem(0x59, 0, "log2e")
        a.opmem(0x5F, 0, "m126")
        a.op66(0x5B, 1, 0)
        a.op(0x5B, 2, 1)
        a.op(0x5C, 0, 2)
        a.opmem(0x59, 0, "ln2")
        a.ldconst(3, "c720")
        for name in EXPS:
            a.op(0x59, 3, 0)
            a.opmem(0x58, 3, name)
        a.opmem(0xFE, 1, "i127", p66=True)
        a.opimm(0x72, 6, 1, 23, True)                     # 2^k: (k + 127) << 23 — целое в xmm1
        a.op(0x59, 3, 1)
        a.stps(3, R9)
        a.op(0x58, 4, 3)
        a.add64(RCX, 16)
        a.add64(R9, 16)
        _loop(a, ex)
        _hsum(a, 4, 0)
        a.ldconst(0, "one")
        a.op(0x5E, 0, 4)                                  # 1 / сумма
        a.mov64(RCX, R10)
        a.ld64(RAX, R11, 40)
        a.shr64(RAX, 2)
        sp = a.here()
        a.ldps(1, RCX)
        a.op(0x59, 1, 0)
        a.stps(1, RCX)
        a.add64(RCX, 16)
        _loop(a, sp)
        a.ld64(R8, R11, 0)                               # значения: Σ p_j·v_j
        _immul(a, RAX, R11, 48, 8 * d)
        a.addr64(R8, RAX)
        a.mov64(RCX, R10)
        _immul(a, RAX, R11, 48, 4)
        a.addr64(RCX, RAX)
        a.ld64(RAX, R11, 40)
        a.ld64(R9, R11, 48)
        _sub64(a, RAX, R9)
        for c in range(chunks):
            _zero(a, c)
        vs = a.here()
        _bc(a, 5, RCX)
        for c in range(chunks):
            a.ldps(4, R8, vo + 16 * c)
            a.op(0x59, 4, 5)
            a.op(0x58, c, 4)
        a.add64(RCX, 4)
        a.add64(R8, 8 * d)
        _loop(a, vs)
        for c in range(chunks):
            a.stps(c, RDX, h * dh * 4 + 16 * c)
    _restore_mxcsr(a)
    a.ret()
    a.const4("neg", NEG)
    a.const4("one", 1.0)
    a.const4("ninf", float("-inf"))
    for h in range(heads):
        a.const4("s%d" % h, scale)
        a.const4("b%d" % h, slopes[h])
    a.const4("log2e", 1.4426950408889634)
    a.const4("ln2", 0.6931471805599453)
    a.const4("m126", -126.0)
    for name, v in zip(EXPS, (1.0 / 720, 1.0 / 120, 1.0 / 24, 1.0 / 6, 0.5, 1.0, 1.0)):
        a.const4(name, v)
    a.const4i("i127", 127)
    return m.load(a)


def _m_bwd(m: Machine, d: int, heads: int, dh: int, ctx: int, scale: float):
    a = Asm()
    _pro(a)
    chunks = dh // 4

    def head_ptrs(h: int) -> None:
        """R10 = P + голова·T + npad; RCX = S + npad; RAX = T − npad; R9 = S."""
        a.ld64(R10, R11, 8)
        if h:
            _immul(a, RAX, R11, 56, 4 * h)
            a.addr64(R10, RAX)
        _immul(a, RAX, R11, 64, 4)
        a.addr64(R10, RAX)
        a.ld64(RCX, R11, 48)
        _immul(a, RAX, R11, 64, 4)
        a.addr64(RCX, RAX)
        a.ld64(RAX, R11, 56)
        a.ld64(R9, R11, 64)
        _sub64(a, RAX, R9)
        a.ld64(R9, R11, 48)

    for h in range(heads):
        ko, vo = h * dh * 4, (d + h * dh) * 4
        a.ld64(R8, R11, 0)                               # dp_j = v_j·gout → S[j]
        _immul(a, RAX, R11, 64, 8 * d)
        a.addr64(R8, RAX)
        a.ld64(R9, R11, 16)
        a.ld64(RCX, R11, 48)
        _immul(a, RAX, R11, 64, 4)
        a.addr64(RCX, RAX)
        a.ld64(RAX, R11, 56)
        a.ld64(R10, R11, 64)
        _sub64(a, RAX, R10)
        p1 = a.here()
        for c in range(chunks):
            _zero(a, c)
        _dot(a, R8, R9, vo, ko, chunks)
        a.stss(0, RCX)
        a.add64(RCX, 4)
        a.add64(R8, 8 * d)
        _loop(a, p1)
        head_ptrs(h)                                     # центр = Σ P_j·dp_j → S[ctx]
        _zero(a, 0)
        p1b = a.here()
        _bc(a, 1, RCX)
        _bc(a, 2, R10)
        a.op(0x59, 1, 2)
        a.op(0x58, 0, 1)
        a.add64(RCX, 4)
        a.add64(R10, 4)
        _loop(a, p1b)
        a.stss(0, R9, ctx * 4)
        head_ptrs(h)                                     # ds_j = P_j·(dp_j − центр)·scale → S[j] (этап 499: масштаб как в прямом ходе)
        a.ldconst(4, "scale")
        p2 = a.here()
        _bc(a, 0, RCX)
        _bc(a, 3, R9, ctx * 4)
        a.op(0x5C, 0, 3)
        _bc(a, 1, R10)
        a.op(0x59, 0, 1)
        a.op(0x59, 0, 4)
        a.stss(0, RCX)
        a.add64(RCX, 4)
        a.add64(R10, 4)
        _loop(a, p2)
        a.ld64(R8, R11, 0)                               # dq += ds·k; dK += ds·q
        _immul(a, RAX, R11, 64, 8 * d)
        a.addr64(R8, RAX)
        a.ld64(RDX, R11, 40)
        _immul(a, RAX, R11, 64, 8 * d)
        a.addr64(RDX, RAX)
        a.ld64(R9, R11, 24)
        a.ld64(RCX, R11, 48)
        _immul(a, RAX, R11, 64, 4)
        a.addr64(RCX, RAX)
        a.ld64(RAX, R11, 56)
        a.ld64(R10, R11, 64)
        _sub64(a, RAX, R10)
        for c in range(chunks):
            _zero(a, c)
        p2b = a.here()
        _bc(a, 5, RCX)
        for c in range(chunks):
            a.ldps(4, R8, ko + 16 * c)
            a.op(0x59, 4, 5)
            a.op(0x58, c, 4)
            a.ldps(4, R9, ko + 16 * c)
            a.op(0x59, 4, 5)
            _opmem(a, 0x58, 4, RDX, ko + 16 * c)
            a.stps(4, RDX, ko + 16 * c)
        a.add64(RCX, 4)
        a.add64(R8, 8 * d)
        a.add64(RDX, 8 * d)
        _loop(a, p2b)
        a.ld64(R9, R11, 32)
        for c in range(chunks):
            a.stps(c, R9, ko + 16 * c)
        a.ld64(R9, R11, 16)                              # dV += P_j·gout
        a.ld64(R10, R11, 8)
        if h:
            _immul(a, RAX, R11, 56, 4 * h)
            a.addr64(R10, RAX)
        _immul(a, RAX, R11, 64, 4)
        a.addr64(R10, RAX)
        a.ld64(RDX, R11, 40)
        _immul(a, RAX, R11, 64, 8 * d)
        a.addr64(RDX, RAX)
        a.ld64(RAX, R11, 56)
        a.ld64(RCX, R11, 64)
        _sub64(a, RAX, RCX)
        p3 = a.here()
        _bc(a, 5, R10)
        for c in range(chunks):
            a.ldps(4, R9, ko + 16 * c)
            a.op(0x59, 4, 5)
            _opmem(a, 0x58, 4, RDX, vo + 16 * c)
            a.stps(4, RDX, vo + 16 * c)
        a.add64(R10, 4)
        a.add64(RDX, 8 * d)
        _loop(a, p3)
    _restore_mxcsr(a)
    a.ret()
    a.const4("scale", scale)
    return m.load(a)


def machine(k, d: int, heads: int, ctx: int, scale: float, slopes: list[float], om: int, ov: int) -> Window:
    """Собрать пять ядер окна из машинного кода (k — Kernels с исполняемой памятью m)."""
    if d % heads or (d // heads) % 4 or d // heads > 16 or d % 4:
        raise ValueError("d кратно heads и 4; d / heads кратно 4 и не больше 16")
    m, dh = k.m, d // heads
    return attnref.Window(d, heads, ctx, _m_triples(m, d), _m_fwd(m, d, heads, dh, scale, slopes),
                  _m_bwd(m, d, heads, dh, ctx, scale), _m_scatter(m, d), _m_adam_rows(m, d, om, ov))


# ---- сборка с самопроверкой ----

_CACHE: dict = {}
_VERDICT: list[str] | None = None


def build(k, d: int, heads: int, ctx: int, scale: float, slopes: list[float], om: int, ov: int) -> Window:
    """Ядра окна заданной конфигурации: машинный код (после самопроверки) или эталон Python.
    Ядра одной конфигурации собираются один раз за процесс."""
    key = (getattr(k, "ref", False), d, heads, ctx, scale, tuple(slopes), om, ov)
    if key not in _CACHE:
        _CACHE[key] = attnref.python(d, heads, ctx, scale, slopes, om, ov) if key[0] or verdict() else \
            machine(k, d, heads, ctx, scale, slopes, om, ov)
    return _CACHE[key]


def verdict() -> list[str]:
    """Итог самопроверки машинных ядер окна (пустой список — всё верно; эталон и
    самопроверка — attnref.py); считается один раз за процесс."""
    global _VERDICT
    if _VERDICT is None:
        from .ref import build as base
        k, errs = base()
        _VERDICT = attnref.selftest(k, errs, machine)
    return _VERDICT
