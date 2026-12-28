#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Замер: двоичное умножение матрицы на вектор (XOR + подсчёт битов).

Вход — размеры d; выход — секунды на умножение d×d против наивного.
Функция — проверить гипотезу: веса и входы ±1 упаковываются в одно целое
(строка = d битов), скалярное произведение = d - 2·popcount(w ^ x) —
две операции C вместо d умножений Python.
"""
import time
from operator import mul
from random import Random

rng = Random(1)


def make(d):
    rows = [[rng.uniform(-1, 1) for _ in range(d)] for _ in range(d)]
    x = [rng.uniform(-1, 1) for _ in range(d)]
    return rows, x


def bin_setup(rows):
    d = len(rows)
    packed = []
    for row in rows:
        bits = 0
        for i, v in enumerate(row):
            if v >= 0:
                bits |= 1 << i
        packed.append(bits)
    return packed


def bin_matvec(x, packed, d):
    xb = 0
    for i, v in enumerate(x):
        if v >= 0:
            xb |= 1 << i
    return [d - 2 * bin(p ^ xb).count("1") for p in packed]


def popc_matvec(x, packed, d):
    xb = 0
    for i, v in enumerate(x):
        if v >= 0:
            xb |= 1 << i
    return [d - 2 * (p ^ xb).bit_count() for p in packed]


def bench(fn, *args, reps=300):
    best = 1e9
    for _ in range(3):
        t = time.perf_counter()
        for _ in range(reps):
            fn(*args)
        best = min(best, (time.perf_counter() - t) / reps)
    return best


def main():
    print("d    наивно(float)  двоичное bin  двоичное bit_count  ускорение")
    for d in (32, 64, 128, 256, 512, 1024):
        rows, x = make(d)
        base = bench(lambda r=rows, xx=x: [sum(map(mul, row, xx)) for row in r],
                     reps=100 if d < 512 else 20)
        packed = bin_setup(rows)
        t1 = bench(bin_matvec, x, packed, d, reps=300)
        t2 = bench(popc_matvec, x, packed, d, reps=300)
        print("{:<4} {:>10.0f}µs {:>12.1f}µs {:>17.1f}µs   {:>5.0f}x".format(
            d, base * 1e6, t1 * 1e6, t2 * 1e6, base / t2))


if __name__ == "__main__":
    main()
