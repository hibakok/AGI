# -*- coding: utf-8 -*-
"""Честный замер Коры (нейронный взгляд) против весов — протокол bench_stream.

Учёба = N токенов до начала, экзамен = продолжение; словарь и частоты
только по тексту учёбы. Печатаются перплексии (меньше — лучше) и скорость
учёбы. Запуск: python scripts/bench_neuro.py [--sizes 10000,60000]
  [--origins 3] [--held 600] [--epochs 1] [--d 32] [--h 32] [--span 3]
  [--negs 32] [--lr 0.1] [--no-weights]
"""
from __future__ import annotations

import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bench_stream import corpus, origins_of, ppl, unigram_losses, vocab_from, weight_losses  # noqa: E402
from agi.stream.config import DEFAULT  # noqa: E402
from agi.stream.neuro import Neuro, learn, losses  # noqa: E402
from agi.stream.tokens import tokenize  # noqa: E402


def neuro_losses(train, held, vocab, args, epochs):
    """Кора: эпохи по train, потеря на held; -> (потери после 1-й эпохи, после всех, токенов/с)."""
    net = Neuro(args.d, args.h, args.span, args.lr)
    began = time.monotonic()
    online = learn(net, train, vocab, count=args.negs) / len(train)
    first = losses(net, held, vocab, train[-args.span:])
    print("  онлайн-потеря {:.3f} (перплексия {:.0f})".format(online, pow(2.718281828, online)))
    for _ in range(epochs - 1):
        learn(net, train, vocab, count=args.negs)
    spent = time.monotonic() - began
    last = losses(net, held, vocab, train[-args.span:]) if epochs > 1 else first
    return first, last, epochs * len(train) / spent if spent else 0.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", default="10000,60000")
    parser.add_argument("--origins", type=int, default=3)
    parser.add_argument("--held", type=int, default=600)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--d", type=int, default=32)
    parser.add_argument("--h", type=int, default=32)
    parser.add_argument("--span", type=int, default=3)
    parser.add_argument("--negs", type=int, default=32)
    parser.add_argument("--lr", type=float, default=0.1)
    parser.add_argument("--no-weights", action="store_true")
    args = parser.parse_args()
    sizes = [int(s) for s in args.sizes.split(",")]
    words = tokenize(corpus())
    starts = origins_of(len(words), max(sizes), args.held, args.origins)
    print("d {} h {} span {} negs {} lr {} epochs {}".format(args.d, args.h, args.span, args.negs, args.lr, args.epochs))
    print("{:<8}{:>10}{:>10}{:>10}{:>14}{:>10}".format("опыт", "частота", "веса", "кора-1", "кора-эп." + str(args.epochs), "т/с"))
    for size in sizes:
        rows = {"base": [], "w": [], "n1": [], "ne": []}
        speed = 0.0
        for start in starts:
            vocab, train, held = vocab_from(DEFAULT, words[start - size:start], words[start:start + args.held])
            rows["base"].append(ppl(unigram_losses(vocab, held)))
            if not args.no_weights:
                rows["w"].append(ppl(weight_losses(train, held, vocab, DEFAULT, 1)))
            first, last, speed = neuro_losses(train, held, vocab, args, args.epochs)
            rows["n1"].append(ppl(first))
            rows["ne"].append(ppl(last))
        mean = lambda key: sum(rows[key]) / len(rows[key])  # noqa: E731
        w = "{:>10.1f}".format(mean("w")) if rows["w"] else "{:>10}".format("—")
        print("{:<8}{:>10.1f}{}{:>10.1f}{:>14.1f}{:>10.0f}".format(size, mean("base"), w, mean("n1"), mean("ne"), speed))


if __name__ == "__main__":
    main()
