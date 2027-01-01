# -*- coding: utf-8 -*-
"""Замер 557: разреженная Башня (смесь экспертов) против плотной на РАВНОЕ ВРЕМЯ.

Вопрос: даёт ли смесь экспертов больше ума за те же минуты на одном ядре?
Плотная Башня дорожает линейно по весам (d512×8 в 13 раз медленнее d128×4),
смесь даёт весам иную цену: K экспертов, каждый токен — через двоих. Замер
честный: один текст (исходники стандартной библиотеки Python), один порядок
окон, одно время на каждую модель, одна мера — потеря на ОТЛОЖЕННЫХ файлах,
которые модели не видели (меньше — лучше). Обучение с нуля, без предобучения.

Запуск (из корня репозитория):
  python3 scripts/bench557_moe.py                      # dense, k8, k16 — по 120 с каждая
  python3 scripts/bench557_moe.py --seconds 300 --arms dense,k16
  python3 scripts/bench557_moe.py --steps 1500         # равные шаги вместо равного времени
Кирпичик: вход — аргументы командной строки; выход — таблица мер на экране.
"""
from __future__ import annotations

import argparse
import glob
import math
import os
import re
import sys
import time
from array import array

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.stream.transformer.config import TOWER_LIVE, TOWER_MID, TOWER_SPARSE, TowerConfig  # noqa: E402
from agi.stream.transformer.model import Tower  # noqa: E402

WORD = re.compile(r"[A-Za-z_]+|\d+|[^\sA-Za-z_]")
ARMS = {"dense": TOWER_LIVE, "k8": TOWER_LIVE._replace(experts=8), "k16": TOWER_SPARSE,
        "k32": TOWER_LIVE._replace(experts=32), "d256": TOWER_MID}


def corpus(vocab: int, cap: int) -> tuple[list[int], dict, list[list[int]]]:
    """Исходники стандартной библиотеки -> (поток номеров для учёбы, словарь, окна отложенных файлов).
    Последние 10 % файлов (по порядку имён) — отложенные: в поток учёбы не входят."""
    root = os.path.dirname(os.__file__)
    files = sorted(f for f in glob.glob(os.path.join(root, "*.py")) if not f.endswith("__init__.py"))
    cut = len(files) - max(1, len(files) // 10)
    counts: dict[str, int] = {}
    texts = []
    for path in files[:cut]:
        with open(path, encoding="utf-8", errors="ignore") as h:
            words = [w.lower() for w in WORD.findall(h.read())]
        texts.append(words)
        for w in set(words):
            counts[w] = counts.get(w, 0) + 1
    top = sorted(counts, key=lambda w: (-counts[w], w))[:vocab - 1]
    ids = {w: i + 1 for i, w in enumerate(top)}                     # 0 — редкое слово
    stream: list[int] = []
    for words in texts:
        stream.extend(ids.get(w, 0) for w in words)
        if len(stream) >= cap:
            break
    held = []
    for path in files[cut:]:
        with open(path, encoding="utf-8", errors="ignore") as h:
            seq = [ids.get(w.lower(), 0) for w in WORD.findall(h.read())]
        if len(seq) > TOWER_LIVE.ctx:
            held.append(seq)
    return stream[:cap], ids, held


def priors(stream: list[int], rows: int) -> list[float]:
    """Логарифмы частот строк — старт «угадыванием по частоте» (как у живой Башни)."""
    n = [0] * rows
    for i in stream:
        n[i] += 1
    return [math.log((c + 1) / (len(stream) + rows)) for c in n]


def windows(seq: list[int], ctx: int, start: int = 0) -> list[array]:
    return [array("q", seq[i:i + ctx + 1]) for i in range(start, len(seq) - ctx, ctx)]


def run(name: str, cfg: TowerConfig, stream: list[int], held: list[list[int]], seconds: float, steps: int) -> dict:
    ctx = cfg.ctx
    rows = 1 + max(stream)
    tw = Tower(rows, cfg, priors(stream, rows), seed=0)
    train = windows(stream, ctx)
    test = [w for seq in held for w in windows(seq, ctx, start=len(seq) // 3)][:48]
    params = sum(len(v) // 3 for v in tw.p.values())
    t0, k, run_loss, best_test = time.time(), 0, [], None
    while (time.time() - t0 < seconds) if steps <= 0 else (k < steps):
        w = train[k % len(train)]
        run_loss.append(tw.step(w))
        k += 1
        if k % 100 == 0:
            best_test = sum(tw.loss(w) for w in test) / len(test)
    spent = time.time() - t0
    test_loss = sum(tw.loss(w) for w in test) / len(test)
    shares = [s for s in tw._moe[0]["share"]] if cfg.experts > 1 else []
    top = max(shares) / sum(shares) if shares else 0.0
    return {"модель": name, "весов": params / 1e6, "шагов": k, "токенов": k * ctx / 1e3,
            "токенов/с": k * ctx / spent, "учеба": sum(run_loss[-20:]) / min(20, len(run_loss)),
            "отложено": test_loss, "перекос": top}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arms", default="dense,k8,k16")
    ap.add_argument("--seconds", type=float, default=120.0)
    ap.add_argument("--steps", type=int, default=0, help="> 0 — равные шаги вместо равного времени")
    ap.add_argument("--vocab", type=int, default=4096)
    ap.add_argument("--tokens", type=int, default=3_000_000)
    a = ap.parse_args()
    t0 = time.time()
    stream, _, held = corpus(a.vocab, a.tokens)
    print(f"текст: {len(stream) / 1e3:.0f} тыс. токенов учёбы, отложенных файлов {len(held)}; словарь {a.vocab}; загрузка {time.time() - t0:.1f} с")
    print(f"режим: {'равные шаги ' + str(a.steps) if a.steps else 'равное время %.0f с' % a.seconds}; ядро: {'машинный код' if not Tower(4, TOWER_LIVE._replace(d=16, dff=32, layers=1, heads=2, ctx=16)).errors else 'Python'}")
    print()
    print("| модель | весов, млн | шагов | токенов, тыс | токенов/с | потеря учёбы | потеря отложенно | перекос экспертов |")
    print("|---|---|---|---|---|---|---|---|")
    for name in a.arms.split(","):
        r = run(name, ARMS[name], stream, held, a.seconds, a.steps)
        print(f"| {r['модель']} | {r['весов']:.2f} | {r['шагов']} | {r['токенов']:.0f} | {r['токенов/с']:.0f} | "
              f"{r['учеба']:.3f} | {r['отложено']:.3f} | {r['перекос']:.0%} |", flush=True)


if __name__ == "__main__":
    main()
