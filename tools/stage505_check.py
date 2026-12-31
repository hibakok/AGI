# -*- coding: utf-8 -*-
"""Проверка этапа 505 — ПАМЯТЬ О ЧЕЛОВЕКЕ (agi/stream/rehearse.py, rehearsemix.py).

Быстрая (секунды; малая модель TINY). Что доказывает:
1. Важность блока при корме: блок с речью человека (ответом программы или его событием чувств)
   входит в ОБА резервуара с важностью DIALOGUE и попадает в список talk; сетевой текст — важность 1.
2. Выбор только среди оборотов с человеком (pick_talk): при равном приоритете выбираются лишь
   обороты; в составе круга им гарантирована доля окон (need // TALK_SHARE, целиком блоками);
   отрицательный контроль — без оборотов доля пуста, состав прежний.
3. Сохранение: важность и список talk переживают запись/чтение; файл прежнего формата читается
   с важностью 1; замена оборота обычным опытом убирает его из talk.
4. СЦЕНАРИЙ «ЗОЛОТОЙ РЫБКИ» НА ДИАЛОГЕ: два урока — оборот с человеком и сетевой текст —
   среди 150 блоков резервуара Башни, залив случайными токенами, сон 240 кругов по 20 окон:
   оборот репетируется чаще и помнится лучше (потеря ниже). Отрицательный контроль сценария:
   доля выключена — оборот репетируется как случайный блок.
Запуск: python3 tools/stage505_check.py (из корня репозитория).
"""
from __future__ import annotations

import json
import os
import random
import sys
import time
import zlib
from array import array

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.stream.config import TINY  # noqa: E402
from agi.stream.rehearse import DIALOGUE, OLD_MAGIC, Reservoir, TOP  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.tokens import AGENT_ID, EVENT_ID, FILE_ID, USER_ID  # noqa: E402

FAILED = []
T0 = time.time()
CTX, V = TINY.tower.ctx, TINY.vocab_max


def ok(name: str, cond: bool, detail: str = "") -> None:
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


def check_feed() -> None:
    """Корм: оборот с человеком — важность DIALOGUE, сетевой текст — 1 (оба резервуара)."""
    st = Stream(TINY)
    rng = random.Random(505)
    block = st.trehearse.block
    plain = [FILE_ID] + [rng.randrange(50, V) for _ in range(block - 1)]
    st._rehearse_feed(list(plain))
    talk = [USER_ID] + [rng.randrange(50, V) for _ in range(block - 2)] + [AGENT_ID]
    st._rehearse_feed(list(talk))
    ok("корм: оборот с человеком — важность DIALOGUE в резервуаре Башни и Коры",
       st.trehearse.worth[1] == DIALOGUE and st.rehearse.worth[1] == DIALOGUE, "важности %s" % list(st.trehearse.worth))
    ok("корм: сетевой текст — важность 1", st.trehearse.worth[0] == 1.0 and st.rehearse.worth[0] == 1.0, "")
    st._rehearse_feed([EVENT_ID] + [rng.randrange(50, V) for _ in range(block - 1)])
    ok("корм: событие чувств человека (картинка, звук) — важность DIALOGUE", st.trehearse.worth[2] == DIALOGUE and st.trehearse.talk == [1, 2],
       "важности %s, список %s" % (list(st.trehearse.worth), st.trehearse.talk))
    ok("список оборотов в резервуаре Башни — оборот и событие чувств, сетевого текста в нём нет", st.trehearse.talk == [1, 2], str(st.trehearse.talk))


def check_pick() -> None:
    """Турнир только по оборотам и доля в составе круга; контроль — без оборотов состав прежний."""
    rng = random.Random(7)
    res = Reservoir(200 * 16, 8, 16, rng)
    for i in range(200):
        res.add([0] * 8, [i] * 16, 1.0, 0, DIALOGUE if i < 20 else 1.0)
    ok("список оборотов с человеком — только они", res.talk == list(range(20)), "в списке %d" % len(res.talk))
    hits = 0
    for _ in range(300):
        _, _, slot = res.pick_talk(10)
        hits += slot < 20
    ok("выбор среди оборотов: берутся только обороты", hits == 300, "%d из 300" % hits)
    plain = Reservoir(200 * 16, 8, 16, rng)
    for i in range(200):
        plain.add([0] * 8, [i] * 16, 1.0, 0)
    ok("отрицательный контроль: без оборотов выбор среди них пуст", plain.pick_talk(10) is None, "")
    st = Stream(TINY)
    lead = [1] * st.trehearse.span
    st.trehearse.add(lead, [rng.randrange(50, V) for _ in range(st.trehearse.block)], TOP, 0, DIALOGUE)   # слот 0
    for _ in range(30):
        st.trehearse.add(lead, [rng.randrange(50, V) for _ in range(st.trehearse.block)], TOP, 0)
    st.history = [rng.randrange(50, V) for _ in range(5 * CTX + 1)]
    st.tcursor = len(st.history)
    calls = []
    pick_talk = st.trehearse.pick_talk
    st.trehearse.pick_talk = lambda step: (calls.append(step), pick_talk(step))[1]
    st.background_steps = 40
    jobs, slots = st._tower_jobs(80)
    ok("состав круга: обороту с человеком — доля окон круга ЦЕЛИКОМ блоком (один блок — 4 окна из 80)",
       len(slots[0]) == 80 and slots[0][:4] == [0] * 4 and slots[0][4] != 0 and len(calls) >= 1,
       "первые слоты %s, выборов среди оборотов %d" % (slots[0][:8], len(calls)))
    calls.clear()
    from agi.stream import towermix
    share = towermix.TALK_SHARE
    towermix.TALK_SHARE = 10 ** 9
    try:
        st.background_steps = 48
        jobs, slots = st._tower_jobs(80)
    finally:
        towermix.TALK_SHARE = share
    ok("отрицательный контроль: доля выключена — обороты не запрашивались, круг — турнир прогресса",
       not calls and len(slots[0]) == 80, "выборов среди оборотов %d" % len(calls))
    st.background_steps = 104                                      # шаг нити, кратный TALK_SHARE
    jobs, slots = st._tower_jobs(1)
    ok("шаг одной нити: на шаге, кратном TALK_SHARE, окно — оборот с человеком", slots[0] == [0], str(slots[0]))
    st.background_steps = 103
    jobs, slots = st._tower_jobs(1)
    ok("шаг одной нити на прочих шагах: одно окно турнира прогресса", len(slots[0]) == 1, str(slots[0]))


def check_storage() -> None:
    """Важность переживает запись/чтение; файл прежнего формата читается с важностью 1."""
    rng = random.Random(3)
    res = Reservoir(3 * 16, 8, 16, rng)
    res.add([0] * 8, [1] * 16, TOP, 0, DIALOGUE)
    res.add([0] * 8, [2] * 16, 1.0, 3)
    back = Reservoir.loads(res.dumps(), 8, 16, rng)
    ok("сохранение: важность и данные читаются точно", back is not None and back.worth == res.worth and back.data == res.data
       and list(back.prio) == list(res.prio), "важности %s" % list(res.worth))
    raw = res.dumps()
    blob = zlib.decompress(raw[12:])
    head = blob[:int.from_bytes(raw[8:12], "little")]
    old_head = json.dumps(json.loads(head)[:7]).encode("utf-8")   # прежний формат: в шапке нет важности
    old = OLD_MAGIC.encode("ascii") + len(old_head).to_bytes(4, "little") + zlib.compress(old_head + blob[len(head):], 1)
    old_res = Reservoir.loads(old, 8, 16, rng)
    ok("файл прежнего формата (AGNIRSR1) читается с важностью 1 всех блоков",
       old_res is not None and list(old_res.worth) == [1.0, 1.0] and old_res.data == res.data, "")
    ok("чужая магия не читается", Reservoir.loads(b"AGNIRSRX" + old[8:], 8, 16, rng) is None, "")


def fish(quota_on: bool, rounds: int = 240) -> dict:
    """«Золотая рыбка» на диалоге: два урока (оборот с человеком — маркер USER_ID; сетевой текст —
    FILE_ID) выучены 40 эпох, в резервуаре Башни среди 150 случайных блоков; залив случайными
    окнами; сон кругами по 20 окон. quota_on=False — доля оборотов выключена (отрицательный
    контроль). -> числа: репетиции того и другого, их потери в конце."""
    from agi.stream import towermix
    st = Stream(TINY)
    r = random.Random(505)
    span, block = st.trehearse.span, st.trehearse.block

    def lesson(marker: int):
        lead = [r.randrange(50, V) for _ in range(span)]
        win = [marker] + [r.randrange(50, V) for _ in range(block - 1)]
        return lead, win, st._tower_windows(lead, win)

    lead_d, win_d, wins_d = lesson(USER_ID)
    _, win_w, wins_w = lesson(FILE_ID)
    fresh = (loss_of(st.tower, wins_d) + loss_of(st.tower, wins_w)) / 2
    for _ in range(40):
        for w in wins_d + wins_w:
            st.tower.step(w)
    learned = (loss_of(st.tower, wins_d) + loss_of(st.tower, wins_w)) / 2
    ok("рыбка: оба урока выучены до залива", learned < fresh - 1.0, "%.2f → %.2f" % (fresh, learned))
    st.trehearse.add(lead_d, win_d, TOP, 0, DIALOGUE)                 # слот 0 — оборот с человеком
    st.trehearse.add([0] * span, win_w, TOP, 0)                       # слот 1 — сетевой текст
    for _ in range(150):                                                # прочий опыт
        st.trehearse.add([r.randrange(50, V) for _ in range(span)], [r.randrange(50, V) for _ in range(block)], TOP, 0)
    st.history = [r.randrange(50, V) for _ in range(5 * CTX + 1)]
    st.tcursor = len(st.history)                                       # первый проход окончен: круг = репетиция + слепой круг
    for _ in range(400):                                               # залив: случайные окна урока не содержат
        st.tower.step(array("q", [r.randrange(50, V) for _ in range(CTX + 1)]))
    share, picks = towermix.TALK_SHARE, [0, 0]
    towermix.TALK_SHARE = 8 if quota_on else 10 ** 9
    try:
        for _ in range(rounds):
            st.background_steps += 1                                   # давность блоков идёт, как в живом сне
            jobs, slots = st._tower_jobs(20)
            for w, slot in zip(jobs[0], slots[0]):
                loss = st.tower.step(w)
                if slot in (0, 1):
                    picks[slot] += 1
                    st.trehearse.note(slot, loss, st.tower.loss(w), st.background_steps)
    finally:
        towermix.TALK_SHARE = share
    return {"picks_d": picks[0], "picks_w": picks[1], "loss_d": loss_of(st.tower, wins_d), "loss_w": loss_of(st.tower, wins_w)}


def loss_of(tw, windows) -> float:
    return sum(tw.loss(w) for w in windows) / len(windows)


def check_fish() -> None:
    on, off = fish(True), fish(False)
    ok("рыбка: оборот с человеком репетируется чаще сетевого текста (доля включена)",
       on["picks_d"] >= 10 * max(1, on["picks_w"]) and on["picks_d"] >= 120,
       "репетиций %d против %d (доля выключена: %d против %d)" % (on["picks_d"], on["picks_w"], off["picks_d"], off["picks_w"]))
    ok("отрицательный контроль сценария: доля выключена — оборот репетируется как случайный блок",
       off["picks_d"] <= 30 and off["picks_d"] < 5.0 * max(1, off["picks_w"]),
       "репетиций %d против %d" % (off["picks_d"], off["picks_w"]))
    ok("рыбка: оборот с человеком помнится лучше (потеря ниже)", on["loss_d"] < on["loss_w"],
       "%.2f против %.2f (доля выключена: %.2f / %.2f)" % (on["loss_d"], on["loss_w"], off["loss_d"], off["loss_w"]))


def main() -> int:
    check_feed()
    check_pick()
    check_storage()
    check_fish()
    print("stage505_check: %s (%.1f с)" % ("все проверки пройдены" if not FAILED else "провалено: " + ", ".join(FAILED),
                                            time.time() - T0))
    return 1 if FAILED else 0


run_all = main   # машина ярусов (tools/stages.py) зовёт run_all

if __name__ == "__main__":
    sys.exit(main())
