# -*- coding: utf-8 -*-
"""Ядра RMS-нормы для глубоких сетей на Моторе (этап 498).

Кирпичик: вход — Machine (исполняемая память) или эталон; выход — ядро нормы
одной ширины d; функция — нормировать каждую строку блока (T строк по d чисел,
шаг строк xs) на её среднеквадратичную величину и умножить на обучаемый вес g:
    y_i = x_i / sqrt(mean(x²) + eps) · g_i            (rmsnorm — одним вызовом весь блок)
и обратный ход — по градиенту dy выдать градиенты dx (шаг строк xs) и dg (сумма
по всем строкам блока):
    u_i = g_i·dy_i;  c = Σ_j x̂_j·u_j  (x̂ = x·s);  dx_i = s·(u_i − x̂_i·c/d);  dg_i += dy_i·x̂_i.
(вывод: dx_i = s·u_i − (Σ_j u_j·x_j)·s³·x_i/d; замена x̂ = x·s даёт вид выше — сверено конечными
разностями; урок сессии 288: расхождение «машина против эталона» бывает ошибкой ФОРМУЛЫ, а не кода).

Зачем: глубокая сеть (стек блоков с остаточной связью) без нормы не учится —
сумма в остаточном потоке растёт с глубиной. RMSNorm (Zhang, Sennrich, 2019) —
самая простая норма: ни среднего, ни смещения, одна обучаемая шкала на вход.

Сборка — как у всех ядер Мотора: SSE2, только регистры RAX, RCX, RDX, R8–R10 и
XMM0–XMM5; ширина d и шаги строк известны при сборке (развёрнуты в код), число
строк T и eps — при вызове. Эталон на Python (запасной путь) и самопроверка —
здесь же (r_rmsnorm, r_rmsnorm_bwd, norm_selftest); сверку зовёт ref.selftest.
"""
from __future__ import annotations

import math
import random
from array import array

from .jit import R8, R9, R10, RAX, RCX, RDX, Asm, Kernel, Machine
from .kparts import _hsum, _jnz, _pro, _splat


class NormKernels:
    """Примесь машинных ядер нормы: rmsnorm(d, xs, ys), rmsnorm_bwd(d, xs, ys)."""

    m: Machine

    def _s_of(self, a: Asm, d: int, x: int) -> None:
        """Общее начало строки: xmm0 = 1/sqrt(mean(x²) + eps) по строке x (xmm5 — eps)."""
        a.op(0x57, 0, 0)
        for blk in range(d // 4):
            a.ldps(1, x, 16 * blk)
            a.op(0x59, 1, 1)                              # x²
            a.op(0x58, 0, 1)
        _hsum(a, 0, 1)
        a.opmem(0x59, 0, "inv_d")                         # mean(x²)
        a.op(0x58, 0, 5)                                  # + eps
        a.op(0x51, 0, 0)                                  # sqrt
        a.ldconst(1, "one")
        a.op(0x5E, 1, 0)                                  # 1/sqrt(...)

    def rmsnorm(self, d: int, xs: int, ys: int) -> Kernel:
        """(x, y, g, T, eps): строки блока x (шаг xs) → нормированные и умноженные на g — в y (шаг ys)."""
        a = Asm()
        _pro(a)
        a.ld64(R8, 11, 0)
        a.ld64(R9, 11, 8)
        a.ld64(R10, 11, 16)
        a.ld64(RAX, 11, 24)
        _splat(a, 5, 32)                                  # eps
        top = a.here()
        self._s_of(a, d, R8)
        a.op(0x28, 4, 1)                                  # s — в xmm4
        for blk in range(d // 4):
            a.ldps(2, R8, 16 * blk)
            a.op(0x59, 2, 4)                              # x·s
            a.ldps(3, R10, 16 * blk)
            a.op(0x59, 2, 3)                              # ·g
            a.stps(2, R9, 16 * blk)
        a.add64(R8, 4 * xs)
        a.add64(R9, 4 * ys)
        _jnz(a, top)
        a.const4("inv_d", 1.0 / d)
        a.const4("one", 1.0)
        return self.m.load(a)

    def rmsnorm_bwd(self, d: int, xs: int, ys: int) -> Kernel:
        """(x, g, dy, dx, dg, T, eps): градиенты нормы; dy — шаг ys, dx — шаг xs, dg накапливается."""
        a = Asm()
        _pro(a)
        a.ld64(R8, 11, 0)                                 # x
        a.ld64(R9, 11, 8)                                 # g
        a.ld64(R10, 11, 16)                               # dy
        a.ld64(RCX, 11, 24)                               # dx
        a.ld64(RDX, 11, 32)                               # dg
        a.ld64(RAX, 11, 40)                               # T
        top = a.here()
        _splat(a, 5, 48)                                  # eps — на каждой строке (xmm5 ниже занят накопителем)
        self._s_of(a, d, R8)
        a.op(0x28, 4, 1)                                  # s — в xmm4
        a.op(0x57, 5, 5)                                  # накопитель c
        for blk in range(d // 4):                         # проход А: c = Σ x̂·(g·dy)
            a.ldps(0, R8, 16 * blk)
            a.op(0x59, 0, 4)
            a.ldps(1, R9, 16 * blk)
            a.ldps(2, R10, 16 * blk)
            a.op(0x59, 1, 2)                              # u = g·dy
            a.op(0x59, 0, 1)                              # x̂·u
            a.op(0x58, 5, 0)
        _hsum(a, 5, 0)
        a.opmem(0x59, 5, "inv_d")                         # k = c/d
        for blk in range(d // 4):                         # проход Б: dx и dg
            a.ldps(0, R8, 16 * blk)
            a.op(0x59, 0, 4)                              # x̂
            a.ldps(1, R9, 16 * blk)
            a.ldps(2, R10, 16 * blk)
            a.op(0x59, 1, 2)                              # u
            a.op(0x59, 0, 5)                              # x̂·k
            a.op(0x5C, 1, 0)                              # u − x̂·k
            a.op(0x59, 1, 4)                              # ·s
            a.stps(1, RCX, 16 * blk)                      # dx
            a.ldps(0, R8, 16 * blk)
            a.op(0x59, 0, 4)                              # x̂
            a.op(0x59, 0, 2)                              # ·dy
            a.ldps(3, RDX, 16 * blk)
            a.op(0x58, 3, 0)
            a.stps(3, RDX, 16 * blk)                      # dg +=
        a.add64(R8, 4 * xs)
        a.add64(RCX, 4 * xs)
        a.add64(R10, 4 * ys)
        _jnz(a, top)
        a.const4("inv_d", 1.0 / d)
        a.const4("one", 1.0)
        return self.m.load(a)


# ---- эталон на Python (он же — запасной путь без машинного кода) ----

def rms_of(x: array, off: int, d: int, eps: float) -> float:
    """s = 1/sqrt(mean(x²) + eps) строки x[off:off+d]."""
    return 1.0 / math.sqrt(sum(v * v for v in x[off:off + d]) / d + eps)


def r_rmsnorm(x: array, y: array, g: array, t: int, eps: float, d: int, xs: int, ys: int) -> None:
    for r in range(t):
        xo, yo = r * xs, r * ys
        s = rms_of(x, xo, d, eps)
        for i in range(d):
            y[yo + i] = x[xo + i] * s * g[i]


def r_rmsnorm_bwd(x: array, g: array, dy: array, dx: array, dg: array, t: int, eps: float,
                  d: int, xs: int, ys: int) -> None:
    for r in range(t):
        xo, yo = r * xs, r * ys
        s = rms_of(x, xo, d, eps)
        c = sum(x[xo + i] * s * g[i] * dy[yo + i] for i in range(d))
        for i in range(d):
            xh, u = x[xo + i] * s, g[i] * dy[yo + i]
            dx[xo + i] = s * (u - xh * c / d)
            dg[i] += dy[yo + i] * xh


class RefNorm:
    """Норма на чистом Python: те же методы, что у NormKernels (ширина и шаги — при сборке)."""

    def rmsnorm(self, d: int, xs: int, ys: int):
        return lambda x, y, g, t, eps: r_rmsnorm(x, y, g, t, eps, d, xs, ys)

    def rmsnorm_bwd(self, d: int, xs: int, ys: int):
        return lambda x, g, dy, dx, dg, t, eps: r_rmsnorm_bwd(x, g, dy, dx, dg, t, eps, d, xs, ys)


def norm_selftest(k, tol: float = 2e-4) -> list[str]:
    """Сверить машинные ядра нормы с эталоном Python на случайных числах. Возврат — список ошибок."""
    random.seed(498)
    bad: list[str] = []

    def close(a: array, b: array) -> float:
        return max((abs(x - y) / (1.0 + abs(y)) for x, y in zip(a, b)), default=0.0)

    for d, xs, ys, t in ((8, 8, 12, 5), (12, 12, 12, 3)):
        rnd = lambda n: array("f", [random.uniform(-2.0, 2.0) for _ in range(n)])  # noqa: E731
        x, g, dy = rnd(t * xs), rnd(d), rnd(t * ys)
        y1, y2 = array("f", bytes(4 * t * ys)), array("f", bytes(4 * t * ys))
        k.rmsnorm(d, xs, ys)(x, y1, g, t, 1e-5)
        r_rmsnorm(x, y2, g, t, 1e-5, d, xs, ys)
        if close(y1, y2) > tol:
            bad.append(f"rmsnorm d{d}: погрешность {close(y1, y2):.2e}")
        dx1, dx2 = array("f", bytes(4 * t * xs)), array("f", bytes(4 * t * xs))
        dg1, dg2 = rnd(d), array("f", rnd(d))
        dg2 = array("f", dg1)
        k.rmsnorm_bwd(d, xs, ys)(x, g, dy, dx1, dg1, t, 1e-5)
        r_rmsnorm_bwd(x, g, dy, dx2, dg2, t, 1e-5, d, xs, ys)
        if close(dx1, dx2) > tol:
            bad.append(f"rmsnorm_bwd dx d{d}: погрешность {close(dx1, dx2):.2e}")
        if close(dg1, dg2) > tol:
            bad.append(f"rmsnorm_bwd dg d{d}: погрешность {close(dg1, dg2):.2e}")
    return bad
