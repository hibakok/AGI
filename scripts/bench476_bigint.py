#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Замер: умножение матрицы на вектор большими целыми против наивного.

Вход — размеры d; выход — таблица секунд на одно умножение d×d.
Функция — дать числа для решения: пакетная арифметика (int как SIMD)
против сумм произведений (текущий linalg Потока).

Идея: вектор и строка пакуются в одно целое (поле W бит на элемент),
умножение целых даёт сумму произведений в центральном поле — одна
операция C вместо d умножений Python. Вся матрица пакуется в одно целое
с шагом между строками — одно умножение на всю матрицу.
"""
import time
from math import log2
from operator import mul
from random import Random

rng = Random(1)


def naive(rows, x):
    return [sum(map(mul, row, x)) for row in rows]


def make(d):
    rows = [[rng.uniform(-1, 1) for _ in range(d)] for _ in range(d)]
    x = [rng.uniform(-1, 1) for _ in range(d)]
    return rows, x


def pack_setup(rows, scale_bits, block):
    """Пакет: целые строки (знаковые), шаг, зерно."""
    d = len(rows)
    q = 1 << scale_bits
    ints = [[int(round(v * q)) for v in row] for row in rows]
    xmax = max(max(abs(v) for v in row) for row in ints)
    width = int(2 * log2(max(2, xmax)) + log2(d) + 2)
    mask = (1 << width) - 1
    stride = 2 * d
    blocks = []
    for start in range(0, d, block):
        chunk = ints[start:start + block]
        big = 0
        for j, row in enumerate(chunk):
            rev = 0
            for i in range(d):
                rev |= (row[d - 1 - i] & mask) << (width * i)
            big |= rev << (width * stride * j)
        blocks.append(big)
    return width, mask, stride, blocks, q


def pack_matvec(x, setup):
    width, mask, stride, blocks, q = setup
    d = len(x)
    half = 1 << (width - 1)
    ax = 0
    for i, v in enumerate(x):
        ax |= (int(round(v * q)) & mask) << (width * i)
    out = []
    shift = width * (d - 1)
    step = width * stride
    for big in blocks:
        prod = ax * big
        j = 0
        while True:
            field = (prod >> (shift + step * j)) & mask
            if field >= half:
                field -= 1 << width
            out.append(field)
            j += 1
            if shift + step * j > prod.bit_length():
                break
    return [v / (q * q) for v in out[:d]]


def bench(fn, *args, reps=200):
    best = 1e9
    for _ in range(3):
        t = time.perf_counter()
        for _ in range(reps):
            fn(*args)
        best = min(best, (time.perf_counter() - t) / reps)
    return best


def main():
    print("d    наивно   пакет(b=16)  пакет(b=32)  пакет(b=64)  пакет(b=d)   x")
    for d in (32, 64, 128, 256):
        rows, x = make(d)
        base = bench(naive, rows, x, reps=100 if d < 256 else 20)
        ref = naive(rows, x)
        cells = []
        for block in (16, 32, 64, d):
            if block > d:
                cells.append("     —     ")
                continue
            setup = pack_setup(rows, 7, block)
            got = pack_matvec(x, setup)
            err = max(abs(a - b) for a, b in zip(ref, got))
            t = bench(pack_matvec, x, setup, reps=100 if d < 256 else 20)
            cells.append("{:.1f}x/{:.0f}µs".format(base / t, t * 1e6))
            if err > 0.05 * max(1.0, max(abs(v) for v in ref)):
                cells[-1] += "!"
        print("{:<4} {:>6.0f}µs  {}".format(d, base * 1e6, "  ".join(cells)))


if __name__ == "__main__":
    main()
