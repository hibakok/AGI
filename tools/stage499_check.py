# -*- coding: utf-8 -*-
"""Проверки этапа 499 — честная цель Глубокого Потока и правило обучения на масштабе.

Кирпичик: вход — ничего; выход — строки «[ OK ]/«[ FAIL ]» и код возврата; функция —
доказать, что (1) башня предсказывает СЛЕДУЮЩИЙ токен, а не копирует текущий (случайные
токены не выучиваются; после урока «A → B» выход после A есть B); (2) расписание шага
считается как задано (косинус внутри круга, рестарт, разгон); (3) весовой распад
уменьшает веса при нулевом градиенте и не трогает моменты Адама; (4)-rule не вредит
короткому обучению (потеря закономерного потока падает так же).
"""
from __future__ import annotations

import math
import os
import random
import sys
import time
from array import array

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from agi.stream.motor.ref import zero, zeros                       # noqa: E402  (нули для буферов)
from agi.stream.transformer import Tower                      # noqa: E402
from agi.stream.transformer.config import TOWER_TINY, TowerConfig   # noqa: E402

RESULTS: list = []


def expect(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append(ok)
    print("[ {} ] {} — {}".format("OK" if ok else "FAIL", name, detail))


def small(**kw) -> TowerConfig:
    base = dict(d=32, dff=64, layers=2, heads=2, ctx=32, lr=0.004, warmup=5, wscale=0.2)
    base.update(kw)
    return TowerConfig(**base)


def check_next_token() -> None:
    """Цель — следующий токен: случайный поток не выучивается; урок «A → B» даёт B после A."""
    tw, rng = Tower(100, small()), random.Random(499)
    for _ in range(120):
        tw.step(array("q", [rng.randrange(100) for _ in range(33)]))
    fresh = array("q", [rng.randrange(100) for _ in range(33)])
    got, floor = tw.loss(fresh), 0.9 * math.log(100)
    expect("случайные токены не выучиваются (потеря у ln словаря)", got >= floor, "%.3f ≥ %.3f" % (got, floor))
    lesson = Tower(100, small())
    for _ in range(150):
        lesson.step(array("q", [7, 42] + [3] * 30 + [7]))
    p = lesson.probs_last(array("q", [7]))
    top = max(range(lesson.live), key=p.__getitem__)
    expect("урок «7 → 42»: после 7 модель ждёт 42", top == 42, "argmax %d, p = %.2f" % (top, p[top]))


def check_schedule() -> None:
    """Косинус внутри круга, рестарт к lr, разгон в начале."""
    tw = Tower(100, small(cycle=100, lr_floor=0.1))
    seen = []
    for _ in range(205):
        alpha, _, sched = tw._alpha()
        seen.append(sched)
    def want(t: int) -> float:                                    # расписание: lr · разгон · косинус круга
        warm = min(1.0, t / 5)
        u = (t - 1) % 100 / 100
        return 0.004 * warm * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * u)))
    worst = max(abs(seen[i] - want(i + 1)) for i in range(205))
    expect("расписание: разгон, косинус круга, тёплый рестарт — как задано", worst < 1e-12,
           "шаг 1 %.6f, конец круга %.6f, рестарт %.6f; худшее отклонение %.1e" % (seen[0], seen[99], seen[100], worst))


def check_decay() -> None:
    """Весовой распад: при нулевом градиенте веса уменьшаются, моменты не растут; decay = 0 — веса не меняются."""
    ids = array("q", [1, 2, 3, 4, 5, 6, 7])
    plain = Tower(50, small())
    plain.loss(ids)
    plain.backward()
    for name in plain.g:
        zero(plain.g[name])
    plain.dE[:] = zeros(len(plain.dE))
    before = list(plain.p["0.Wq"][:8])
    plain.apply(*plain._alpha())
    moved = max(abs(a - b) for a, b in zip(plain.p["0.Wq"][:64], before + list(plain.p["0.Wq"][8:64])))
    expect("decay = 0: шаг с нулевым градиентом не двигает веса", moved == 0.0, "сдвиг %.1e" % moved)
    tw = Tower(50, small(decay=0.5))
    tw.loss(ids)
    tw.backward()
    for name in tw.g:
        zero(tw.g[name])
    tw.dE[:] = zeros(len(tw.dE))
    w0, m0 = tw.p["0.Wq"][0], tw.p["0.Wq"][len(tw.g["0.Wq"])]
    tw.apply(*tw._alpha())
    w1, sched = tw.p["0.Wq"][0], tw.cfg.lr   # sched шага 1 с разгоном 1/5
    sched = tw.cfg.lr / max(1, tw.cfg.warmup)
    expect("decay > 0: вес умножен на 1 − sched·decay", abs(w1 - w0 * (1.0 - sched * 0.5)) < 1e-7 * abs(w0) + 1e-9,
           "%.6f → %.6f" % (w0, w1))
    expect("decay не трогает моменты Адама", tw.p["0.Wq"][len(tw.g["0.Wq"])] == m0, "")


def check_rule_training() -> None:
    """Тёплые рестарты продолжают учить: потеря в концах кругов падает от круга к кругу, и выученное не разрушается."""
    pattern = [i % 7 for i in range(32)]
    tw = Tower(20, small(decay=0.01, cycle=40))
    ends = []
    for step in range(120):
        last = tw.step(array("q", pattern))
        if step % 40 == 39:
            ends.append(last)
    expect("круги спуска: в концах кругов потеря падает", ends[0] > ends[1] > ends[2],
           "круг 1 %.3f → круг 2 %.3f → круг 3 %.3f" % tuple(ends))
    expect("круги спуска: выученное закрепляется (потеря мала)", ends[2] < 0.3, "%.3f (угадывание ln 7 ≈ 1,95)" % ends[2])


def check_seam() -> None:
    """Шов в Поток: Башня учится во сне, доля честна (слабая — почти ноль), файл читается, строка статуса называет её."""
    import tempfile
    from pathlib import Path
    from agi.stream.config import TINY
    from agi.stream.stream import Stream
    from agi.stream.towerpool import TowerPool
    with tempfile.TemporaryDirectory() as d:
        st = Stream(TINY, Path(d))
        for _ in range(40):
            st.turn("привет как дела у тебя сегодня", "привет у меня всё хорошо сегодня")
        t0 = len(st.history)
        for _ in range(60):
            st.replay_step()
        expect("шов: Башня сделала шаги сна", st.tower.t > 0 and st.ttokens > 0, "шагов %d" % st.tower.t)
        expect("шов: слабая Башня почти не влияет на смесь", st.tshare < 0.05, "доля %.3f" % st.tshare)
        expect("шов: строка статуса называет Башню", "башня:" in st.status_line(), "")
        st.save()
        back = Stream(TINY, Path(d))
        expect("шов: файл stream.tower читается (шаги и доля сохранены)",
               back.tower.t == st.tower.t and back.tepochs == st.tepochs and abs(back.tshare - st.tshare) < 1e-9,
               "шагов %d" % back.tower.t)
        got = st.forecast(st.context("привет как дела"))
        expect("шов: порождение живого контура работает", got is not None, "" if got is None else str(got[0][:4]))


def check_pool() -> None:
    """Многоядерный сон: работник учит те же окна, что однопроцессный шаг (бит в бит); живой контур с работником
    собирает круг в башню и закрывает работников при прощании."""
    import tempfile
    from pathlib import Path
    from agi.stream.config import TINY
    from agi.stream.stream import Stream
    from agi.stream.towerpool import TowerPool
    rows, rng = 200, random.Random(3)
    tw, ref = Tower(rows, TOWER_TINY), Tower(rows, TOWER_TINY)
    windows = [array("q", [rng.randrange(rows - 4) for _ in range(TOWER_TINY.ctx + 1)]) for _ in range(3)]
    for w in windows:
        ref.step(w)
    names = sorted(tw.p)
    pool = TowerPool(rows, TOWER_TINY, 1)
    took = pool.dispatch([tw.p[n] for n in names], [windows])
    done, waited = None, 0
    while done is None and waited < 60:
        time.sleep(0.05)
        waited += 0.05
        done = pool.poll()
    worst = max(abs(a - b) for n in names for a, b in zip(done[0]["weights"][names.index(n)], ref.p[n])) if done else 9.0
    expect("пул башни: работник взят круг и вернул веса", bool(took) and bool(done and done[0]) and not pool.errors, "")
    expect("пул башни: результат работника = однопроцессные шаги (бит в бит)", worst == 0.0, "макс. отклонение %.1e" % worst)
    pool.close()
    expect("пул башни: работники закрыты", pool.live() == 0, "")
    with tempfile.TemporaryDirectory() as d:
        st = Stream(TINY._replace(tower_workers=1), Path(d))
        for _ in range(40):
            st.turn("привет как дела у тебя сегодня", "привет у меня всё хорошо сегодня")
        st.tower_wake()
        steps0 = st.tower.t
        for _ in range(40):
            st.replay_step()
        had_pool = st._tower_pool is not None
        st.tower_sleep_end()
        expect("шов с работником: круг собран в башню (шаги растут)", had_pool and st.tower.t > steps0, "шагов %d → %d" % (steps0, st.tower.t))
        expect("шов с работником: прощание закрывает работников", st._tower_pool is None, "")


def run_all() -> None:
    check_next_token()
    check_schedule()
    check_decay()
    check_rule_training()
    check_seam()
    check_pool()
    bad = RESULTS.count(False)
    print("stage499_check: {}".format("все проверки пройдены" if not bad else "FAIL {} из {}".format(bad, len(RESULTS))))
    return 1 if bad else 0   # код выхода отдаёт __main__ (stagerun/CI звали run_all и видели «упал: SystemExit»)


if __name__ == "__main__":
    sys.exit(run_all())
