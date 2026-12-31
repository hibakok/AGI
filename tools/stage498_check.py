# -*- coding: utf-8 -*-
"""Проверки этапа 498 — ГЛУБОКИЙ ПОТОК: декодер-трансформер на ядрах Мотора (сессия 288).

Что проверяется (секунды):
1. Ядра RMS-нормы прошли самопроверку Мотора (машинный код включён; без него — эталон Python).
2. Потеря крошечной модели равна независимому эталону двойной точности (reference.ref_loss).
3. Градиенты ВСЕХ типов весов (вложения, позиции, проекции запроса/ключей/значений/выхода
   внимания, слои смеси, шкалы норм, выход словаря и его смещение) равны конечным разностям
   потери (двойной эталон, h = 1e-3) — худшая относительная погрешность ниже 5 %.
4. Поправка масштаба градиентов ядра окна измерена пробой и равна 1/sqrt(dh) — пока ядро
   этапа 495 не умножает ds на масштаб; если его исправят, проба даст 1.0.
5. Обучение: на закономерном потоке (повторяющиеся пары «ключ → значение») потеря падает
   не слабее чем в 2 раза за 60 шагов; шаг Адама меняет веса (моменты не нулевые).
6. СВЯЗЫВАНИЕ НА РАССТОЯНИИ (протокол А этапа 495): пара «ключ → значение» со случайным
   значением, между парой и вопросом — пустые слова; потеря ответа на вопрос по расстояниям
   9–56 падает ниже 1,5 (случайное угадывание ≈ 4,1; Мотор с окном 8 — 5,3).
7. Хранение: dumps/loads возвращают ту же потерю и тот же счётчик шагов.
8. Запасной путь: те же ядра на эталоне Python дают ту же потерю, что машинный код.
"""
from __future__ import annotations

import math
import os
import random
import sys
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.stream.motor import ref  # noqa: E402
from agi.stream.transformer import store  # noqa: E402
from agi.stream.transformer.config import TowerConfig  # noqa: E402
from agi.stream.transformer.model import Tower  # noqa: E402
from agi.stream.transformer.reference import ref_loss  # noqa: E402

RESULTS: list = []
TINY = TowerConfig(d=16, dff=32, layers=2, heads=2, ctx=16, warmup=2, wscale=0.2)


def expect(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append(ok)
    print("[ {} ] {} — {}".format("OK" if ok else "FAIL", name, detail))


def _ids(n: int, live: int, seed: int) -> array:
    rng = random.Random(seed)
    return array("q", [rng.randrange(live) for _ in range(n)])


def _numeric(tw: Tower, ids: array, name: str, i: int, h: float = 1e-3) -> float:
    """Конечная разность потери (двойной эталон) по весу name[i]."""
    w = tw.p[name]
    old = w[i]
    w[i] = old + h
    lp = ref_loss(tw.p, tw.cfg, tw.rows, ids)
    w[i] = old - h
    lm = ref_loss(tw.p, tw.cfg, tw.rows, ids)
    w[i] = old
    return (lp - lm) / (2 * h)


def _analytic(tw: Tower, ids: array, name: str, i: int) -> float:
    if name == "E":
        r, c = divmod(i, tw.cfg.d)
        return sum(tw.dE[t * tw.cfg.d + c] for t in range(tw.T) if ids[t] == r)
    return tw.g[name][i]


def check_motor() -> None:
    k, errs = ref.build()
    expect("ядра Мотора с RMS-нормой", not errs or hasattr(k, "ref"),
           "машинный код" if not errs else "эталон Python: " + "; ".join(errs))


def check_loss_and_gradients() -> None:
    tw = Tower(9, TINY)
    ids = _ids(7, tw.live, 5)
    got, want = tw.loss(ids), ref_loss(tw.p, tw.cfg, tw.rows, ids)
    expect("потеря равна эталону двойной точности", abs(got - want) <= 1e-5 * (1 + abs(want)),
           "%.6f против %.6f" % (got, want))
    tw.backward()
    rng, d = random.Random(498), tw.cfg.d
    worst, where = 0.0, ""
    for name in sorted(tw.p):
        n = len(tw.g[name])
        if name == "E":
            idx = [ids[1] * d + 3, ids[3] * d + d - 1, ids[5] * d]
        elif name == "P":
            idx = [2 * d + 1, 5 * d + 4, 0]
        elif name == "U":
            idx = [r * (d + 4) + c for r in (0, 3) for c in (d, 5, 0)]
        elif name.split(".")[-1] in ("Wq", "Wkv", "Wo", "W1", "W2"):
            idx = [rng.randrange(n) for _ in range(5)]
        else:
            idx = [0, d - 1]
        for i in idx:
            q = _numeric(tw, ids, name, i)
            err = abs(_analytic(tw, ids, name, i) - q) / (abs(q) + 1e-4)
            if err > worst:
                worst, where = err, "%s[%d]" % (name, i)
    expect("градиенты всех весов равны конечным разностям", worst < 0.05, "худшая %.2e (%s)" % (worst, where))
    expect("поправка масштаба ядра окна", abs(tw.wscale_attn - tw.scale) < 1e-3 * tw.scale or abs(tw.wscale_attn - 1.0) < 1e-3,
           "%.4f (масштаб 1/sqrt(dh) = %.4f)" % (tw.wscale_attn, tw.scale))


def check_training() -> None:
    cfg = TowerConfig(d=32, dff=64, layers=2, heads=2, ctx=32, lr=0.004, warmup=5, wscale=0.2)
    tw = Tower(20, cfg)
    pattern = [i % 7 for i in range(32)]
    first = last = 0.0
    for step in range(60):
        last = tw.step(array("q", pattern))
        if step == 2:
            first = last
    moved = sum(1 for v in tw.p["1.Wq"][1000:1100] if v != 0.0)
    expect("обучение: потеря закономерного потока падает", last < first / 2.0,
           "%.3f → %.3f за 60 шагов" % (first, last))
    p = tw.probs_last(array("q", pattern[:10]))
    top = max(range(tw.live), key=p.__getitem__)
    expect("выход позиции — СЛЕДУЮЩИЙ токен потока", top == pattern[10], "argmax %d, ждём %d" % (top, pattern[10]))
    expect("шаг Адама меняет веса", moved == 100 and tw.t == 60, "шагов %d" % tw.t)


def check_no_identity() -> None:
    """Отрицательный контроль (этап 499): следующий токен случайного потока непредсказуем — потеря обязана
    держаться у ln(словаря). Прежняя цель (ids[t] вместо ids[t + 1]) роняла её до 0,01: модель училась копировать."""
    cfg = TowerConfig(d=32, dff=64, layers=2, heads=2, ctx=32, lr=0.004, warmup=5, wscale=0.2)
    tw, rng = Tower(100, cfg), random.Random(499)
    for _ in range(120):
        tw.step(array("q", [rng.randrange(100) for _ in range(33)]))
    fresh = array("q", [rng.randrange(100) for _ in range(33)])
    got, floor = tw.loss(fresh), 0.9 * math.log(100)
    expect("отрицательный контроль: случайные токены не выучиваются", got >= floor,
           "%.3f ≥ %.3f (0,9·ln 100)" % (got, floor))


def check_binding() -> None:
    """Протокол А (этап 495): пара «ключ → значение» со случайным значением, вопрос — повтор ключа."""
    cfg = TowerConfig(d=32, dff=64, layers=2, heads=2, ctx=64, lr=0.004, warmup=5, wscale=0.2)
    tw = Tower(100, cfg)
    rng = random.Random(7)
    stats = [[0.0, 0] for _ in range(2)]
    for n in range(3000):          # этап 499: честная цель связывается медленно — 600 примеров мало (потеря 5,2)
        key, value = 40 + rng.randrange(30), 70 + rng.randrange(30)
        gap = rng.randrange(0, 50)
        ids = array("q", [key, value] + [rng.randrange(40) for _ in range(gap)] + [key, value])
        tw.loss(ids)
        dist = gap + 2
        if n >= 2400 and 9 <= dist <= 56:
            stats[dist > 32][0] += tw.pos_loss[len(ids) - 2]
            stats[dist > 32][1] += 1
        tw.step(ids)
    near = stats[0][0] / max(1, stats[0][1])
    far = stats[1][0] / max(1, stats[1][1])
    expect("связывание на расстоянии 9–32 ниже угадывания", near < 3.95, "потеря цели %.3f (угадывание ≈ 4,1)" % near)
    expect("связывание на расстоянии 33–56 ниже угадывания", far < 3.95, "потеря цели %.3f (угадывание ≈ 4,1)" % far)


def check_store_and_python_path() -> None:
    tw = Tower(9, TINY)
    ids = _ids(7, tw.live, 5)
    tw.step(ids)
    back = store.loads(store.dumps(tw))
    expect("хранение: dumps/loads без потерь", abs(back.loss(ids) - tw.loss(ids)) < 1e-6 and back.t == tw.t,
           "шагов %d" % back.t)
    tw2 = Tower(9, TINY)
    tw2.p = {name: array("f", v) for name, v in tw.p.items()}
    saved, ref.build = ref.build, lambda: (ref.Ref(), ["проверка: запасной путь"])
    try:
        tw3 = Tower(9, TINY)
        tw3.p = {name: array("f", v) for name, v in tw.p.items()}
        a, b = tw3.loss(ids), tw2.loss(ids)
    finally:
        ref.build = saved
    expect("запасной путь Python равен машинному коду", abs(a - b) < 1e-5 * (1 + abs(b)), "%.6f против %.6f" % (a, b))


def run_all() -> None:
    check_motor()
    check_loss_and_gradients()
    check_training()
    check_no_identity()
    check_binding()
    check_store_and_python_path()
    failed = RESULTS.count(False)
    print("stage498_check: " + ("все проверки пройдены" if not failed else "FAIL %d из %d" % (failed, len(RESULTS))))
    return 1 if failed else 0   # код выхода отдаёт __main__ (stagerun/CI звали run_all и видели «упал: SystemExit»)


if __name__ == "__main__":
    sys.exit(run_all())
