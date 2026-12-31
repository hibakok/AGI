# -*- coding: utf-8 -*-
"""Проверка этапа 508 — ПРАВИЛО ОБУЧЕНИЯ НА МАСШТАБЕ (agi/stream/transformer/config.py, backward.py, store.py;
agi/stream/towermix.py): пожизненный спад шага, распад только матрицам, смена правила не роняет опыт.

Быстрая (секунды). Что доказывает:
0. Пожизненный спад: после anneal шагов множитель шага √(anneal/t), убывает монотонно, без рестартов
   (отрицательный контроль: круги с тёплым рестартом поднимают шаг обратно к максимуму); anneal = 0 —
   расписание прежнее.
1. Распад только матрицам блоков и вложениям слов: при нулевом градиенте Wq и E уменьшаются, а гейты норм,
   вложения позиций и выход со смещениями-частотами — нет (отрицательный контроль: прежний распад стирал и их).
2. Спад учит: урок «7 → 42» выучен; случайный поток не выучивается (отрицательный контроль).
3. Опыт переживает смену правила: файл прежней версии (поля anneal ещё не было) читается; та же сеть —
   веса, моменты и счётчик шагов прежние, правило — действующее; другая сеть не переносится (контроль).
Дополнительно (та же болезнь — шаг обучения): 8. ВЛОЖЕНИЯ: каждая строка окна идёт своим градиентом и равна
эталону r_adam — ядро adam_rows (agi/stream/motor/kernels.py, ref.py) против ямы adam_rank1 (все строки —
градиентом первой позиции, этап 498–507); 9. НАКОПЛЕНИЕ ГРАДИЕНТА step_many: момент Адама равен среднему
градиентов окон.
Запуск: python3 tools/stage508_check.py (из корня репозитория).
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import tempfile
import time
from array import array

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.stream.motor.ref import zeros  # noqa: E402
from agi.stream.transformer import Tower  # noqa: E402
from agi.stream.transformer import store as tstorage  # noqa: E402
from agi.stream.transformer.config import TOWER_TINY, TowerConfig  # noqa: E402

FAILED = []
T0 = time.time()


def expect(name: str, cond: bool, detail: str = "") -> None:
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


def small(**kw) -> TowerConfig:
    """Крошечная Башня с заменами (проверка — секунды)."""
    return TOWER_TINY._replace(warmup=1, **kw)


def check_anneal() -> None:
    """Пожизненный спад: множитель √(anneal/t) после anneal шагов, монотонен; anneal = 0 — шаг постоянен;
    контроль: круг с рестартом поднимает шаг обратно."""
    tw = Tower(50, small(anneal=1000))
    seen = [tw._alpha()[2] / tw.cfg.lr for _ in range(5000)]
    worst = max(abs(seen[t - 1] - (math.sqrt(1000 / t) if t > 1000 else 1.0)) for t in range(1, 5001))
    expect("спад: множитель √(anneal/t) после anneal шагов, прежде — единица", worst < 1e-12, "худшее отклонение %.1e" % worst)
    expect("спад: шаг монотонно убывает — рестартов нет", all(seen[i] >= seen[i + 1] for i in range(4999)),
           "шаг 1000-й %.3f → 5000-й %.3f" % (seen[999], seen[4999]))
    flat = Tower(50, small())
    expect("anneal = 0: шаг постоянен после разгона (расписание прежнее)",
           all(abs(flat._alpha()[2] / flat.cfg.lr - 1.0) < 1e-12 for _ in range(50)), "")
    cyc = Tower(50, small(cycle=100))
    seen = [cyc._alpha()[2] / cyc.cfg.lr for _ in range(102)]
    expect("контроль: круг с рестартом поднимает шаг к максимуму (спад — никогда)", seen[100] > seen[99] * 5,
           "конец круга %.3f → рестарт %.3f" % (seen[99], seen[100]))


def check_decay_matrices() -> None:
    """Распад только матрицам блоков и вложениям слов: гейты норм, вложения позиций и выход не тронуты."""
    ids = array("q", [1, 2, 3, 4, 5, 6, 7])
    tw = Tower(50, small(decay=0.5))
    tw.loss(ids)
    tw.backward()
    for name in tw.g:
        tw.g[name][:] = tw._zg[name]
    tw.dE[:] = zeros(len(tw.dE))
    keep = 1.0 - tw.cfg.lr * tw.cfg.decay          # шаг 1, разгон 1: sched = lr
    for name in ("0.Wq", "0.W1", "E", "P", "U", "0.G1", "Gf"):
        before = list(tw.p[name][:6])
        tw.apply(*tw._alpha())
        shrank = all(abs(a - b * keep) <= 1e-7 * abs(b) + 1e-9 for a, b in zip(tw.p[name][:6], before))
        want = name in ("0.Wq", "0.W1", "E")
        expect("распад: %s %s" % (name, "уменьшен на 1 − sched·decay" if want else "не тронут"),
               shrank == want, "до %.6f после %.6f" % (before[0], tw.p[name][0]))


def check_learns() -> None:
    """Спад учит: урок «7 → 42» выучен; случайный поток не выучивается."""
    lesson = Tower(100, small(anneal=50))
    for _ in range(300):
        lesson.step(array("q", [7, 42] + [3] * 14 + [7]))
    p = lesson.probs_last(array("q", [7]))
    top = max(range(lesson.live), key=p.__getitem__)
    expect("спад учит: после 7 модель ждёт 42", top == 42, "argmax %d, p = %.2f" % (top, p[top]))
    tw, rng = Tower(100, small(anneal=50)), random.Random(508)
    for _ in range(150):
        tw.step(array("q", [rng.randrange(100) for _ in range(17)]))
    got = tw.loss(array("q", [rng.randrange(100) for _ in range(17)]))
    expect("контроль: случайный поток спадом не выучивается (потеря у ln словаря)", got >= 0.9 * math.log(100),
           "%.3f (угадывание %.2f)" % (got, math.log(100)))


def check_embed_rows() -> None:
    """Шаг Адама по вложениям: каждая строка окна — СВОЙ градиент, и шаг равен эталону r_adam (этап 508: прежде все
    строки шли градиентом ПЕРВОЙ позиции — adam_rank1 с общим вектором). Контроль: adam_rank1 с общим вектором
    двигает разные строки одинаково — та самая яма; adam_rows — по-разному."""
    from agi.stream.motor.ref import r_adam
    d = TOWER_TINY.d
    ids = array("q", [5, 7, 11, 3, 13, 2, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 5])
    tw = Tower(64, small())
    tw.loss(ids)
    tw.backward()
    alpha, eps, _ = tw._alpha()
    rows = sorted({int(t) for t in ids[:-1]})
    size = len(tw.p["E"]) // 3
    grads = {r: array("f", [sum(tw.dE[t * d + i] for t in range(16) if tw.ids[t] == r) for i in range(d)]) for r in rows}
    before = {r: (array("f", tw.p["E"][r * d:(r + 1) * d]), array("f", tw.p["E"][size + r * d:size + (r + 1) * d]),
                  array("f", tw.p["E"][2 * size + r * d:2 * size + (r + 1) * d])) for r in rows}
    tw.apply(alpha, eps)
    worst = 0.0
    for r in rows:
        w, m, v = before[r]
        r_adam(w, m, v, grads[r], d, alpha, eps)
        worst = max(worst, max(abs(a - b) for a, b in zip(w, tw.p["E"][r * d:(r + 1) * d])))
    expect("вложения: каждая строка окна идёт своим градиентом и равна эталону r_adam (16 разных строк)",
           worst < 1e-6, "худшее отклонение %.1e" % worst)
    u1 = array("f", [0.05] * (6 * d))
    u2 = array("f", u1)
    idx, g, h = array("q", [0, 1]), array("f", [1.0, 1.0]), array("f", [0.01 * (i % 5 - 2) for i in range(d)])
    tw.k.adam_rank1(d, 8 * d, 16 * d)(u1, idx, g, h, 2, 1e-3, 1e-8)
    tw.k.adam_rows(d, 8 * d, 16 * d)(u2, idx, g, h + array("f", [-0.01 * (i % 5 - 2) for i in range(d)]), 2, 1e-3, 1e-8)
    same = all(abs(a - b) < 1e-9 for a, b in zip(u1[:d], u1[d:2 * d]))
    diff = any(abs(a - b) > 1e-6 for a, b in zip(u2[:d], u2[d:2 * d]))
    expect("контроль: adam_rank1 с общим вектором двигает строки ОДИНАКОВО (яма этапа 498), adam_rows — по-разному",
           same and diff, "")


def check_accum() -> None:
    """Накопление градиента (step_many): момент Адама равен (1−b1)·среднему градиентов трёх окон — все веса
    и вложения; контроль: шаг по ОДНОМУ окну — градиент этого окна, а не среднего."""
    from agi.stream.motor.kparts import B1
    rng = random.Random(508)
    wins = [array("q", [rng.randrange(60) for _ in range(17)]) for _ in range(3)]
    tw = Tower(64, small())
    grads, embeds, d = [], [], TOWER_TINY.d
    for w in wins:                                   # градиенты каждого окна с тех же весов — независимо
        tw.loss(w)
        tw.backward()
        grads.append({name: array("f", tw.g[name]) for name in tw.g})
        rows = {}
        for t in range(16):
            r = tw.ids[t]
            rows[r] = [rows.get(r, [0.0] * d)[i] + tw.dE[t * d + i] for i in range(d)]
        embeds.append(rows)
    mean = tw.step_many(wins)
    worst = 0.0
    for name in tw.g:
        if name == "E":                               # вложения — отдельно (g["E"] всегда нулевой: их градиент в dE)
            continue
        size = len(tw.p[name]) // 3
        for i in range(len(tw.g[name])):
            worst = max(worst, abs(tw.p[name][size + i] - (1 - B1) * sum(x[name][i] for x in grads) / 3))
    size = len(tw.p["E"]) // 3
    for r in set(embeds[0]) | set(embeds[1]) | set(embeds[2]):
        for i in range(d):
            want = (1 - B1) * sum(e.get(r, [0.0] * d)[i] for e in embeds) / 3
            worst = max(worst, abs(tw.p["E"][size + r * d + i] - want))
    expect("накопление: момент Адама = (1−b1)·среднее градиентов трёх окон (все веса и вложения)", worst < 1e-6,
           "худшее отклонение %.1e, потеря окон до шага %.3f" % (worst, mean))
    one = Tower(64, small())
    one.step(wins[0])
    size, g0 = len(one.p["0.Wq"]) // 3, grads[0]["0.Wq"]
    own = max(abs(one.p["0.Wq"][size + i] - (1 - B1) * g0[i]) for i in range(len(g0)))
    avg = max(abs(one.p["0.Wq"][size + i] - (1 - B1) * sum(x["0.Wq"][i] for x in grads) / 3) for i in range(len(g0)))
    expect("контроль: шаг по одному окну — градиент ЭТОГО окна (не среднего)", own < 1e-6 and avg > 1e-6,
           "своё %.1e, среднее %.1e" % (own, avg))


def check_worker_steps() -> None:
    """Работник получает счётчик шагов главного: со счётчиком 50 000 шаг пожизненного спада тише
    (anneal 2000 → множитель 0,2); контроль: работник с нулевым счётчиком делает полный шаг."""
    import tempfile
    from pathlib import Path
    from agi.stream.config import TINY
    from agi.stream.stream import Stream
    from agi.stream.towerpool import TowerPool
    cfg = small(anneal=2000)
    win = array("q", [3, 7, 9, 4, 2, 8, 5, 1, 6, 0, 11, 13, 17, 19, 23, 29, 31])
    with tempfile.TemporaryDirectory() as d:
        st = Stream(TINY._replace(tower=cfg, tower_workers=0), Path(d))
        moves = {}
        for steps in (0, 50000):
            pool = TowerPool(64, cfg, 1)
            before = array("f", st.tower.p["0.Wq"])
            pool.dispatch([st.tower.p[n] for n in sorted(st.tower.p)], [[win]], None, steps)
            done = None
            while done is None or done == []:             # [] — круг ещё не начат/собран; список словарей — готов
                done = pool.poll()
                time.sleep(0.01)
            pool.close()
            weights = dict(zip(sorted(st.tower.p), done[0]["weights"]))
            moves[steps] = max(abs(a - b) for a, b in zip(weights["0.Wq"], before))
        # первый шаг Адама: |Δw| = α·3,162; α с нуля (t = 1) = lr·√0,001/0,1 → 1,0e-3; со счётчиком 50 000 = lr·√(2000/50001) → 6,3e-4
        expect("работник продолжает счётчик шагов главного: первый шаг со счётчиком 50 000 — 6,3e-4 (спад 0,2), с нуля — 1,0e-3",
               abs(moves[50000] - 6.3e-4) < 1.5e-4 and abs(moves[0] - 1.0e-3) < 2e-4,
               "шаг с нуля %.1e, со счётчиком %.1e (ожидалось 1,0e-3 и 6,3e-4)" % (moves[0], moves[50000]))


def check_store_migration() -> None:
    """Опыт переживает смену правила: файл прежней версии читается; та же сеть — веса и счётчик прежние,
    правило действующее; другая сеть не переносится."""
    old = Tower(50, small(cycle=5000, decay=0.01))
    ids = array("q", [1, 2, 3, 4, 5, 6, 7])
    for _ in range(5):
        old.step(ids)
    data = tstorage.dumps(old)
    n = int.from_bytes(data[:4], "little")
    head = json.loads(data[4:4 + n].decode("utf-8"))
    head["cfg"].pop("anneal")                      # файл прежней версии: поля anneal ещё не было
    meta = json.dumps(head, ensure_ascii=False).encode("utf-8")
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "stream.tower")
        with open(path, "wb") as f:
            f.write(len(meta).to_bytes(4, "little") + meta + data[4 + n:])
        loaded = tstorage.load(path)
        rule = small(anneal=2000)                  # действующее правило при той же сети
        expect("файл прежнего правила читается: та же сеть, anneal в файле не было",
               tstorage.same_shape(loaded.cfg, rule) and loaded.cfg.anneal == 0, "")
        loaded.cfg = rule                          # как делает towermix._tower_load
        expect("опыт перенесён: счётчик шагов и веса прежние, правило — действующее",
               loaded.t == 5 and loaded.p["E"] == old.p["E"] and loaded.cfg.anneal == 2000, "шагов %d" % loaded.t)
        expect("контроль: другая сеть не переносится",
               not tstorage.same_shape(loaded.cfg, rule._replace(layers=rule.layers + 1)), "")


def main() -> int:
    check_anneal()
    check_decay_matrices()
    check_learns()
    check_embed_rows()
    check_accum()
    check_worker_steps()
    check_store_migration()
    print("stage508_check: %s (%.1f с)" % ("все проверки пройдены" if not FAILED else "провалено: " + ", ".join(FAILED),
                                            time.time() - T0))
    return 1 if FAILED else 0


run_all = main   # машина ярусов (tools/stages.py) зовёт run_all

if __name__ == "__main__":
    sys.exit(main())
