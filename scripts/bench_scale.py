# -*- coding: utf-8 -*-
"""Масштабный замер Потока: честная мерка (продолжение потока) на ОГРОМНОМ опыте.

Зачем (этап 486): прежняя Кора училась сотнями токенов в секунду, и мера
жила в мире 2–60 тыс. токенов, где рукописные признаки всегда побеждают
обучение. Кора-2 (упакованные векторы) делает тысячи токенов в секунду —
впервые можно спросить: а что происходит с моделью при 0,3–1 млн токенов?
Протокол тот же, что в bench_stream (учёба = N токенов до начала, экзамен =
продолжение, словарь и частоты только по опыту). Кора учится ЖИВЫМ путём
(softmax по кандидатам счёта и весов ∪ «остальное», как в программе) и
лабораторным (сэмплированный softmax); печатаются обе перплексии и скорость.
Этап 489: дополнительно «кора-свои» — потеря по СОБСТВЕННЫМ словам модели (топ по
выходным векторам всего словаря) и доля целей, покрытых этим топом.

Запуск: python scripts/bench_scale.py [--sizes 300000,1000000] [--origins 1]
                                      [--held 600] [--d 64] [--lr 0.3] [--no-sample]
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bench_stream import (classes_of, corpus, count_losses, origins_of, ppl,  # noqa: E402
                          unigram_losses, vocab_from, weight_losses)
from agi.stream.config import DEFAULT  # noqa: E402
from agi.stream.features import featurize  # noqa: E402
from agi.stream.neuro import Neuro  # noqa: E402
from agi.stream.neuro import learn as neuro_learn  # noqa: E402
from agi.stream.neuro import learn_cands, losses, losses_cands, losses_own  # noqa: E402
from agi.stream.neuro.net import SPAN  # noqa: E402
from agi.stream.neuromix import _cap  # noqa: E402
from agi.stream.tokens import tokenize  # noqa: E402
from agi.stream.weights import Weights  # noqa: E402


def proposer(counter, weights, vocab, classes, limit):
    """Живой предлагатель кандидатов: продолжения счёта + сильные клетки весов + частые слова."""
    def propose(ctx, _target):
        heads = [sym for sym, _ in counter.heads(counter.hashes(ctx[-DEFAULT.order:]), limit=16)]
        cands, _ = weights.candidates(featurize(ctx, vocab, classes), vocab)
        top = vocab.top(16)
        return _cap(heads + cands + top, limit, top[:8])
    return propose


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", default="300000,1000000")
    parser.add_argument("--origins", type=int, default=1)
    parser.add_argument("--held", type=int, default=600)
    parser.add_argument("--d", type=int, default=DEFAULT.neuro.d)
    parser.add_argument("--lr", type=float, default=DEFAULT.neuro.lr)
    parser.add_argument("--no-sample", action="store_true", help="без лабораторного пути")
    args = parser.parse_args()
    sizes = [int(s) for s in args.sizes.split(",")]
    words = tokenize(corpus())
    starts = origins_of(len(words), max(sizes), args.held, args.origins)
    print("токенов {}, начал {}, экзамен {}, d {}, lr {}".format(len(words), len(starts), args.held, args.d, args.lr))
    print("{:<9}{:>9}{:>9}{:>9}{:>12}{:>11}{:>9}{:>11}{:>11}{:>11}{:>8}".format(
        "опыт", "частота", "счёт", "веса", "кора-живая", "трое-жив.", "т/с жив", "кора-лабор.", "кора-свои", "трое-свои", "покрыт"))
    for start in starts:
        for size in sizes:
            vocab, train, held = vocab_from(DEFAULT, words[start - size:start], words[start:start + args.held])
            marks = []
            def mark(name):
                marks.append("{} {:.0f}s".format(name, time.monotonic() - clock[0]))
                clock[0] = time.monotonic()
            clock = [time.monotonic()]
            base = unigram_losses(vocab, held)
            count = count_losses(train, held, DEFAULT.order, DEFAULT.alpha)
            weights = weight_losses(train, held, vocab, DEFAULT, 1)
            mark("счёт+веса")
            counter, classes = classes_of(train, vocab, DEFAULT)
            model = Weights(DEFAULT.w_lr, DEFAULT.w_cands)
            model.learn(train, vocab, classes)
            mark("учитель")
            propose = proposer(counter, model, vocab, classes, DEFAULT.neuro.cands)
            net = Neuro(args.d, args.lr, DEFAULT.neuro.dev_max, rows=DEFAULT.neuro.rows, drop=DEFAULT.neuro.drop,
                        memory=DEFAULT.neuro.memory, keep=DEFAULT.neuro.keep)   # память состояния — как в живой модели (этап 493)
            began = time.monotonic()
            learn_cands(net, train, vocab, train[-SPAN:], propose, classes=classes)
            spent = time.monotonic() - began
            mark("кора-живая ({:.0f} т/с)".format(size / spent))
            live = losses_cands(net, held, vocab, train[-SPAN:], propose, classes)
            three = [-math.log((math.exp(-a) + math.exp(-b) + math.exp(-c)) / 3 + 1e-300)
                     for a, b, c in zip(count, weights, live)]
            hits = []
            own = losses_own(net, held, vocab, train[-SPAN:], classes, DEFAULT.neuro.cands, hits)   # этап 489: свои слова
            three_own = [-math.log((math.exp(-a) + math.exp(-b) + math.exp(-c)) / 3 + 1e-300)
                         for a, b, c in zip(count, weights, own)]
            lab, speed_lab = 0.0, 0.0
            if not args.no_sample:
                twin = Neuro(args.d, args.lr, DEFAULT.neuro.dev_max, rows=DEFAULT.neuro.rows, drop=DEFAULT.neuro.drop,
                             memory=DEFAULT.neuro.memory, keep=DEFAULT.neuro.keep)
                began = time.monotonic()
                neuro_learn(twin, train, vocab, count=DEFAULT.neuro.negatives, classes=classes)
                speed_lab = size / (time.monotonic() - began)
                lab = ppl(losses(twin, held, vocab, train[-SPAN:], classes))
            mark("кора-лабораторная")
            print("  фазы:", ", ".join(marks), flush=True)
            print("{:<9}{:>9.0f}{:>9.0f}{:>9.0f}{:>12.0f}{:>11.0f}{:>9.0f}{:>11.0f}{:>11.0f}{:>11.0f}{:>8.0%}".format(
                size, ppl(base), ppl(count), ppl(weights), ppl(live), ppl(three), size / spent, lab,
                ppl(own), ppl(three_own), sum(hits) / max(1, len(hits))), flush=True)


if __name__ == "__main__":
    main()
