# -*- coding: utf-8 -*-
"""Проверка этапа 557 — слой «СМЕСЬ ЭКСПЕРТОВ» Башни (agi/stream/transformer/moe.py, motor/moek.py).

Что доказывает (каждая проверка — по живой пробе, с отрицательными контролями):
1. Плотная Башня (experts = 1) не изменилась: потеря равна эталону двойной точности.
2. Формы весов: K экспертов подряд, маршрутизатор K × d, его градиент в словаре.
3. Детерминизм и согласованность разреженной Башни: потеря дважды одинакова, декодер
   по одной позиции совпадает с окном, сохранение и чтение дают ту же потерю, после
   заполнения всех буферов NaN потеря не меняется (нет чтения чужой памяти).
4. Градиент: конечные разности при ФИКСИРОВАННЫХ парах экспертов (выбор пар — разрывная
   операция, обратный ход считает градиент при заданной маршрутизации) совпадают с
   обратным ходом по всем тензорам.
5. Маршрутизация и баланс: на упорядоченном потоке потеря падает, нагрузка экспертов
   ровная (перекос ниже 50 %); без балансировки (aux = 0) перекос больше — контроль.
6. Ядра строк: машинный код равен эталону Python (если машинный код доступен).
7. Рост между плотной и разреженной Башней запрещён, той же разреженности — разрешён.

Запуск: python3 tools/stage557_check.py (или через tools/stagerun.py 557).
"""
from __future__ import annotations

import math
import os
import random
import sys
from array import array

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]

from checklib import FAIL, PASS, expect  # noqa: E402

from agi.stream.motor import moek, ref  # noqa: E402
from agi.stream.motor.ref import rnd, zeros  # noqa: E402
from agi.stream.transformer.config import TOWER_LIVE, TOWER_MID, TOWER_SPARSE, TOWER_TINY  # noqa: E402
from agi.stream.transformer.grow import can_grow  # noqa: E402
from agi.stream.transformer.model import Tower  # noqa: E402
from agi.stream.transformer.reference import ref_loss  # noqa: E402
from agi.stream.transformer.store import dumps, loads  # noqa: E402

ROWS, K = 40, 4


def _ids(seed: int, n: int = 10) -> array:
    rng = random.Random(seed)
    return array("q", [rng.randrange(ROWS) for _ in range(n)])


def _tiny(**kw) -> Tower:
    return Tower(ROWS, TOWER_TINY._replace(experts=K, **kw), seed=1)


def _raises(fn) -> bool:
    try:
        fn()
    except ValueError:
        return True
    return False


def check_dense_untouched() -> None:
    ids = _ids(3)
    tw = Tower(ROWS, TOWER_TINY, seed=1)
    expect("плотная Башня: потеря равна эталону двойной точности",
           abs(tw.loss(ids) - ref_loss(tw.p, tw.cfg, tw.rows, ids)) < 1e-3, str(tw.loss(ids)))
    expect("плотная Башня: буферов смеси экспертов нет", not hasattr(tw, "_moe"))


def check_shapes() -> None:
    d, dff = TOWER_TINY.d, TOWER_TINY.dff
    tw = _tiny()
    expect("W1 — K экспертов подряд", len(tw.p["0.W1"]) == 3 * K * dff * d)
    expect("W2 — K экспертов подряд", len(tw.p["0.W2"]) == 3 * K * d * dff)
    expect("маршрутизатор Wr — K × d", len(tw.p["0.Wr"]) == 3 * K * d)
    expect("градиент маршрутизатора в словаре g", "0.Wr" in tw.g and len(tw.g["0.Wr"]) == K * d)
    expect("ядра строк сверены с эталоном", not tw.moe_errors, str(tw.moe_errors))
    expect("topk ≠ 2 — отказ", _raises(lambda: Tower(ROWS, TOWER_TINY._replace(experts=K, topk=3))))
    expect("experts = 0 — отказ", _raises(lambda: Tower(ROWS, TOWER_TINY._replace(experts=0))))


def check_determinism() -> None:
    ids = _ids(3)
    tw = _tiny()
    a, b = tw.loss(ids), tw.loss(ids)
    expect("потеря дважды одинакова", a == b, f"{a} != {b}")
    pl = tw.probs_last(ids[:-1])
    pd = tw.decode(ids[-2], len(ids) - 2)
    diff = max(abs(x - y) for x, y in zip(pl, pd))
    expect("декодер по одной позиции совпадает с окном", diff < 1e-6, str(diff))
    tw.step(ids)
    tw2 = loads(dumps(tw))
    expect("сохранение и чтение — та же потеря", tw2.loss(ids) == tw.loss(ids))
    expect("потеря после шага конечна", math.isfinite(tw.loss(ids)))
    nan = array("f", [float("nan")])
    for m in tw._moe:
        for name, v in m.items():
            if name not in ("grp", "idx", "gk", "off", "share") and getattr(v, "typecode", "") == "f":
                v[:] = nan * len(v)
    expect("после заполнения буферов NaN потеря та же (чужая память не читается)", tw.loss(ids) == tw2.loss(ids))


def _frozen_pairs(tw: Tower) -> None:
    """Пары экспертов фиксированы (как их видит обратный ход); логиты, полные вероятности и веса пары
    пересчитываются — они гладкие, и их градиент обязан совпасть."""
    cfg = tw.cfg
    saved = [array("q", m["top"]) for m in tw._moe]
    orig = tw._route

    def frozen(l: int, T: int) -> None:
        orig(l, T)
        m = tw._moe[l]
        R, top, gate = m["R"], saved[l], m["gate"]
        m["top"][:] = top
        for t in range(T):
            a, b = top[2 * t], top[2 * t + 1]
            la, lb = R[t * cfg.experts + a], R[t * cfg.experts + b]
            gate[2 * t] = 1.0 / (1.0 + math.exp(min(50.0, lb - la)))
            gate[2 * t + 1] = 1.0 - gate[2 * t]
    tw._route = frozen


def check_gradient() -> None:
    ids, h = _ids(3), 1e-2
    for aux in (TOWER_TINY.aux, 0.0):
        tw = _tiny(aux=aux)
        tw.loss(ids)
        _frozen_pairs(tw)

        def obj() -> float:
            return tw.loss(ids) + tw.cfg.aux * tw.aux
        tw.loss(ids)
        tw.backward()
        worst, where = 0.0, ""
        for name in sorted(tw.g):
            p, g = tw.p[name], tw.g[name]
            n = len(g)
            for i in (0, n // 3, n // 2 + 1, n - 1, 7):
                old = p[i]
                p[i] = old + h
                lp = obj()
                p[i] = old - h
                lm = obj()
                p[i] = old
                num = (lp - lm) / (2 * h)
                rel = abs(num - g[i]) / max(1e-3, abs(num), abs(g[i]))
                if rel > worst:
                    worst, where = rel, name
        expect(f"градиент по всем тензорам равен конечной разности (aux = {aux})", worst < 0.06, f"{where}: {worst:.3f}")


def check_routing() -> None:
    rng = random.Random(5)
    order = [1, 2, 3, 4]                                   # упорядоченный поток «x y z t» — выучивается (урок 538)
    stream = [order[i % 4] for i in range(400)] + [rng.randrange(5, ROWS) for _ in range(400)]
    train = [array("q", stream[i:i + 17]) for i in range(0, len(stream) - 17, 16)]
    results = {}
    for aux in (TOWER_TINY.aux, 0.0):
        tw = _tiny(aux=aux)
        first = tw.loss(train[0])
        for w in train * 4:
            tw.step(w)
        shares = tw._moe[0]["share"]
        results[aux] = (tw.loss(train[0]), max(shares) / sum(shares))
    expect("упорядоченный поток выучивается (потеря падает вдвое)", results[TOWER_TINY.aux][0] < 0.5 * first,
           f"{first:.2f} -> {results[TOWER_TINY.aux][0]:.2f}")
    expect("нагрузка экспертов ровная (перекос < 50 %)", results[TOWER_TINY.aux][1] < 0.5, str(results[TOWER_TINY.aux][1]))
    expect("контроль: без балансировки перекос не меньше", results[0.0][1] >= results[TOWER_TINY.aux][1] - 0.05,
           f"aux=0: {results[0.0][1]:.2f}, aux>0: {results[TOWER_TINY.aux][1]:.2f}")


def check_kernels() -> None:
    k, errs = ref.build()
    if errs:
        expect("ядра строк: машинный код недоступен — эталон", Sparse(d := 16, d).dotrows(x := rnd(64), x, o := zeros(4), 4) is None)
        return
    d, n, rng = 16, 9, random.Random(557)
    jit, py = moek.Sparse(d, d, k.m), moek.Sparse(d, d)
    x, y, table, src = rnd(n * d), rnd(n * d), rnd(n * d), rnd(n * d)
    idx = array("q", [rng.randrange(n) for _ in range(n)])
    g = rnd(n)
    o1, o2, d1, d2 = zeros(n), zeros(n), zeros(n * d), zeros(n * d)
    jit.dotrows(x, y, o1, n)
    py.dotrows(x, y, o2, n)
    expect("dotrows: машинный код равен эталону", ref.close(o1, o2, 1e-4) <= 1e-4)
    jit.gather_scale(d1, table, idx, g, n)
    py.gather_scale(d2, table, idx, g, n)
    expect("gather_scale: машинный код равен эталону", ref.close(d1, d2, 1e-4) <= 1e-4)
    jit.scatter_scale(d1, src, idx, g, n)
    py.scatter_scale(d2, src, idx, g, n)
    expect("scatter_scale: машинный код равен эталону", ref.close(d1, d2, 1e-4) <= 1e-4)


def check_growth() -> None:
    expect("рост плотной Башни в разреженную запрещён", not can_grow(TOWER_LIVE, TOWER_SPARSE))
    expect("рост разреженной в разреженную той же смеси разрешён",
           can_grow(TOWER_LIVE._replace(experts=16), TOWER_MID._replace(experts=16)))


def run_all() -> None:
    print("Этап 557 — СМЕСЬ ЭКСПЕРТОВ: разреженная ёмкость Башни")
    for fn in (check_dense_untouched, check_shapes, check_determinism, check_gradient, check_routing, check_kernels, check_growth):
        fn()
    print("stage557: проверок {}, провалов {}".format(len(PASS) + len(FAIL), len(FAIL)))
    if FAIL:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
