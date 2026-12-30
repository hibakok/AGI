# -*- coding: utf-8 -*-
"""Проверка этапа 500 — ядра «записанными блоками» (agi/stream/motor/gemm.py).

Быстрая (около секунды). Что доказывает:
1. Три ядра равны эталону Python: панели по 1 строке и по много строк, ширины
   с хвостом в 4 числа, нечётные высоты и позиции (gemm.selftest).
2. Отрицательный контроль САМОЙ ПРОВЕРКИ: сдвинутый эталон даёт ошибку —
   проверка умеет видеть неверное ядро.
3. Ядра подключены: после ref.build() в Моторе стоят ядра gemm (не SSE2/avx).
4. Полный размер: словарь 300 × 132 на 8 позиций — все три ядра против эталона.
5. Урок «хвост обнуляет накопитель»: в сумму входят ВСЕ позиции строки (12 и 132).
6. Урок «адрес позиции»: каждая позиция окна получает свой результат (позиции 1–3
   записывались не туда).
Запуск: python3 tools/stage500_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from array import array  # noqa: E402

from agi.stream.motor import gemm, ref  # noqa: E402
from agi.stream.motor.jit import Machine  # noqa: E402

FAILED = []


def ok(name: str, cond: bool, detail: str = "") -> None:
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


def main() -> int:
    m = Machine(1 << 20)
    t0 = time.time()
    bad = gemm.selftest(m)
    ok("самопроверка gemm (эталон Python, две панели, хвосты)", not bad, "; ".join(bad) or "%.2f с" % (time.time() - t0))

    cols, rows, blocks = 132, 300, 8
    w, xb, ab = ref.rnd(rows * cols), ref.rnd(blocks * cols), ref.rnd(blocks * rows)
    y1, y2 = ref.zeros(blocks * rows), ref.zeros(blocks * rows)
    gemm.block_matvec(m, cols)(w, xb, y1, rows, blocks)
    ref.r_block_matvec(w, xb, y2, rows, cols, blocks)
    ok("полный размер: Y = W·X по словарю 300 × 132", ref.close(y1, y2) <= 2e-4, "погрешность %.1e" % ref.close(y1, y2))
    g1, g2 = ref.zeros(blocks * cols), ref.zeros(blocks * cols)
    gemm.block_rmatvec(m, cols)(w, ab, g1, rows, blocks)
    ref.r_block_rmatvec(w, ab, g2, rows, cols, blocks)
    ok("полный размер: dX = A·W", ref.close(g1, g2) <= 2e-4, "погрешность %.1e" % ref.close(g1, g2))
    w1, w2 = array("f", w), array("f", w)
    gemm.block_rank1(m, cols)(w1, ab, xb, rows, blocks)
    ref.r_block_rank1(w2, ab, xb, rows, cols, blocks)
    ok("полный размер: dW += Aᵀ·X", ref.close(w1, w2) <= 2e-4, "погрешность %.1e" % ref.close(w1, w2))

    y3 = array("f", y2)
    y3[7] += 1e-3 * (1.0 + abs(y3[7]))
    ok("отрицательный контроль: сдвинутый эталон замечен", ref.close(y1, y3) > 2e-4)

    for cols in (12, 132):
        k = gemm.gemm_nt(m, cols)
        ones = array("f", [1.0] * cols)
        got = array("f", [0.0])
        k(ones, ones, got, 1, 1, 1)
        ok("все позиции входят в сумму (ширина %d)" % cols, int(got[0]) == cols, "%d против %d" % (got[0], cols))

    cols, rows, blocks = 8, 3, 5
    k = gemm.gemm_nt(m, cols)
    y = array("f", [0.0] * (blocks * rows))
    x = array("f", [float(j + 1) for j in range(blocks) for _ in range(cols)])      # позиция j: все числа равны j + 1
    k(array("f", [1.0] * (rows * cols)), x, y, rows, blocks, rows)
    want = [8.0 * (j + 1) for j in range(blocks) for _ in range(rows)]
    ok("каждая позиция окна — свой результат (адреса позиций 1–3)", all(abs(a - b) < 1e-5 for a, b in zip(y, want)),
       "%s" % [int(v) for v in y[:8]])

    kern, errors = ref.build()
    ok("Мотор собран", not errors, "; ".join(errors) or "машинный код")
    ok("в Моторе стоят ядра gemm", gemm._VERDICT == [] and not getattr(kern, "ref", False),
       "самопроверка gemm: %s" % (gemm._VERDICT or "чисто"))
    y1, y2 = ref.zeros(2 * 4), ref.zeros(2 * 4)
    kern.block_matvec(132)(w, xb, y1, 4, 2)
    ref.r_block_matvec(w, xb, y2, 4, 132, 2)
    ok("собранный Мотор: выходной слой ширины 132 верен", ref.close(y1, y2) <= 2e-4)

    t0 = time.time()
    k = kern.block_matvec(128)
    W, X = ref.rnd(128 * 128), ref.rnd(128 * 128)
    Y = ref.zeros(128 * 128)
    for _ in range(200):
        k(W, X, Y, 128, 128)
    gf = 2 * 128 ** 3 * 200 / (time.time() - t0) / 1e9
    print("       скорость block_matvec 128×128 на 128 позиций: %.0f GFLOPS (справочно; до этапа 500 — около 38; при занятом втором ядре число ниже)" % gf)
    print("stage500_check: %s" % ("все проверки пройдены" if not FAILED else "провалено: " + ", ".join(FAILED)))
    return 1 if FAILED else 0


run_all = main   # машина ярусов (tools/stages.py) зовёт run_all — этап 501: прежде проверки этапа не доходили до CI


if __name__ == "__main__":
    sys.exit(main())
