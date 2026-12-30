# -*- coding: utf-8 -*-
"""Замер ГЛУБОКОГО ПОТОКА (этап 498): честный протокол Потока — как у Внимания (bench495).

Корпус — документация проекта; учёба на первых N токенах ОКНАМИ по ctx токенов (все позиции
окна учатся одним шагом), экзамен на следующих 600 токенах замороженного текста
(scripts/exam_holdout.txt): для каждой позиции — окно из ctx предыдущих токенов, потеря
последней позиции по ПОЛНОМУ словарю (6000 слов + «редкое»). Рядом — частотная база.
Сравнивать с bench495_attn.py / bench494_motor.py (тот же экзамен, та же перплексия).

Запуск: python3 scripts/bench498_tower.py [--d 128] [--layers 4] [--heads 8] [--dff 512]
           [--ctx 128] [--lr 0.001] [--sizes 20000,60000] [--held 600] [--seed 0]
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys
import time
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.stream.config import DEFAULT  # noqa: E402
from agi.stream.transformer import Tower  # noqa: E402
from agi.stream.transformer.config import TowerConfig  # noqa: E402
from agi.stream.tokens import Vocab  # noqa: E402

RARE = DEFAULT.vocab_max


def rows_of(ids: list) -> array:
    return array("q", [i if i < RARE else RARE for i in ids])


def run(words: list, n: int, held: int, cfg: TowerConfig, seed: int) -> tuple[float, float, float]:
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from bench_stream import corpus as _c, holdout as _h  # noqa: F401 — проверка импорта
    exam = _tokenize(_h())[:held]
    vocab = Vocab(DEFAULT)
    train_ids = vocab.encode(" ".join(words[:n]))
    vocab.count(train_ids)
    counts = [0] * (RARE + 1)
    for i in train_ids:
        counts[i if i < RARE else RARE] += 1
    total = sum(counts)
    priors = [math.log((c + 0.1) / (total + 0.1 * (RARE + 1))) for c in counts]
    tw = Tower(RARE + 1, cfg, priors, seed)
    seq = rows_of(train_ids)
    t0 = time.process_time()
    for s in range(cfg.ctx + 1, len(seq) + 1, cfg.ctx):     # окно: ctx входов + ctx целей (этап 499)
        tw.step(seq[s - cfg.ctx - 1:s])
    speed = len(seq) / (time.process_time() - t0)
    full = seq[-cfg.ctx:] + rows_of(vocab.encode(" ".join(exam)))
    loss = base = 0.0
    for pos in range(cfg.ctx, len(full)):
        tw.loss(full[pos - cfg.ctx:pos + 1])
        loss += tw.pos_loss[cfg.ctx - 1]
        base -= math.log((counts[full[pos]] + 0.1) / (total + 0.1 * (RARE + 1)))
    return math.exp(loss / held), math.exp(base / held), speed


def _tokenize(text: str) -> list:
    from agi.stream.tokens import tokenize
    return tokenize(text)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--d", type=int, default=128)
    ap.add_argument("--layers", type=int, default=4)
    ap.add_argument("--heads", type=int, default=8)
    ap.add_argument("--dff", type=int, default=512)
    ap.add_argument("--ctx", type=int, default=128)
    ap.add_argument("--lr", type=float, default=0.001)
    ap.add_argument("--sizes", default="20000,60000")
    ap.add_argument("--held", type=int, default=600)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--decay", type=float, default=0.0)      # весовой распад AdamW (этап 499)
    ap.add_argument("--cycle", type=int, default=0)          # шагов в круге спуска (0 — постоянный шаг)
    args = ap.parse_args()
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from bench_stream import corpus
    cfg = TowerConfig(d=args.d, layers=args.layers, heads=args.heads, dff=args.dff, ctx=args.ctx, lr=args.lr,
                      decay=args.decay, cycle=args.cycle)
    words = _tokenize(corpus())
    print("ГЛУБОКИЙ ПОТОК d=%d слоёв=%d голов=%d dff=%d окно=%d lr=%g; корпус %d токенов" % (
        args.d, args.layers, args.heads, args.dff, args.ctx, args.lr, len(words)), flush=True)
    for n in [int(s) for s in args.sizes.split(",")]:
        ppl, base, speed = run(words, n, args.held, cfg, args.seed)
        print("учёба %8d т: БАШНЯ %7.1f  частотная база %7.1f  (%.2f базы)  скорость %6.0f т/с" % (
            n, ppl, base, ppl / base, speed), flush=True)


if __name__ == "__main__":
    main()
