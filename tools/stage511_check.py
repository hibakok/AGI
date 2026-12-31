# -*- coding: utf-8 -*-
"""Проверка этапа 511 — ПОЗИЦИЯ ПОВЕРХ КЭША КЛЮЧЕЙ (agi/stream/transformer/decode.py,
transformer/speak.py): голос Башни без пересчёта всего окна на каждом токене.

Быстрая (секунды). Что доказывает:
0. Равенство: порождение через кэш (speak) и порождение полным пересчётом
   (прежнее правило: probs_last на каждый токен) дают те же строки и вероятности
   — на маленькой Башне и на размерах живой (d128×4) и следующей (d256×6), в окнах
   короче ctx, ровно ctx и со сдвигом (длиннее ctx).
1. Скорость: d128×4, окно 128 — порождение 48 токенов через кэш быстрее пересчёта
   минимум втрое (замер печатается).
2. Шов: пустое окно, потолок 0, конец строкой stop, ошибка позиции — как прежде.
3. Память: копия Башни по размерам сети; работники — по бюджету памяти; память ПК определена.
Запуск: python3 tools/stage511_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import random
import sys
import time
from array import array

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.stream.transformer import Tower  # noqa: E402
from agi.stream.transformer.config import TOWER_LIVE, TOWER_MID, TowerConfig, TOWER_TINY  # noqa: E402
from agi.stream.transformer.speak import _best, speak  # noqa: E402
from agi.stream.towerpool import tower_bytes, total_ram, workers_for_ram  # noqa: E402

FAILED = []
T0 = time.time()
TOTAL = 0
NEVER = 6000                                   # строка «конец», которая никогда не выигрывает (смещение −1e30)


def expect(name: str, cond: bool, detail: str = "") -> None:
    global TOTAL
    TOTAL += 1
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


def slow(tower, rows: array, limit: int, stop: int):
    """Прежнее правило порождения: полный ход по окну на КАЖДЫЙ токен (эталон равенства)."""
    ctx = tower.cfg.ctx
    window = array("q", rows[-ctx:]) if len(rows) > ctx else array("q", rows)
    out, probs = array("q"), []
    if not len(window):
        return out, probs, False
    for _ in range(max(0, limit)):
        best, top = _best(tower.probs_last(window), tower.live)
        out.append(best)
        probs.append(top)
        if best == stop:
            return out, probs, True
        window.append(best)
        if len(window) > ctx:
            del window[0]
    return out, probs, False


def born(cfg: TowerConfig, rows: int, seed: int, never: bool = True) -> Tower:
    """Башня со случайными весами; при never последняя живая строка никогда не выигрывает
    (смещение −1e30) — порождение не обрывается и доходит до потолка и сдвига."""
    tw = Tower(rows, cfg, [0.0] * rows, seed)
    if never:
        tw.p["U"][(rows - 4 - 1) * (cfg.d + 4) + cfg.d] = -1e30
    return tw


def same(a, b, what: str) -> None:
    """Сверить два порождения: строки в точности, вероятности до 1e-5."""
    ok = list(a[0]) == list(b[0]) and a[2] == b[2] and len(a[1]) == len(b[1]) and all(
        abs(x - y) <= 1e-5 for x, y in zip(a[1], b[1]))
    expect(what, ok, "%d и %d строк" % (len(a[0]), len(b[0])))


def check_equal() -> None:
    """Равенство кэша и пересчёта на размерах и окнах разной длины."""
    rng = random.Random(511)
    sizes = (("крошечная d16×2 ctx16", TOWER_TINY._replace(warmup=1), 20, 40),
             ("d32×2 ctx32", TowerConfig(d=32, dff=64, layers=2, heads=4, ctx=32, warmup=1, wscale=0.2), 40, 70),
             ("рождение d128×4 ctx128", TOWER_LIVE, 64, 150),
             ("ступень роста d256×6 ctx128", TOWER_MID, 64, 150))
    for name, cfg, rows, limit in sizes:
        tw = born(cfg, rows, 1)
        live = rows - 4
        for start in (0, max(1, cfg.ctx // 2), cfg.ctx - 1, cfg.ctx):
            window = array("q", [rng.randrange(live) for _ in range(start)])
            same(speak(tw, window, limit, NEVER), slow(tw, window, limit, NEVER),
                 "%s: окно %d, порождение %d — кэш = пересчёт" % (name, start, limit))


def check_speed() -> None:
    """Скорость: кэш против пересчёта на живом размере."""
    rng, cfg = random.Random(7), TOWER_LIVE
    tw = born(cfg, 64, 2)
    window = array("q", [rng.randrange(60) for _ in range(cfg.ctx // 2)])   # половина окна: 48 токенов идут поверх кэша
    t0 = time.process_time()
    slow(tw, window, 48, NEVER)
    full = time.process_time() - t0
    t0 = time.process_time()
    fast = speak(tw, window, 48, NEVER)
    cached = time.process_time() - t0
    expect("d128×4: 48 токенов через кэш быстрее пересчёта минимум втрое", cached * 3 <= full,
           "пересчёт %.2f с, кэш %.3f с (×%.0f), %.0f ток/с" % (full, cached, full / max(cached, 1e-9), 48 / max(cached, 1e-9)))
    expect("скоростное порождение дошло до потолка", len(fast[0]) == 48 and not fast[2])


def check_seam() -> None:
    """Шов: прежние обещания speak сохранены."""
    tw = born(TOWER_TINY._replace(warmup=1), 20, 3, never=False)
    stop = 20 - 4 - 1                           # последняя живая строка — обучаемый конец
    empty = speak(tw, array("q"), 5, NEVER)
    expect("пустое окно — пусто", empty == (array("q"), [], False))
    zero = speak(tw, array("q", [1, 2]), 0, stop)
    expect("потолок 0 — пусто", zero == (array("q"), [], False))
    seq = array("q", [7, 8, 9, stop] * 6)
    for _ in range(120):
        tw.step(seq[:TOWER_TINY.ctx + 1])
    rows, probs, ended = speak(tw, array("q", [7, 8]), 6, stop)
    expect("выученный конец — строка stop и признак конца", list(rows) == [9, stop] and ended, str(list(rows)))
    try:
        tw.decode(1, TOWER_TINY.ctx)
        bad = False
    except ValueError:
        bad = True
    expect("позиция вне окна — честная ошибка", bad)


def check_ram() -> None:
    """Память: копия Башни по размерам сети; работники — по бюджету памяти."""
    cfg = TOWER_LIVE
    tw = Tower(64, cfg)
    one = tower_bytes(64, cfg)
    actual = 4 * sum(len(v) + len(tw.g[n]) for n, v in tw.p.items())
    expect("память копии Башни: формула = веса + моменты + градиенты", abs(one - actual) <= actual // 100,
           "%d и %d байт" % (one, actual))
    expect("бюджет меньше двух копий — один работник", workers_for_ram(7, 64, cfg, budget=one + 1) == 1)
    expect("бюджет на четыре копии — три работника (одна копия — главная)", workers_for_ram(7, 64, cfg, budget=one * 4 + 1) == 3)
    expect("большой бюджет — сколько ядер, столько и работников", workers_for_ram(7, 64, cfg, budget=one * 40) == 7)
    ram = total_ram()
    expect("память ПК определена", ram > 0, "%.1f ГБ" % (ram / 1e9))
    big = TowerConfig(d=512, dff=2048, layers=8, heads=32)
    expect("d512×8 при 8000 строк — три работника в бюджете 2,5 ГБ", workers_for_ram(7, 8000, big, budget=2_500_000_000) == 3,
           "%d" % workers_for_ram(7, 8000, big, budget=2_500_000_000))


def run_all() -> None:
    for one in (check_equal, check_speed, check_seam, check_ram):
        print("—", one.__doc__.split(":")[0])
        one()


if __name__ == "__main__":
    run_all()
    print("ЭТАП 511: проверок %d, ошибок %d, %.1f с" % (TOTAL, len(FAILED), time.time() - T0))
    sys.exit(1 if FAILED else 0)
