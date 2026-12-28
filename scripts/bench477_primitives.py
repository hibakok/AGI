# -*- coding: utf-8 -*-
"""Замер примитивов чистого Python для двоичного трансформера (этап 477).

Отвечает на вопросы проектировщика числами, а не догадками:
что быстрее — вещественное произведение или XOR + подсчёт битов; как
растёт цена операции с шириной целого; как дешевле упаковать знаки в
целое; сколько стоит «большинство» кучи векторов сложением полей;
сколько стоит градиент матрицы партией и шаг оптимизатора.

Запуск: python3 scripts/bench477_primitives.py
"""
import os
import random
import time
from math import exp
from operator import mul

POP = int.bit_count if hasattr(int, "bit_count") else (lambda v: bin(v).count("1"))


def clock(fn, repeats=1):
    """Среднее время одного вызова в микросекундах."""
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - start)
    return best * 1e6


def pack_str(values):
    """Знаки -> целое через двоичную строку."""
    return int("".join("1" if v >= 0.0 else "0" for v in values), 2)


def pack_bytes(values):
    """Знаки -> целое: байт на бит (в 8 раз шире, но без строк)."""
    return int.from_bytes(bytes(1 if v >= 0.0 else 0 for v in values), "little")


def pack_loop(values):
    """Знаки -> целое: сдвиг и ИЛИ в цикле (как в binary.pack)."""
    bits = 0
    for index, value in enumerate(values):
        if value >= 0.0:
            bits |= 1 << index
    return bits


def main():
    print("python", os.sys.version.split()[0], "cpu", os.cpu_count())
    rng = random.Random(477)
    print("\n== скалярное произведение: вещественно против XOR+popcount (мкс) ==")
    for d in (32, 64, 128, 256, 512, 1024):
        a = [rng.uniform(-1, 1) for _ in range(d)]
        b = [rng.uniform(-1, 1) for _ in range(d)]
        fa = pack_str(a)
        fb = pack_str(b)
        reps = max(3, int(20000 / d))
        t_float = clock(lambda: sum(map(mul, a, b)), reps)
        t_bin = clock(lambda: d - 2 * POP(fa ^ fb), reps)
        print(f"d={d:5d}  float={t_float:8.2f}  binary={t_bin:6.3f}  x{t_float / t_bin:6.1f}")

    print("\n== цена операции XOR+popcount от ширины (нс) ==")
    for d in (32, 64, 128, 256, 512, 1024, 4096, 16384):
        fa = rng.getrandbits(d)
        fb = rng.getrandbits(d)
        mask = (1 << d) - 1
        reps = 20000
        t = clock(lambda: POP((fa ^ fb) & mask), reps)
        print(f"width={d:6d}  {t * 1000:7.1f} ns")

    print("\n== упаковка знаков d=256 (мкс) ==")
    x = [rng.uniform(-1, 1) for _ in range(256)]
    print("loop  ", round(clock(lambda: pack_loop(x), 50), 2))
    print("string", round(clock(lambda: pack_str(x), 50), 2))
    print("bytes ", round(clock(lambda: pack_bytes(x), 50), 2))

    print("\n== большинство k векторов из 256 бит сложением полей (мкс) ==")
    d = 256
    vecs = [rng.getrandbits(d) for _ in range(8)]
    spread = (1 << (2 * d)) - 1
    even = int("01" * d, 2)
    rep = 200

    def spread_one(v):
        return (v | (v << d)) & even

    spread_mask = even
    t_spread = clock(lambda: [spread_one(v) for v in vecs], rep)
    spread_vecs = [spread_one(v) for v in vecs]

    def majority():
        total = 0
        for v in spread_vecs:
            total += v
        # поле 2 бита: счёт 0..8 не влезает — нужен запас, поэтому здесь k=3.
        return total

    print("spread x8", round(t_spread, 2), " sum x8", round(clock(majority, rep), 2))

    print("\n== градиент матрицы партией: d_out x d_in popcount (мс) ==")
    for d in (64, 128, 256):
        rows = [rng.getrandbits(64) for _ in range(d)]
        cols = [rng.getrandbits(64) for _ in range(d)]

        def grad():
            out = []
            for r in rows:
                out.append([64 - 2 * POP(r ^ c) for c in cols])
            return out

        t = clock(grad, 2)
        print(f"d={d:4d}: {t / 1000:8.2f} мс на партию (T=64), {t / d:6.1f} нс/элемент")

    print("\n== шаг оптимизатора по 1 млн элементов (мс) ==")
    n = 1000000
    w = [rng.uniform(-1, 1) for _ in range(n)]
    g = [rng.uniform(-1, 1) for _ in range(n)]
    m = [0.0] * n
    v = [0.0] * n
    b1, b2, lr, eps = 0.9, 0.999, 1e-3, 1e-8

    def adam():
        for j in range(n):
            val = g[j]
            mm = b1 * m[j] + 0.1 * val
            vv = b2 * v[j] + 0.001 * val * val
            m[j] = mm
            v[j] = vv
            w[j] -= lr * mm / (vv ** 0.5 + eps)

    print("adam    ", round(clock(adam, 1) / 1000, 1))

    def sign_sgd():
        for j in range(n):
            m[j] = b1 * m[j] + 0.1 * g[j]
            w[j] -= lr if m[j] > 0 else -lr

    print("sign-mom", round(clock(sign_sgd, 1) / 1000, 1))

    print("\n== exp и мелкие вещественные операции (нс) ==")
    vals = [rng.uniform(-5, 5) for _ in range(256)]
    print("exp x256", round(clock(lambda: [exp(v) for v in vals], 500) * 1000 / 256, 1))
    print("mul x256", round(clock(lambda: [a * b for a, b in zip(vals, vals)], 500) * 1000 / 256, 1))


if __name__ == "__main__":
    main()
