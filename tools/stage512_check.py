# -*- coding: utf-8 -*-
"""Проверка этапа 512 — РОСТ БАШНИ (agi/stream/transformer/grow.py, config.tower_grow,
towermix._tower_grow/_tower_load): большая сеть, повторяющая поведение малой; живая
Башня растёт по отметкам жизни и не насыщается.

Быстрая (секунды). Что доказывает:
0. ТОЖДЕСТВО: после роста (без шума) новая Башня даёт те же вероятности, что прежняя, —
   ширина ×2 (головы ×2, смешка ×2), ширина ×4 со слоями 2 → 4, только новый слой.
1. ОБУЧЕННАЯ: выученная последовательность после роста порождается так же (строки и
   вероятности), выросшая Башня продолжает учиться.
2. ШУМ: с шумом копии голов перестают быть близнецами; без шума — близнецы.
3. НЕЛЬЗЯ: некратная ширина, меньше слоёв, другое окно — честная ошибка.
4. ХРАНЕНИЕ: grown-модель записывается и читается с наклонами ALiBi.
5. ЖИВОЙ ШОВ: отметка жизни — Башня растёт один раз, сохраняет выученное; grown-файл
   читается при новом старте.
Запуск: python3 tools/stage512_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import random
import sys
import tempfile
import time
from array import array
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.stream.config import TINY  # noqa: E402
from agi.stream.motor.attnref import slopes_of  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.tokens import END_ID  # noqa: E402
from agi.stream.transformer import Tower  # noqa: E402
from agi.stream.transformer import store as tstorage  # noqa: E402
from agi.stream.transformer.config import TOWER_TINY, TowerConfig  # noqa: E402
from agi.stream.transformer.grow import can_grow, grow  # noqa: E402
from agi.stream.transformer.speak import speak  # noqa: E402

FAILED = []
T0 = time.time()
TOTAL = 0
SMALL = TOWER_TINY._replace(warmup=1, wscale=0.2)                       # d16×2, головы 2, смешка 32, окно 16
WIDE2 = TowerConfig(d=32, dff=64, layers=2, heads=4, ctx=16, warmup=1, wscale=0.2)
WIDE4 = TowerConfig(d=64, dff=128, layers=4, heads=8, ctx=16, warmup=1, wscale=0.2)


def expect(name: str, cond: bool, detail: str = "") -> None:
    global TOTAL
    TOTAL += 1
    print("[%s] %s%s%s" % (" OK " if cond else "FAIL", name, " — " if detail else "", detail))
    if not cond:
        FAILED.append(name)


def born(rows: int, cfg: TowerConfig, seed: int) -> Tower:
    """Случайная Башня; последняя живая строка никогда не выигрывает."""
    tw = Tower(rows, cfg, [0.0] * rows, seed)
    tw.p["U"][(rows - 4 - 1) * (cfg.d + 4) + cfg.d] = -1e30
    return tw


def probs(tw: Tower, windows: list) -> list:
    return [tw.probs_last(w) for w in windows]


def gap(a: list, b: list) -> float:
    return max(abs(x - y) for u, v in zip(a, b) for x, y in zip(u, v))


def check_identity() -> None:
    """Тождество: новая сеть повторяет прежнюю (без шума)."""
    rng = random.Random(512)
    tw = born(40, SMALL, 1)
    windows = [array("q", [rng.randrange(36) for _ in range(n)]) for n in (1, 5, 16)]
    before = probs(tw, windows)
    for name, cfg in (("ширина ×2, головы ×2, смешка ×2", WIDE2), ("ширина ×4, слои 2 → 4", WIDE4)):
        big = grow(tw, cfg, noise=0.0)
        worst = gap(before, probs(big, windows))
        expect("рост (%s): те же вероятности на окнах 1/5/16" % name, worst <= 1e-4,
               "макс. разница %.2g" % worst)
        expect("рост (%s): счётчик шагов и строки словаря сохранены" % name, big.t == tw.t and big.rows == tw.rows)
    mid = grow(tw, WIDE2, noise=0.0)
    deeper = grow(mid, WIDE2._replace(layers=3), noise=0.0)
    worst = gap(probs(mid, windows), probs(deeper, windows))
    expect("только новый слой (тождественный блок) — те же вероятности", worst <= 1e-4, "макс. разница %.2g" % worst)
    expect("наклоны ALiBi повторены с прежних голов (копии голов смотрят на те же дальности)",
           tuple(deeper.cfg.slopes) == tuple(slopes_of(2)) * 2 and tuple(grow(tw, WIDE4, noise=0.0).cfg.slopes) == tuple(slopes_of(2)) * 4)


def check_learned() -> None:
    """Обученная: выученное после роста порождается так же; рост продолжает учиться."""
    tw = Tower(20, SMALL, [0.0] * 20, 3)
    seq = array("q", [7, 8, 9, END_ID] * 4)
    for _ in range(200):
        tw.step(seq)
    rows, probs0, ended = speak(tw, array("q", [7]), 6, END_ID)
    expect("до роста: выученное порождается до конца", list(rows) == [8, 9, END_ID] and ended, str(list(rows)))
    for noise, tol in ((0.0, 1e-3), (1e-3, 0.03)):
        big = grow(tw, WIDE2, seed=1, noise=noise)
        rows2, probs2, ended2 = speak(big, array("q", [7]), 6, END_ID)
        same = list(rows2) == list(rows) and ended2 == ended and all(abs(a - b) <= tol for a, b in zip(probs0, probs2))
        expect("после роста (шум %g): те же строки, вероятности в пределах %g" % (noise, tol), same,
               "%s p=%s" % (list(rows2), ["%.2f" % p for p in probs2]))
    big = grow(tw, WIDE2, seed=1)
    first = big.loss(seq)
    for _ in range(30):
        big.step(seq)
    expect("выросшая Башня продолжает учиться (потеря падает за 30 шагов)", big.loss(seq) < first,
           "%.3f → %.3f" % (first, big.loss(seq)))


def check_noise() -> None:
    """Шум: копии голов перестают быть близнецами; без шума — близнецы."""
    tw = born(40, SMALL, 1)
    loud, quiet = grow(tw, WIDE2, seed=5, noise=1e-3), grow(tw, WIDE2, seed=5, noise=0.0)
    def twins(tw: Tower) -> bool:                      # верхняя и нижняя половины ВЕСОВ Wq (первые n из 3n чисел)
        w, n = tw.p["0.Wq"], len(tw.p["0.Wq"]) // 3
        return w[:n // 2] == w[n // 2:n]
    expect("с шумом половины Wq различаются (симметрия копий разбита)", not twins(loud))
    expect("без шума копии — близнецы", twins(quiet))
    windows = [array("q", [1, 2, 3, 9]), array("q", [5, 4, 3, 2, 1, 0, 7, 8])]
    expect("с шумом поведение — в пределах допуска (вероятности ±0,03)", gap(probs(tw, windows), probs(loud, windows)) <= 0.03,
           "макс. разница %.3f" % gap(probs(tw, windows), probs(loud, windows)))


def check_refuse() -> None:
    """Нельзя: некратная ширина, меньше слоёв, другое окно."""
    tw = born(20, SMALL, 1)
    for cfg, name in ((WIDE2._replace(d=48), "ширина 48 при головах 4 — другая ширина головы"), (WIDE2._replace(layers=1), "меньше слоёв"),
                      (WIDE2._replace(ctx=32), "другое окно"), (WIDE2._replace(heads=8), "головы без кратной ширины")):
        try:
            grow(tw, cfg)
            refused = False
        except ValueError:
            refused = True
        expect("рост невозможен (%s) — честная ошибка" % name, refused and not can_grow(SMALL, cfg))
    expect("can_grow: кратные размеры — да", can_grow(SMALL, WIDE2) and can_grow(SMALL, WIDE4))


def check_store() -> None:
    """Хранение: grown-модель записывается и читается с наклонами."""
    big = grow(born(20, SMALL, 2), WIDE2, noise=0.0)
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "stream.tower")
        tstorage.save(big, path)
        back = tstorage.load(path)
    expect("grown-модель читается: форма, наклоны и веса те же",
           back.cfg.d == 32 and tuple(back.cfg.slopes) == tuple(big.cfg.slopes) and back.p["0.Wq"] == big.p["0.Wq"])


def check_live() -> None:
    """Живой шов: отметка жизни — Башня растёт один раз; grown-файл читается при новом старте."""
    cfg = TINY._replace(tower=SMALL, tower_grow=((1000, WIDE2),), tower_workers=0)
    with tempfile.TemporaryDirectory() as tmp:
        st = Stream(cfg, Path(tmp))
        expect("при рождении — малая Башня", st.tower.cfg.d == 16)
        st.ttokens = 999
        st._tower_grow()
        expect("до отметки — не растёт", st.tower.cfg.d == 16)
        st.ttokens = 1000
        st._tower_grow()
        expect("после отметки — выросла (d32), наклоны при ней", st.tower.cfg.d == 32 and bool(st.tower.cfg.slopes))
        st._tower_grow()
        expect("повторно не растёт", st.tower.cfg.d == 32)
        st.save()
        again = Stream(cfg, Path(tmp))
        expect("при новом старте grown-файл читается (d32), а не рождается заново", again.tower.cfg.d == 32)


def run_all() -> None:
    for one in (check_identity, check_learned, check_noise, check_refuse, check_store, check_live):
        print("—", one.__doc__.split(":")[0])
        one()
    return 1 if FAILED else 0


if __name__ == "__main__":
    run_all()
    print("ЭТАП 512: проверок %d, ошибок %d, %.1f с" % (TOTAL, len(FAILED), time.time() - T0))
    sys.exit(1 if FAILED else 0)
