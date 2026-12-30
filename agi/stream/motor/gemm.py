# -*- coding: utf-8 -*-
"""Ядра «записанными блоками»: матрица на все позиции окна за один вызов (этап 500).

Кирпичик: вход — Machine (исполняемая память) и ширина строки cols (кратна 4);
выход — те же три ядра, что в kernels_block.py (block_matvec, block_rmatvec,
block_rank1) с теми же аргументами (W, …, rows, blocks); функция — считать их
в разы быстрее. Сверка — с эталоном Python (ref.r_block_*) в selftest; при
расхождении остаются прежние ядра (avx.py, затем SSE2).

Почему прежние ядра медленные (замер сессии 290: выходной слой словаря — 62 %
шага Башни): они шли «одна строка матрицы на проход по всем позициям», то есть
перечитывали всю матрицу из памяти по разу на каждую позицию окна, и держали
результат в 6 регистрах, поэтому на каждую команду умножения-сложения
приходилось две загрузки. Здесь:

1. РЕГИСТРОВЫЙ БЛОК: блок результата (например, 2 строки матрицы × 4 позиции =
   8 регистров-накопителей) живёт в регистрах до конца строки; на 8
   умножений-сложений приходится 6 загрузок, а процессор делает 2 загрузки и
   2 умножения за такт — ядро больше не ждёт память. Используются все 16
   регистров YMM; младшие 10 из них (YMM6–YMM15) в Windows положено сохранять
   — они сохраняются и восстанавливаются через стек (FRAME байтов).
2. ПАНЕЛИ ПОД КЭШ: большая матрица (выход на словарь — тысячи строк) делится на
   панели, которые помещаются в кэш второго уровня: каждая панель читается из
   памяти один раз, а по позициям окна — уже из кэша. Делит обёртка на Python
   (последний аргумент ядра — строк в панели).
3. ХВОСТ В 4 ЧИСЛА: строка ширины d + 4 (выход словаря со столбцом смещения) —
   целые команды по 8 чисел и одна 128-битная; поэтому AVX2 работает и для
   неё (прежде — только SSE2).

Правила машинного кода — jit.py; команды VEX и целые — gemmvex.py (регистры 0–15). Регистры общего
назначения: R11 — блок аргументов (ячейки 6–9 — «карманы» ядра: счётчик, базы
и шаг), RDX — матрица, R8/R9/RCX — курсоры строк, R10 — курсор строки матрицы,
RAX — счётчик. Аргументы ядер: (массивы…, rows, blocks, panel): rows — полная
высота матрицы (шаг строк), panel — строк матрицы в этом вызове.
"""
from __future__ import annotations

import random
from array import array

from .jit import RAX, RCX, RDX, R8, R9, R10, R11, Asm, Machine
from .gemmvex import (BASEA, BASEX, PAN, STRIDE, _addmem, _and, _bc, _bit, _fma, _hsum, _jz, _ld, _mem,
                      _panels, _pop, _push, _st, _st64, _test, _to, _zero)
from .kernels import Kernels
from .kparts import _pro
from .ref import close, r_block_matvec, r_block_rank1, r_block_rmatvec, rnd, zeros


# ---- ядро 1: Y[j][r] = Σ_i W[r][i]·X[j][i] ----

def _nt_body(a: Asm, cols: int, R: int, J: int) -> None:
    """Блок R строк W × J позиций X. R8 — строка W, R9 — строка X позиции 0, RCX — адрес Y[0][r]."""
    cb = 4 * cols
    for i in range(R * J):
        _zero(a, i)
    # хвост из 4 чисел — ПЕРВЫМ: 128-битная команда обнуляет старшую половину регистра-накопителя,
    # поэтому после полных блоков она стёрла бы их вклад (найдено пробой по позициям)
    for L, off in ([(0, 32 * (cols // 8))] if cols % 8 else []) + [(1, 32 * b) for b in range(cols // 8)]:
        for r in range(R):
            _ld(a, 8 + r, R8, r * cb + off, L)
        for j in range(J):
            _ld(a, 12 + j, R9, j * cb + off, L)
        for r in range(R):
            for j in range(J):
                _fma(a, r * J + j, 8 + r, 12 + j, L)
    _st64(a, RAX, R11, BASEA)                             # счётчик строк — в карман: RAX нужен как индекс
    a.ld64(RAX, R11, STRIDE)                              # шаг строк Y: rows·4
    for r in range(R):
        for j in range(J):
            k = r * J + j
            _hsum(a, k)
            if j == 0:                                           # Y[j][r] = rcx + j·шаг + 4·r
                _mem(a, 1, 0, 2, 0x11, k, RCX, 4 * r)
            elif j < 3:                                         # scale — логарифм множителя у шага (0 → ×1, 1 → ×2)
                _mem(a, 1, 0, 2, 0x11, k, RCX, 4 * r, scale=j - 1)
            else:
                a.addr64(RCX, RAX)                                # позиция 3: курсор на шаг дальше,
                _mem(a, 1, 0, 2, 0x11, k, RCX, 4 * r, scale=1)   # запись в [rcx + 4·r + rax·2] (= 3 шага), затем назад
                a.sub64(RCX, RAX)
    a.ld64(RAX, R11, BASEA)                               # счётчик строк — обратно


def gemm_nt(m: Machine, cols: int):
    """(W, X, Y, rows, blocks, panel): Y[j][r] = Σ_i W[r][i]·X[j][i] по r < panel."""
    cb = 4 * cols
    a = Asm()
    _pro(a)
    _push(a)
    a.ld64(RDX, R11, 0)
    a.ld64(R9, R11, 8)
    a.ld64(R10, R11, 16)
    a.ld64(RAX, R11, 24)
    a.shl64(RAX, 2)
    _st64(a, RAX, R11, STRIDE)
    a.ld64(RCX, R11, 32)
    a.shr64(RCX, 2)
    _test(a, RCX)
    jt = _jz(a)
    j4 = a.here()
    _st64(a, RCX, R11, PAN)
    a.mov64(R8, RDX)
    a.mov64(RCX, R10)
    a.ld64(RAX, R11, 40)
    a.shr64(RAX, 1)
    _test(a, RAX)
    od = _jz(a)
    r4 = a.here()
    _nt_body(a, cols, 2, 4)
    a.add64(R8, 2 * cb)
    a.add64(RCX, 8)
    a.dec64(RAX)
    a.jnz(r4)
    _to(a, od)
    ev = _bit(a, 40, 1)
    _nt_body(a, cols, 1, 4)
    a.add64(R8, cb)
    a.add64(RCX, 4)
    _to(a, ev)
    a.add64(R9, 4 * cb)
    a.ld64(RAX, R11, STRIDE)
    a.shl64(RAX, 2)
    a.addr64(R10, RAX)
    a.ld64(RCX, R11, PAN)
    a.dec64(RCX)
    a.jnz(j4)
    _to(a, jt)
    a.ld64(RCX, R11, 32)
    _and(a, RCX, 3)
    _test(a, RCX)
    end = _jz(a)
    j1 = a.here()
    _st64(a, RCX, R11, PAN)
    a.mov64(R8, RDX)
    a.mov64(RCX, R10)
    a.ld64(RAX, R11, 40)
    a.shr64(RAX, 1)
    _test(a, RAX)
    od1 = _jz(a)
    r1 = a.here()
    _nt_body(a, cols, 2, 1)
    a.add64(R8, 2 * cb)
    a.add64(RCX, 8)
    a.dec64(RAX)
    a.jnz(r1)
    _to(a, od1)
    ev1 = _bit(a, 40, 1)
    _nt_body(a, cols, 1, 1)
    a.add64(R8, cb)
    a.add64(RCX, 4)
    _to(a, ev1)
    a.add64(R9, cb)
    _addmem(a, R10, STRIDE)
    a.ld64(RCX, R11, PAN)
    a.dec64(RCX)
    a.jnz(j1)
    _to(a, end)
    _pop(a)
    return m.load(a)


# ---- ядро 2: Y[j][i] += Σ_r A[j][r]·W[r][i] ----

def _tn_body(a: Asm, cols: int, J: int, offs: list, L: int) -> None:
    """Блок J позиций × панель offs векторов. R9 — строка Y, RDX — панель W, R8 (и RCX) — курсоры A."""
    cb = 4 * cols
    I = len(offs)
    for j in range(J):
        for c, off in enumerate(offs):
            _ld(a, j * I + c, R9, j * cb + off, L)
    a.mov64(R10, RDX)
    a.ld64(R8, R11, BASEA)
    if J == 2:
        a.ld64(RAX, R11, 24)
        a.shl64(RAX, 2)
        a.mov64(RCX, R8)
        a.addr64(RCX, RAX)                               # A[j+1][r] — на rows·4 дальше
    a.ld64(RAX, R11, 40)
    _test(a, RAX)
    done = _jz(a)
    top = a.here()
    for j in range(J):
        _bc(a, J * I + j, (R8, RCX)[j], 0, L)
    for c, off in enumerate(offs):
        _ld(a, J * I + J + c, R10, off, L)
    for j in range(J):
        for c in range(I):
            _fma(a, j * I + c, J * I + j, J * I + J + c, L)
    a.add64(R10, cb)
    a.add64(R8, 4)
    if J == 2:
        a.add64(RCX, 4)
    a.dec64(RAX)
    a.jnz(top)
    _to(a, done)
    for j in range(J):
        for c, off in enumerate(offs):
            _st(a, j * I + c, R9, j * cb + off, L)


def gemm_tn(m: Machine, cols: int):
    """(W, A, Y, rows, blocks, panel): Y[j][i] += Σ_r A[j][r]·W[r][i] по r < panel."""
    cb = 4 * cols
    panels = _panels(cols, 4)
    a = Asm()
    _pro(a)
    _push(a)
    a.ld64(RDX, R11, 0)
    a.ld64(R8, R11, 8)
    a.ld64(R9, R11, 16)
    a.ld64(RCX, R11, 32)
    a.shr64(RCX, 1)
    _test(a, RCX)
    jt = _jz(a)
    j2 = a.here()
    _st64(a, RCX, R11, PAN)
    _st64(a, R8, R11, BASEA)
    for offs, L in panels:
        _tn_body(a, cols, 2, offs, L)
    a.add64(R9, 2 * cb)
    a.ld64(R8, R11, BASEA)                                # база A панели (курсор R8 ушёл вперёд в теле)
    a.ld64(RAX, R11, 24)
    a.shl64(RAX, 3)
    a.addr64(R8, RAX)
    a.ld64(RCX, R11, PAN)
    a.dec64(RCX)
    a.jnz(j2)
    _to(a, jt)
    a.ld64(RCX, R11, 32)
    _and(a, RCX, 1)
    _test(a, RCX)
    end = _jz(a)
    _st64(a, R8, R11, BASEA)
    for offs, L in panels:
        _tn_body(a, cols, 1, offs, L)
    _to(a, end)
    _pop(a)
    return m.load(a)


# ---- ядро 3: W[r][i] += Σ_j A[j][r]·X[j][i] ----

def _ru_body(a: Asm, cols: int, R: int, offs: list, L: int) -> None:
    """Блок R строк W × панель offs. RDX — строка W номер 0 блока; A и X читаются по всем позициям."""
    cb = 4 * cols
    I = len(offs)
    for r in range(R):
        for c, off in enumerate(offs):
            _ld(a, r * I + c, RDX, r * cb + off, L)
    a.ld64(R8, R11, BASEA)
    a.ld64(R9, R11, BASEX)
    a.ld64(RCX, R11, 32)
    _test(a, RCX)
    done = _jz(a)
    top = a.here()
    for r in range(R):
        _bc(a, R * I + r, R8, 4 * r, L)
    for c, off in enumerate(offs):
        _ld(a, R * I + R + c, R9, off, L)
    for r in range(R):
        for c in range(I):
            _fma(a, r * I + c, R * I + r, R * I + R + c, L)
    _addmem(a, R8, STRIDE)
    a.add64(R9, cb)
    a.dec64(RCX)
    a.jnz(top)
    _to(a, done)
    for r in range(R):
        for c, off in enumerate(offs):
            _st(a, r * I + c, RDX, r * cb + off, L)


def _bump(a: Asm, n: int) -> None:
    """Сдвинуть базу A в кармане на n байт (следующий блок строк матрицы)."""
    a.ld64(R8, R11, BASEA)
    a.add64(R8, n)
    _st64(a, R8, R11, BASEA)


def gemm_ru(m: Machine, cols: int):
    """(W, A, X, rows, blocks, panel): W[r][i] += Σ_j A[j][r]·X[j][i] по r < panel."""
    cb = 4 * cols
    panels = _panels(cols, 2)
    a = Asm()
    _pro(a)
    _push(a)
    a.ld64(RDX, R11, 0)
    a.ld64(R8, R11, 8)
    a.ld64(R9, R11, 16)
    _st64(a, R8, R11, BASEA)
    _st64(a, R9, R11, BASEX)
    a.ld64(RAX, R11, 24)
    a.shl64(RAX, 2)
    _st64(a, RAX, R11, STRIDE)
    a.ld64(RAX, R11, 40)
    a.shr64(RAX, 2)
    _test(a, RAX)
    t2 = _jz(a)
    r4 = a.here()
    for offs, L in panels:
        _ru_body(a, cols, 4, offs, L)
    a.add64(RDX, 4 * cb)
    _bump(a, 16)                                         # база A — на 4 строки дальше
    a.dec64(RAX)
    a.jnz(r4)
    _to(a, t2)
    two = _bit(a, 40, 2)
    for offs, L in panels:
        _ru_body(a, cols, 2, offs, L)
    a.add64(RDX, 2 * cb)
    _bump(a, 8)
    _to(a, two)
    one = _bit(a, 40, 1)
    for offs, L in panels:
        _ru_body(a, cols, 1, offs, L)
    _to(a, one)
    _pop(a)
    return m.load(a)


# ---- обёртки: деление на панели, самопроверка, подключение ----

class _Off:
    """Массив со сдвигом в числах (адрес без копирования) — панель большой матрицы."""
    __slots__ = ("a", "off")

    def __init__(self, a, off: int) -> None:
        self.a, self.off = a, off

    def buffer_info(self) -> tuple:
        bi = self.a.buffer_info()
        return bi[0] + 4 * self.off, bi[1] - self.off


def _split(rows: int, cols: int, budget: int) -> list:
    """(смещение строк, строк в панели): панель весит не больше budget байт."""
    step = max(1, budget // (4 * cols))
    return [(r0, min(step, rows - r0)) for r0 in range(0, rows, step)]


def block_matvec(m: Machine, cols: int, budget: int = 1 << 18):
    """Фабрика ядра Y[j][r] = Σ_i W[r][i]·X[j][i]: (W, X, Y, rows, blocks)."""
    k = gemm_nt(m, cols)

    def run(W, X, Y, rows, blocks):
        for r0, n in _split(rows, cols, budget):
            k(W if not r0 else _Off(W, r0 * cols), X, Y if not r0 else _Off(Y, r0), rows, blocks, n)
    return run


def block_rmatvec(m: Machine, cols: int, budget: int = 1 << 18):
    """Фабрика ядра Y[j][i] += Σ_r A[j][r]·W[r][i]: (W, A, Y, rows, blocks)."""
    k = gemm_tn(m, cols)

    def run(W, A, Y, rows, blocks):
        for r0, n in _split(rows, cols, budget):
            k(W if not r0 else _Off(W, r0 * cols), A if not r0 else _Off(A, r0), Y, rows, blocks, n)
    return run


def block_rank1(m: Machine, cols: int, budget: int = 1 << 18):
    """Фабрика ядра W[r][i] += Σ_j A[j][r]·X[j][i]: (W, A, X, rows, blocks)."""
    k = gemm_ru(m, cols)

    def run(W, A, X, rows, blocks):
        for r0, n in _split(rows, cols, budget):
            k(W if not r0 else _Off(W, r0 * cols), A if not r0 else _Off(A, r0), X, rows, blocks, n)
    return run


def selftest(m: Machine) -> list:
    """Сверить три ядра с эталоном Python на разных формах: хвосты строк (ширина с 4 числами в
    остатке), нечётные высоты и позиции, панели по 1 строке и по многу строк (бюджет панели —
    малый и обычный). Возврат — список ошибок (пустой — всё верно)."""
    random.seed(500)
    bad: list[str] = []
    for rows, cols, blocks in ((6, 12, 3), (7, 132, 5), (5, 32, 1), (9, 64, 6), (4, 128, 2), (40, 132, 6)):
        w, xb, ab = rnd(rows * cols), rnd(blocks * cols), rnd(blocks * rows)
        for budget in (1 << 6, 1 << 18):
            tag = "%dx%d x%d бюджет %d" % (rows, cols, blocks, budget)
            y1, y2 = zeros(blocks * rows), zeros(blocks * rows)
            block_matvec(m, cols, budget)(w, xb, y1, rows, blocks)
            r_block_matvec(w, xb, y2, rows, cols, blocks)
            if close(y1, y2) > 2e-4:
                bad.append("gemm block_matvec " + tag)
            g1, g2 = zeros(blocks * cols), zeros(blocks * cols)
            block_rmatvec(m, cols, budget)(w, ab, g1, rows, blocks)
            r_block_rmatvec(w, ab, g2, rows, cols, blocks)
            if close(g1, g2) > 2e-4:
                bad.append("gemm block_rmatvec " + tag)
            w1, w2 = array("f", w), array("f", w)
            block_rank1(m, cols, budget)(w1, ab, xb, rows, blocks)
            r_block_rank1(w2, ab, xb, rows, cols, blocks)
            if close(w1, w2) > 2e-4:
                bad.append("gemm block_rank1 " + tag)
    return bad


_VERDICT: list | None = None


def _pick(k, m: Machine, name: str, make):
    def run(cols: int):
        fn = make(m, cols) if cols % 4 == 0 else None
        return fn if fn is not None else getattr(Kernels, name)(k, cols)
    return run


def upgrade(k, m: Machine) -> bool:
    """Заменить три блочных ядра на записанные блоками, если они сошлись с эталоном.
    Возврат — True, если заменены (иначе ядра не тронуты — вызывающий ставит прежние)."""
    global _VERDICT
    if _VERDICT is None:
        try:
            _VERDICT = selftest(m)
        except Exception as exc:            # noqa: BLE001
            _VERDICT = ["gemm: %s: %s" % (type(exc).__name__, exc)]
    if _VERDICT:
        return False
    for name, make in (("block_matvec", block_matvec), ("block_rmatvec", block_rmatvec), ("block_rank1", block_rank1)):
        setattr(k, name, _pick(k, m, name, make))
    return True
