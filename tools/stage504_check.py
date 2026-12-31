# -*- coding: utf-8 -*-
"""Проверка этапа 504 — ОПЫТ НЕ ЖДЁТ МЕДЛЕННОГО: подача опыта и нить круга работников Башни
(agi/stream/stream.py, agi/core/seeker.py, agi/stream/background.py, towermix.py, rehearsemix.py).

Быстрая (секунды; малая модель TINY). Что доказывает:
1. Очередь весов ограничена: свыше потолка уходят СТАРШИЕ невыученные токены, остаются
   новейшие; без переполнения очередь не трогается (отрицательный контроль).
2. Веса учат за шаг сна до W_SPAN окон очереди, хвост из полных окон — весь; окно одно —
   учится одно (отрицательный контроль: больше окна не берётся).
3. Искатель больше не ждёт очередь весов: при огромной очереди добыча разрешена; потолок
   статей её останавливает (отрицательный контроль).
4. Нить круга Башни: при живых работниках круг обслуживает ОНА (имя нити), а не шаг сна;
   пауза её останавливает; прощание закрывает нить и работников. Отрицательный контроль:
   без работников нити нет и оборот невозможен.
Запуск: python3 tools/stage504_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import random
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.core import seeker as seeker_mod  # noqa: E402
from agi.core.seeker import Seeker  # noqa: E402
from agi.stream import stream as stream_mod  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.towerpool import POOL_TOKENS  # noqa: E402

FAILED = []
T0 = time.time()


def ok(name: str, cond: bool, detail: str = "") -> None:
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


def digits(rng: random.Random, count: int, base: int = 40) -> str:
    """Текст из count разных чисел-слов (каждое число — один токен)."""
    return " ".join(str(rng.randrange(base)) for _ in range(count))


def check_cap() -> None:
    """Очередь весов ограничена: сверх потолка уходят старшие невыученные токены."""
    words = " ".join(str(i) for i in range(1500))        # 1500 разных слов + маркер файла
    cap = stream_mod.W_QUEUE_CAP
    stream_mod.W_QUEUE_CAP = 500
    try:
        st = Stream(TINY)
        st.text(words)
    finally:
        stream_mod.W_QUEUE_CAP = cap
    heard = [stream_mod.FILE_ID] + st.vocab.encode(words)
    ok("очередь: свыше потолка уходят старшие, остаются новейшие 500",
       len(st.wqueue) == 500 and st.wqueue == heard[-500:], "длина %d" % len(st.wqueue))
    ok("очередь: весь токен опыт дошёл до счёта и истории (обрезка — только очередь весов)",
       len(st.history) == 1501 and st.tokens == 1501, "%d / %d" % (len(st.history), st.tokens))
    plain = Stream(TINY)
    plain.text(words)
    ok("отрицательный контроль: без переполнения очередь не тронута", len(plain.wqueue) == 1501, str(len(plain.wqueue)))


def check_span() -> None:
    """Веса учат до W_SPAN окон за шаг сна; хвост — целиком; одно окно — одно."""
    rng = random.Random(504)
    st = Stream(TINY)
    st.text(digits(rng, 10 * TINY.window))               # 10 окон очереди
    queued, steps = len(st.wqueue), st.weights.steps
    st.replay_step()
    took = queued - len(st.wqueue)
    ok("веса: за шаг сна выучено W_SPAN окон очереди",
       took == stream_mod.W_SPAN * TINY.window and st.weights.steps == steps + stream_mod.W_SPAN,
       "взято %d (окон %d)" % (took, st.weights.steps - steps))
    st.replay_step()
    ok("веса: хвост очереди короче W_SPAN окон выучен весь — неполное окно (один маркер файла) ждёт",
       len(st.wqueue) == 1 and st.weights.steps == steps + 10, "осталось %d" % len(st.wqueue))
    one = Stream(TINY)
    one.text(digits(rng, TINY.window - 1))               # маркер + 31 слово = ровно одно окно
    one.replay_step()
    ok("отрицательный контроль: окно одно — выучено ровно окно",
       len(one.wqueue) == 0 and one.weights.steps == 1, "осталось %d, шагов %d" % (len(one.wqueue), one.weights.steps))
    ok("очередь после шага — по-прежнему хвост истории (сохранение честно)",
       st.wqueue == st.history[len(st.history) - len(st.wqueue):], "длина %d" % len(st.wqueue))
    ok("счётчик выученного весами: 10 окон × window токенов",
       st.wlearned == 10 * TINY.window and one.wlearned == TINY.window, "выучено %d" % st.wlearned)
    line = st.status_line()
    ok("статус называет подачу и долю услышанного, выученную весами",
       "подача " in line and "веса выучили 100% услышанного" in line, line[line.index("подача "):][:60])
    fresh = Stream(TINY)
    fresh._feed_mark = (time.monotonic() - 1.0, 0)      # с прошлой отметки прошла секунда
    fresh.text(digits(random.Random(9), 100))
    ok("темп подачи: 101 токен за секунду услышки — около 100 т/с (метки реже полсекунды не считаются)",
       fresh.feed_rate is not None and 90.0 <= fresh.feed_rate <= 110.0,
       "—" if fresh.feed_rate is None else "%.0f т/с" % fresh.feed_rate)


def check_seeker() -> None:
    """Искатель не ждёт очередь весов; потолок статей работает."""
    with tempfile.TemporaryDirectory() as tmp:
        st = Stream(TINY)
        sk = Seeker(st, Path(tmp), allow_net=False)
        st.wqueue = [1] * 400_000
        ok("искатель: огромная очередь весов не останавливает добычу", not sk.full(), "очередь %d" % len(st.wqueue))
        st.wqueue = []
        sk.articles = seeker_mod.MAX_ARTICLES
        ok("отрицательный контроль: потолок статей останавливает добычу (новорождённая программа)",
           sk.full() and sk.article_ceiling() == seeker_mod.MAX_ARTICLES, "статей %d" % sk.articles)
        st.tokens = 200_000_000
        ok("потолок статей растёт с опытом: 250 тыс. статей при 200 млн токенов — добыча открыта",
           not sk.full() and sk.article_ceiling() == 800_000, "потолок %d" % sk.article_ceiling())
        sk.articles = sk.article_ceiling()
        ok("потолок вырос — но и он работает", sk.full(), "")
        ok("искателя не знает числа QUEUE_FULL (ожидание очереди удалено)", not hasattr(seeker_mod, "QUEUE_FULL"), "")


def check_tower_thread() -> None:
    """Нить круга Башни: круг обслуживает она, а не шаг сна; пауза и прощание её останавливают."""
    cfg = TINY._replace(tower_workers=1)
    with tempfile.TemporaryDirectory() as tmp:
        st = Stream(cfg, Path(tmp))
        ok("без живого круга нити нет и оборот невозможен (отрицательный контроль)",
           not st.background.tower_serving() and not st.tower_turn(), "")
        st.text(digits(random.Random(4), 600))
        turns = []
        turn = st._tower_pool_turn

        def spy(pool) -> None:
            turns.append(threading.current_thread().name)
            turn(pool)

        st._tower_pool_turn = spy
        st.background.resume()                            # главная нить: работники и нити рождаются здесь
        deadline = time.time() + 30.0
        while st.tower.t == 0 and time.time() < deadline:   # ждать первого сбора круга
            time.sleep(0.05)
        ok("нить круга: при живых работниках создана и служит",
           st.background.tower_serving() and st.tower_served() and not st.background.error,
           st.background.error or "")
        ok("круг работников обслуживает нить круга, а не шаг сна",
           "нить-круга-башни" in set(turns) and all(n != "MainThread" for n in turns),
           "оборотов %d: %s" % (len(turns), sorted(set(turns))))
        ok("круг собран: башня сделала шаги круга", st.tower.t > 0 and st.ttokens > 0,
           "шагов %d, токенов %d" % (st.tower.t, st.ttokens))
        steps = st.tower.t
        deadline = time.time() + 20.0
        while st.tower.t == steps and time.time() < deadline:   # второй круг: работники работают без шага сна
            time.sleep(0.05)
        ok("работник учит дальше без участия шага сна", st.tower.t > steps,
           "шагов %d → %d" % (steps, st.tower.t))
        st.background.pause()
        settled = st.tower.t
        time.sleep(0.4)
        ok("пауза: нить круга стоит — башня не меняется, пока человек пишет",
           st.tower.t == settled and st.background.tower_serving(), "шагов %d" % settled)
        st.background.stop()
        ok("прощание: нить круга кончена, работники закрыты",
           not st.background.tower_serving() and not st.tower_served() and not st.background.alive(), "")


def main() -> int:
    check_cap()
    check_span()
    check_seeker()
    check_tower_thread()
    print("stage504_check: %s (%.1f с)" % ("все проверки пройдены" if not FAILED else "провалено: " + ", ".join(FAILED),
                                            time.time() - T0))
    return 1 if FAILED else 0


run_all = main   # машина ярусов (tools/stages.py) зовёт run_all

if __name__ == "__main__":
    sys.exit(main())
