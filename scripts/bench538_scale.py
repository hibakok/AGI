# -*- coding: utf-8 -*-
"""Проба масштаба для глубины ума: хватает ли Башне опыта, чтобы обогнать счёт (этап 538).

Зачем: на документации репозитория (27 тыс. предметов) глубина остаётся на 0 % топ-1 —
слишком мало опыта. Здесь корпус крупнее — исходники стандартной библиотеки Python
(английский язык и код; сотни тысяч предметов). Слышит поток только глубина и счёт
(без векторов и связей — они дороже шага глубины и для этой пробы не нужны).

Вход: --items сколько предметов опыта (по умолчанию 300000), --seconds бюджет учёбы
глубины на каждый размер, --sizes список размеров (предметов).
Выход: для каждого размера — топ-1/топ-3 глубины, счёта и частоты на отложенном
хвосте корпуса (5000 предметов, не учится), скорость подачи и учёбы.
Запуск: python3 scripts/bench538_scale.py [--sizes 50000,150000,400000] [--seconds 60]
"""
from __future__ import annotations

import argparse
import glob
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.mind import text  # noqa: E402
from agi.mind.associate import Associator  # noqa: E402
from agi.mind.deep import Deep  # noqa: E402
from agi.mind.lexicon import Lexicon  # noqa: E402


def stdlib_items(cap: int):
    """Предметы исходников стандартной библиотеки (по алфавиту путей) — до cap предметов."""
    base = os.path.dirname(os.__file__)
    ids = []
    lex = Lexicon()
    for path in sorted(glob.glob(os.path.join(base, "*.py"))):
        with open(path, encoding="utf-8", errors="ignore") as handle:
            for item, _ in text.tokens(handle.read()):
                ids.append(lex.id(item))
                if len(ids) >= cap:
                    return lex, ids
    return lex, ids


def feed_deep(deep: Deep, ids) -> None:
    for number in ids:
        deep.push(number)


def measure(lex, deep: Deep, assoc: Associator, held, top: int = 3) -> dict:
    """Топ-1/топ-3 глубины, счёта и частоты на отложенных предметах (без учёбы)."""
    hit = {"deep": [0, 0], "count": [0, 0], "freq": [0, 0]}
    total = 0
    history: list = []
    for number in held:
        top_d = deep.forecast(deep.tail(deep.cfg.ctx), top)
        top_c = assoc.predict(history, (), top)
        top_f = assoc.predict([], (), top)
        hit["deep"][0] += bool(top_d) and top_d[0][0] == number
        hit["deep"][1] += any(i == number for i, _ in top_d)
        hit["count"][0] += bool(top_c) and top_c[0][0] == number
        hit["count"][1] += any(i == number for i, _ in top_c)
        hit["freq"][0] += bool(top_f) and top_f[0][0] == number
        hit["freq"][1] += any(i == number for i, _ in top_f)
        history = (history + [number])[-3:]
        deep.note(number)
        total += 1
    n = max(1, total)
    return {k: (v[0] / n, v[1] / n) for k, v in hit.items()}


def run(lex, ids, held, size: int, seconds: float) -> None:
    assoc = Associator(3)
    deep = Deep(lex, counts=lambda: assoc.rows.get(assoc.uni, {}))
    start = time.perf_counter()
    history = []
    for number in ids[:size]:
        history.append(number)
        assoc.learn(history[:-1], number)
        deep.push(number)
    fed = time.perf_counter() - start
    start = time.perf_counter()
    steps = deep.learn(seconds)
    trained = time.perf_counter() - start
    r = measure(lex, deep, assoc, held)
    print("предметов {:>7} | глубина: шагов {:>5} ({:>7} предметов, {:>4.0f} п/с) | счёт {} | глубина {} | частота {}".format(
        size, steps, steps * deep.cfg.ctx, steps * deep.cfg.ctx / max(1e-9, trained),
        "{:.1%}/{:.1%}".format(*r["count"]), "{:.1%}/{:.1%}".format(*r["deep"]), "{:.1%}/{:.1%}".format(*r["freq"])), flush=True)
    print("   подача: {:.0f} п/с; словарь {} строк; словарь ума {}".format(size / max(1e-9, fed), deep.rows, len(lex)))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", default="50000,150000,400000")
    parser.add_argument("--seconds", type=float, default=60.0)
    parser.add_argument("--held", type=int, default=5000)
    args = parser.parse_args()
    cap = max(int(s) for s in args.sizes.split(",")) + args.held
    lex, ids = stdlib_items(cap)
    if len(ids) < cap:
        print("корпус меньше заказанного: {} предметов".format(len(ids)))
    cut = len(ids) - args.held
    for size in [int(s) for s in args.sizes.split(",")]:
        run(lex, ids, ids[cut:], min(size, cut), args.seconds)


if __name__ == "__main__":
    main()
