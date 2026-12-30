# -*- coding: utf-8 -*-
"""Замер памяти состояния Коры (этап 493): есть ли выигрыш и какой глубины.

Протокол честной мерки (scripts/bench_stream.py): корпус — документация
проекта; для нескольких начал экзамена и размеров опыта учёба — N токенов ДО
начала, экзамен — H токенов ПОСЛЕ; словарь и частоты — только по учёбе.
Сравниваются Кора без памяти состояния (memory = 0) и с памятью (memory =
K) при равном опыте: потеря по ПОЛНОМУ словарю (честная мерка своих слов,
neuro.losses_full) и скорость учёбы. Запуск:
  python scripts/bench493_memory.py [--sizes 10000,60000] [--origins 3] [--held 400]
                                    [--memory 0,1,4] [--epochs 1] [--text путь]
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.stream.config import DEFAULT  # noqa: E402
from agi.stream.neuro import Neuro  # noqa: E402
from agi.stream.neuro.full import losses_full  # noqa: E402
from agi.stream.neuro.train import learn_cands  # noqa: E402
from agi.stream.tokens import Vocab, tokenize  # noqa: E402
from scripts.bench_stream import classes_of, corpus, origins_of, ppl, unigram_losses, vocab_from  # noqa: E402


def cortex(train: list, held: list, vocab: Vocab, cfg, memory: int, epochs: int, classes,
           keep: float = 0.0, lr: float = 0.0) -> tuple:
    """Кора заданной памяти: эпохи по train живым правилом (кандидаты ∪ свои слова), потеря на held по полному словарю.
    keep/lr > 0 — переопределяют стартовую диагональ R и шаг обучения (замеры этапа 493)."""
    neuro = cfg.neuro
    net = Neuro(neuro.d, lr or neuro.lr, neuro.dev_max, rows=neuro.rows, drop=neuro.drop, memory=memory,
                keep=keep or neuro.keep)
    top = vocab.top(8)
    propose = lambda ctx, target: top
    began = time.monotonic()
    batch = neuro.batch
    for _ in range(epochs):
        for start in range(0, len(train) - batch, batch):
            lead = train[max(0, start - net.span):start]
            learn_cands(net, train[start:start + batch], vocab, lead, propose, classes=classes, carry=bool(start))
    spent = time.monotonic() - began
    return losses_full(net, held, vocab, train[-net.span:], classes), epochs * len(train) / spent if spent else 0.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", default="10000,60000")
    parser.add_argument("--origins", type=int, default=3)
    parser.add_argument("--held", type=int, default=400)
    parser.add_argument("--memory", default="0,1,4")
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--text", default="", help="свой текст вместо документации (книга, статья)")
    parser.add_argument("--keep", type=float, default=0.0, help="стартовая диагональ R (0 — как в конфиге)")
    parser.add_argument("--lr", type=float, default=0.0, help="шаг обучения (0 — как в конфиге)")
    args = parser.parse_args()
    cfg = DEFAULT
    sizes = [int(s) for s in args.sizes.split(",")]
    depths = [int(m) for m in args.memory.split(",")]
    words = tokenize(open(args.text, encoding="utf-8").read() if args.text else corpus())
    starts = origins_of(len(words), max(sizes), args.held, args.origins)
    print("токенов {}, начал {}, экзамен {}, эпох {}, keep {}, lr {}".format(
        len(words), len(starts), args.held, args.epochs, args.keep or cfg.neuro.keep, args.lr or cfg.neuro.lr))
    print("{:<8}".format("опыт") + "".join("{:>18}".format("кора память %d" % m) for m in depths) + "{:>14}".format("частота"))
    for size in sizes:
        cells, base = [], []
        for start in starts:
            vocab, train, held = vocab_from(cfg, words[start - size:start], words[start:start + args.held])
            _counter, classes = classes_of(train, vocab, cfg)
            base.append(ppl(unigram_losses(vocab, held)))
            for memory in depths:
                losses, speed = cortex(train, held, vocab, cfg, memory, args.epochs, classes, args.keep, args.lr)
                cells.append((memory, ppl(losses), speed))
        row = "{:<8}".format(size)
        for memory in depths:
            same = [c for c in cells if c[0] == memory]
            row += "{:>12.1f} {:>5.0f}т/с".format(sum(c[1] for c in same) / len(same), sum(c[2] for c in same) / len(same))
        print(row + "{:>14.1f}".format(sum(base) / len(base)))


if __name__ == "__main__":
    main()
