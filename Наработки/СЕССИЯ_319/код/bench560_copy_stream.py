# -*- coding: utf-8 -*-
"""ЗАМЕР 560 — приучается ли кора копировать новое из контекста в живом потоке без уроков.

Диета как в статье: эпизод «факт, вопрос, ответ» о новом предмете, затем десять обычных
предложений; 300 разных предметов (запомнить нельзя). Сон — тем же выбором, что живой ум.
Два режима: копирующее повторение (COPY_SHARE = 0,5) и повтор по порядку (0). Мера после
каждой порции — доля верных копий новых предметов из заземления (speak), 5 предметов.

Запуск: python3 scripts/bench560_copy.py [--steps 40000] [--ctx 32] [--share 0.5,0]
"""
from __future__ import annotations

import os
import random
import sys
import time

sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import agi.mind.deep as deep_module  # noqa: E402
from agi.mind.deep import Deep  # noqa: E402
from agi.mind.lexicon import Lexicon  # noqa: E402
from agi.stream.transformer.config import TowerConfig  # noqa: E402
from stage560_check import EPISODES, copies, feed, syllables  # noqa: E402


def run(share, steps, ctx, seed):
    saved = deep_module.COPY_SHARE
    deep_module.COPY_SHARE = share
    try:
        cfg = TowerConfig(d=64, dff=128, layers=2, heads=4, ctx=ctx, warmup=20)
        rng = random.Random(seed)
        subjects, objects = syllables(rng, 300), syllables(rng, 10)
        fresh = syllables(random.Random(560), 5, subjects + objects)
        deep = Deep(Lexicon(), cfg)
        began, out = time.monotonic(), []
        while deep.steps < steps:
            feed(deep, rng, subjects, objects, EPISODES)
            while not deep.done():
                deep.learn(5.0)
            out.append((deep.steps, copies(deep, fresh, objects, rng)))
        return out, time.monotonic() - began, deep.loss
    finally:
        deep_module.COPY_SHARE = saved


def main() -> None:
    steps = next((int(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("--steps")), 40000)
    ctx = next((int(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("--ctx")), 32)
    shares = [float(x) for x in next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--share")), "0.5,0").split(",")]
    for share in shares:
        out, took, loss = run(share, steps, ctx, 5601)
        print("доля копирующего повторения {:.1f}: {} — шагов {}, {:.0f} с, потеря {:.2f}".format(
            share, " ".join("{}:{}".format(s, c) for s, c in out), out[-1][0], took, loss), flush=True)


if __name__ == "__main__":
    main()
