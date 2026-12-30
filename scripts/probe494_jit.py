# -*- coding: utf-8 -*-
"""Замер Мотора (этап 494): самопроверка ядер и скорость против Python-цикла.

Запуск: python3 scripts/probe494_jit.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.stream.motor import ref
from agi.stream.motor.ref import rnd, zeros


def bench(name, fn, reps):
    t = time.perf_counter()
    fn()
    dt = (time.perf_counter() - t) / reps
    print(f"  {name}: {dt * 1e6:8.1f} мкс на вызов")
    return dt


def main():
    k, errors = ref.build()
    print("ошибки самопроверки:", errors or "нет")
    if errors:
        return
    d, V, rows = 256, 8000, 257
    h = rnd(d + 1)
    u = rnd(V * rows, -0.05, 0.05)
    out = zeros(V)
    ident = __import__("array").array("q", range(V))
    mv = k.gather_matvec(rows)
    bench("весь словарь 8000 × 257 вперёд", lambda: [mv(u, ident, h, out, V) for _ in range(20)], 20)
    gm = k.matvec(rows)
    W1 = rnd(rows * d, -0.06, 0.06)
    x = rnd(d)
    y = zeros(rows)
    bench("плотный слой 257 × 256", lambda: [gm(W1, x, y, rows) for _ in range(200)], 200)
    idx = __import__("array").array("q", [i * 7 % V for i in range(129)])
    bench("128 соперников вперёд", lambda: [mv(u, idx, h, out, 129) for _ in range(200)], 200)
    u3 = rnd(3 * V * rows, -0.05, 0.05)
    ar = k.adam_rank1(rows, 4 * V * rows, 8 * V * rows)
    g = rnd(129)
    bench("Адам 128 строк × 257", lambda: [ar(u3, idx, g, h, 129, 0.001, 1e-8) for _ in range(100)], 100)
    src = rnd(V, -10, 0)
    dst = zeros(V)
    ex = k.expsum()
    bench("exp всего словаря", lambda: [ex(src, dst, V, 0.0) for _ in range(50)], 50)
    print("  сумма exp:", ex(src, dst, V, 0.0))
    t = time.perf_counter()
    s = 0.0
    for i in range(V):
        s += u[i * rows] * h[0]
    print(f"  Python-цикл 8000 умножений: {(time.perf_counter() - t) * 1e6:.0f} мкс")


if __name__ == "__main__":
    main()
