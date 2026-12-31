# -*- coding: utf-8 -*-
"""Проверки этапа 496 — БЫСТРОЕ ВНИМАНИЕ: слитые ядра окна и AVX2+FMA (сессия 286).

Что проверяется (быстро — секунды):
1. Самопроверка слитых ядер (attnk.selftest): машинный код против эталона Python на двух
   размерах окна и всех вариантах пустой набивки — ошибок нет.
2. Конец-в-конец: шаг обучения Внимания на машинных ядрах и на эталоне Python (та же
   математика) дают одну потерю и одни веса.
3. Накладные расходы: на шаг обучения — не больше 30 вызовов ядер (прежде — сотни).
4. AVX2: определение процессора отвечает «да/нет»; при «да» блочные ядра AVX2 сошлись с
   эталоном; при «нет» ядра остаются SSE2 (программа работает прежним путём).
5. Шов: строка состояния называет внимание и его ядра; запись и чтение не тронуты.
"""
from __future__ import annotations

import math
import os
import random
import sys
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.stream.motor import attnk, attnref, avx, ref  # noqa: E402
from agi.stream.motor.attn import Attn, AttnConfig  # noqa: E402
from agi.stream.motor.ref import zeros  # noqa: E402

RESULTS: list = []


def expect(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append(ok)
    print("[ {} ] {} — {}".format("OK" if ok else "FAIL", name, detail))


def check_selftest() -> None:
    k, errs = ref.build()
    expect("базовые ядра Мотора доступны", not errs, str(errs))
    verdict = attnk.verdict()
    expect("слитые ядра окна сошлись с эталоном", not verdict, str(verdict)[:200])


def _model() -> Attn:
    random.seed(496)
    cfg = AttnConfig(d=16, ctx=16, h=16, heads=2, negs=0, table=1 << 10, lr=0.004)   # negs=0: точный softmax — шаг не зависит от случайных соперников
    rows = 40
    m = Attn(rows, cfg, [-math.log(rows)] * rows)
    m.set_counts([1] * rows)
    return m


def check_end_to_end() -> None:
    """Один и тот же шаг (без обновления весов, lr = 0) на машинных ядрах и на эталоне Python:
    потеря и все буферы градиентов совпадают. (Сравнивать ВЕСА после шага Адама нельзя:
    его первый шаг равен ±α независимо от величины градиента — знак почти нулевого
    градиента переворачивается от округления float32.)"""
    machine, python = _model(), _model()
    for m in (machine, python):
        m.cfg = m.cfg._replace(lr=0.0)
    python._w = attnref.python(python._w.d, python._w.heads, python._w.ctx, python.scale, python._slopes,
                             4 * python.rows * python.cfg.d, 8 * python.rows * python.cfg.d)
    seq = [random.randrange(36) for _ in range(16 + 1)]
    losses = [m.step(array("q", seq[:16]), seq[16]) for m in (machine, python)]
    expect("потеря шага: машинный код = эталон Python", abs(losses[0] - losses[1]) < 1e-4 * (1 + abs(losses[1])),
           "%.6f / %.6f" % tuple(losses))
    for name in ("gWkv", "gWq", "gw", "gE", "gq", "dKV", "KV", "P"):
        a, b = getattr(machine, name), getattr(python, name)
        scale = max(max(abs(v) for v in b), 1e-6)
        err = max(abs(x - y) for x, y in zip(a, b)) / scale
        expect("градиент/буфер %s: машинный код = эталон" % name, err < 1e-4, "%.1e" % err)


def check_calls() -> None:
    """Число вызовов ядер на шаг обучения — мера накладных расходов (прежде сотни)."""
    m = _model()
    calls = [0]
    for name in list(vars(m)):
        fn = getattr(m, name)
        if type(fn).__name__ == "Kernel":
            def counted(*a, _f=fn):
                calls[0] += 1
                return _f(*a)
            setattr(m, name, counted)
    m._w = attnref.Window(m._w.d, m._w.heads, m._w.ctx, *[lambda *a, _f=f: (calls.__setitem__(0, calls[0] + 1), _f(*a))[1]
                                                         for f in (m._w.triples, m._w.fwd, m._w.bwd, m._w.scatter, m._w.adam_rows)])
    ctx = array("q", [random.randrange(36) for _ in range(16)])
    calls[0] = 0
    m.step(ctx, 5)
    expect("вызовов ядер на шаг ≤ 30 (быстро: циклы окна — внутри машинного кода)", calls[0] <= 30, str(calls[0]))


def check_avx() -> None:
    has, fma = avx.detect(ref._MACHINE) if ref._MACHINE else (False, False)
    expect("определение процессора отвечает да/нет", isinstance(has, bool) and isinstance(fma, bool),
           "AVX2=%s FMA=%s" % (has, fma))
    if not (has and fma):
        expect("без AVX2+FMA блочные ядра остаются SSE2", bool(avx._VERDICT), str(avx._VERDICT))
        return
    expect("блочные ядра AVX2+FMA сошлись с эталоном", not avx.selftest(ref._MACHINE))
    k, _ = ref.build()
    cols = 64
    expect("живые ядра взяли AVX2-версию блочного умножения", not avx._VERDICT and type(k.block_matvec(cols)).__name__ == "Kernel")


def check_seam() -> None:
    """Шов Внимания в Потоке: слово о себе называет ядра окна; запись-чтение целы."""
    from agi.stream.motor import attnstore
    m = _model()
    state = m.state()
    expect("слово о себе называет ядра окна", "окно-ядра" in state and ("слитые" in state["окно-ядра"] or "Python" in state["окно-ядра"]), str(state))
    m.step(array("q", [1] * 16), 3)
    again = attnstore.loads(attnstore.dumps(m))
    expect("запись и чтение Внимания целы", again.t == m.t and list(again.E[:64]) == list(m.E[:64]))


def run_all() -> None:
    check_selftest()
    check_end_to_end()
    check_calls()
    check_avx()
    check_seam()
    failed = RESULTS.count(False)
    print("stage496_check: " + ("все проверки пройдены" if not failed else "FAIL %d из %d" % (failed, len(RESULTS))))
    return 1 if failed else 0   # код выхода отдаёт __main__ (stagerun/CI звали run_all и видели «упал: SystemExit»)


if __name__ == "__main__":
    sys.exit(run_all())
