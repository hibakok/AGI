# -*- coding: utf-8 -*-
"""Проверка этапа 501 — живой опыт Башни (agi/stream/towermix.py, rehearsemix.py, towerpool.py).

Быстрая (секунды; малая модель TINY). Что доказывает:
1. Корм: покидающие историю блоки входят в ОБА резервуара (Коры и Башни) целиком —
   каждый токен ровно раз, с полным lead.
2. Окна блока: каждый токен блока — цель ровно раз, окно = ctx входов + ctx целей.
3. Состав круга: свежие окна — первый проход без круга (курсор не кружит); проход
   окончен, резервуар пуст — слепой круг другим курсором; в резервуаре блоки —
   репетиция окнами ЦЕЛИКОМ, без повтора блока в круге; свежие идут первыми, слепой
   круг — лишь остатком мощности.
4. Работник: возвращает прогресс блоков репетиции, сбор заносит его в резервуар;
   свежие окна — проба потери до учёбы, в резервуар не пишут.
5. Сохранение и чтение резервуара Башни и курсоров.
6. СЦЕНАРИЙ «ЗОЛОТОЙ РЫБКИ» для Башни: урок → залив случайными токенами → сон; при
   равных шагах сна с репетицией урок держится лучше, чем без неё; отрицательный
   контроль сценария: репетиция выключена — как без неё.
Запуск: python3 tools/stage501_check.py (из корня репозитория).
"""
from __future__ import annotations

import math
import os
import random
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.stream.config import TINY  # noqa: E402
from agi.stream.rehearse import TOP  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.towermix import LAP  # noqa: E402
from agi.stream.towerpool import TowerPool  # noqa: E402
from agi.stream.transformer.config import TOWER_TINY  # noqa: E402

FAILED = []
CTX, V = TINY.tower.ctx, TINY.vocab_max


def ok(name: str, cond: bool, detail: str = "") -> None:
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


def loss_of(tw, windows) -> float:
    return sum(tw.loss(w) for w in windows) / len(windows)


def wait(pool, limit: float = 30.0):
    """Дождаться конца круга работников (None — круг ещё идёт)."""
    done, waited = None, 0.0
    while done is None and waited < limit:
        time.sleep(0.02)
        waited += 0.02
        done = pool.poll()
    return done


def fish(mode: str, rounds: int) -> float:
    """«Золотая рыбка» для Башни: урок (случайный блок) → 40 эпох → залив истории случайными
    токенами (урока в истории нет) → сон кругами по 20 окон при равных шагах. mode: «репетиция»
    (блок урока в резервуаре Башни), «нет» (резервуар пуст — слепой круг), «выключено» (блок
    есть, выбор выключен — отрицательный контроль). -> потеря на окнах урока после сна."""
    st = Stream(TINY)
    r = random.Random(501)
    lead = [r.randrange(50, V) for _ in range(st.rehearse.span)]
    lesson = [r.randrange(50, V) for _ in range(st.rehearse.block)]
    windows = st._tower_windows(lead, lesson)
    for _ in range(40):
        for w in windows:
            st.tower.step(w)
    st.history = [r.randrange(50, V) for _ in range(400)]
    st.tcursor, st.tlap = len(st.history), 0            # первый проход окончен
    if mode != "нет":
        st.trehearse.add(lead, lesson, TOP, 0)
    if mode == "выключено":
        st._tower_recall = lambda need: []              # noqa: E731 — отрицательный контроль
    for _ in range(rounds):
        jobs, _slots = st._tower_jobs(20)
        for w in jobs[0]:
            st.tower.step(w)
    return loss_of(st.tower, windows)


def main() -> int:
    t0 = time.time()
    rng = random.Random(5010)
    st = Stream(TINY)
    span, block = st.rehearse.span, st.rehearse.block
    both = (st.rehearse, st.trehearse)

    # 1. корм
    gone1 = [rng.randrange(50, V) for _ in range(3 * block + 7)]
    gone2 = [rng.randrange(50, V) for _ in range(2 * block - 7)]     # всего 5 блоков без остатка
    taken = st._rehearse_feed(gone1)
    st._rehearse_feed(gone2)
    ok("корм: оба резервуара приняли блоки поровну", [res.size() for res in both] == [5, 5] and taken == 3,
       "Кора %d, Башня %d, первым срезом %d" % (st.rehearse.size(), st.trehearse.size(), taken))
    ok("корм: каждый ушедший токен — ровно раз, в обоих резервуарах",
       all(sum((list(res.data[s * res.stride + span:(s + 1) * res.stride]) for s in range(res.size())), [])
           == gone1 + gone2 for res in both), "")
    ok("корм: неполных хвостов не осталось", not st.rcarry and not st.trcarry, "")
    res = st.trehearse
    ok("корм: lead блока — span токенов перед ним; у первого — заполнение нулями",
       list(res.data[2 * res.stride:2 * res.stride + span]) == (gone1 + gone2)[2 * block - span:2 * block]
       and list(res.data[:span]) == [0] * span, "span %d, block %d" % (span, block))

    # 2. окна блока
    lead = [rng.randrange(50, V) for _ in range(span)]
    win = [rng.randrange(50, V) for _ in range(block)]
    wins = st._tower_windows(lead, win)
    ok("окна блока: block // ctx окон по ctx целей; каждый токен блока — цель ровно раз",
       len(wins) == block // CTX and all(len(w) == CTX + 1 for w in wins)
       and [t for w in wins for t in w[1:]] == win and list(wins[0][:1]) == lead[-1:], "%d окон" % len(wins))

    # 3. состав круга
    st = Stream(TINY)
    st.history = [rng.randrange(50, V) for _ in range(5 * CTX + 1)]
    jobs, slots = st._tower_jobs(3)
    ok("первый проход: свежие окна — куски истории по порядку, курсор вперёд без круга",
       slots[0] == [None] * 3 and st.tcursor == 4 * CTX and st.tepochs == 0
       and [list(w) for w in jobs[0]] == [st.history[CTX + i * CTX:CTX + (i + 1) * CTX + 1] for i in range(3)],
       "курсор %d, кругов %d" % (st.tcursor, st.tepochs))
    jobs, slots = st._tower_jobs(3)
    ok("проход окончен, резервуар пуст: слепой круг — другим курсором, первый проход не сбит",
       slots[0] == [LAP] * 3 and st.tcursor == 4 * CTX and st.tlap == 3 * CTX and st.tepochs == 0, "")
    jobs, slots = st._tower_jobs(3)
    ok("слепой круг берёт, что есть, и кружит на краю истории",
       len(slots[0]) == 1 and st.tlap == 4 * CTX and st.tepochs == 0
       and (st._tower_jobs(3)[1][0] == [LAP] * 3) and st.tepochs == 1 and st.tlap == 3 * CTX, "")
    st.trehearse.add(lead, win, TOP, 0)
    jobs, slots = st._tower_jobs(3)
    ok("резервуар с блоками: репетиция окнами блока — без слепого круга",
       slots[0] == [0] * 3 and [list(w) for w in jobs[0]] == [list(w) for w in st._tower_windows(lead, win)[:3]]
       and st.tepochs == 1, "")
    edge = (len(st.history) - st.tlap - CTX) // CTX        # на краю истории слепому кругу есть что взять
    jobs, slots = st._tower_jobs(10)
    ok("репетиция окнами ЦЕЛИКОМ; остаток мощности — слепой круг (столько, сколько есть)",
       slots[0] == [0] * (block // CTX) + [LAP] * min(6, max(edge, 0)), "%s" % slots[0])
    st.trehearse.add([rng.randrange(50, V) for _ in range(span)], [rng.randrange(50, V) for _ in range(block)], TOP, 0)
    jobs, slots = st._tower_jobs(10)
    ok("в одном круге блок повторяется не больше числа своих окон",
       slots[0][-2:] == [LAP, LAP] and sorted(slots[0][:-2]) == [0] * (block // CTX) + [1] * (block // CTX), "")
    st.tcursor = CTX
    jobs, slots = st._tower_jobs(6)
    ok("порядок круга: свежие → репетиция → слепой круг",
       slots[0][:3] == [None] * 3 and len(slots[0]) == 3 + 3
       and all(isinstance(s, int) and s >= 0 for s in slots[0][3:]), "%s" % slots[0])

    st.trehearse.add(lead, win, TOP, 0)
    st.tcursor = CTX                                   # свежие есть — отстающий первый проход
    picks = 0
    for _ in range(400):
        slot = st._tower_jobs(1, mix=True)[1][0][0]
        picks += isinstance(slot, int) and slot >= 0
    ok("одна нить: при отстающем первом проходе репетиция идёт с долей rehearse_share, затем — вся",
       picks >= 380 and st.tcursor == 4 * CTX, "репетиций %d из 400" % picks)

    # 4. работник
    st = Stream(TINY)
    st.history = [rng.randrange(50, V) for _ in range(5 * CTX + 1)]
    st.tcursor = len(st.history)
    st.trehearse.add(lead, win, TOP, 0)
    names = sorted(st.tower.p)
    pool = TowerPool(st.tower.rows, TOWER_TINY, 1)
    jobs, slots = st._tower_jobs(3)
    took = pool.dispatch([st.tower.p[n] for n in names], jobs, slots)
    done = wait(pool)
    r = done[0] if done else None
    ok("работник: круг репетиции вернул прогресс блока (до шага — из step, после — прямой ход)",
       bool(took) and r is not None and not pool.errors and r["before"] is None
       and [p[0] for p in r["progress"]] == [0] and all(math.isfinite(p[1]) and math.isfinite(p[2]) for p in r["progress"]),
       "" if r is None else "прогресс %s" % (r["progress"],))
    steps0, rehearsed0 = st.tower.t, st.trehearse.rehearsed
    st._tower_job_tokens = 3 * CTX
    st._tower_merge(pool, done)
    ok("сбор: среднее весов в башню, шаги круга, прогресс — в резервуар",
       st.tower.t == steps0 + pool.steps and st.tower.t > steps0 and st.trehearse.rehearsed == rehearsed0 + 1
       and st.trehearse.prio[0] < TOP and st.ttokens == 3 * CTX, "шагов %d → %d, приоритет %.2f" % (steps0, st.tower.t, st.trehearse.prio[0]))
    pool.close()
    st.tcursor = CTX
    jobs, slots = st._tower_jobs(3)
    pool = TowerPool(st.tower.rows, TOWER_TINY, 1)
    pool.dispatch([st.tower.p[n] for n in names], jobs, slots)
    done = wait(pool)
    r = done[0] if done else None
    ok("работник: свежие окна — проба потери до учёбы, без прогресса для резервуара",
       r is not None and not pool.errors and r["before"] is not None and r["progress"] == [] and slots[0] == [None] * 3,
       "" if r is None else "потеря до учёбы %.2f" % r["before"])
    pool.close()
    ok("работники закрыты", pool.live() == 0, "")

    # 5. сохранение
    with tempfile.TemporaryDirectory() as d:
        st = Stream(TINY, Path(d))
        st.history = [rng.randrange(50, V) for _ in range(3 * CTX + 1)]
        st._rehearse_feed([rng.randrange(50, V) for _ in range(2 * block)])
        st.tcursor, st.tlap, st.tepochs = 123, 45, 2
        st.trehearse.note(0, 5.0, 3.0, 8)
        st.save()
        back = Stream(TINY, Path(d))
        ok("сохранение: резервуар Башни читается (блоки, данные, приоритеты, счётчики)",
           back.trehearse.size() == st.trehearse.size() and back.trehearse.data == st.trehearse.data
           and back.trehearse.prio == st.trehearse.prio and back.trehearse.rehearsed == st.trehearse.rehearsed,
           "блоков %d" % st.trehearse.size())
        ok("сохранение: курсоры первого прохода и слепого круга читаются", back.tcursor == 123 and back.tlap == 45 and back.tepochs == 2,
           "курсор %d, круг %d, кругов %d" % (back.tcursor, back.tlap, back.tepochs))

    # 6. золотая рыбка
    rounds = 8
    fresh = fish_lesson = None
    st = Stream(TINY)
    r = random.Random(501)
    windows = st._tower_windows([r.randrange(50, V) for _ in range(st.rehearse.span)],
                                [r.randrange(50, V) for _ in range(st.rehearse.block)])
    fresh = loss_of(st.tower, windows)
    for _ in range(40):
        for w in windows:
            st.tower.step(w)
    learned = loss_of(st.tower, windows)
    a, b, c = fish("репетиция", rounds), fish("нет", rounds), fish("выключено", rounds)
    ok("золотая рыбка: урок выучен до залива", learned < fresh - 1.0, "новый %.2f → выучен %.2f" % (fresh, learned))
    ok("золотая рыбка: при равных шагах сна с репетицией урок держится лучше, чем без неё",
       a < b - 0.2, "с репетицией %.2f, без — %.2f (%d кругов по 20 окон)" % (a, b, rounds))
    ok("отрицательный контроль сценария: выключенная репетиция = без неё", abs(c - b) < 1e-9,
       "%.4f против %.4f" % (c, b))

    print("stage501_check: %s (%.1f с)" % ("все проверки пройдены" if not FAILED else "провалено: " + ", ".join(FAILED), time.time() - t0))
    return 1 if FAILED else 0


run_all = main   # машина ярусов (tools/stages.py) зовёт run_all


if __name__ == "__main__":
    sys.exit(main())
