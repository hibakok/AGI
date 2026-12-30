# -*- coding: utf-8 -*-
"""Лаборатория классов смысла (этап 487, фронт «Каркас»): честное сравнение.

Вопрос: делают ли классы смысла (agi/stream/meaning.py) ВЕСА и КОРУ точнее,
чем прежние LSH-подписи (classes.py)? Протокол тот же, что у scripts/
bench_stream.py: учёба на N токенах документации, экзамен на продолжении
(несколько начал), частоты только по опыту. Перплексия — меньше, лучше.

Дополнительно: время пересчёта, соседи по смыслу для нескольких слов и
доля слов экзамена, попавших в кандидаты продолжения.

Запуск: python scripts/bench487_meaning.py [--sizes 10000,60000] [--origins 3]
         [--kora] [--dims 64] [--clusters 128] [--second 0.5] [--words модель,этап]
"""
from __future__ import annotations

import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.stream import meaning as M  # noqa: E402
from agi.stream.classes import Classes  # noqa: E402
from agi.stream.config import DEFAULT  # noqa: E402
from agi.stream.counter import Counter  # noqa: E402
from agi.stream.tokens import tokenize  # noqa: E402
from agi.stream.weights import Weights  # noqa: E402
from bench_stream import corpus, origins_of, ppl, unigram_losses, vocab_from  # noqa: E402


def weights_ppl(train: list, held: list, vocab, cfg, classes) -> float:
    """Веса с данным поставщиком классов: один проход, потеря на продолжении."""
    weights = Weights(cfg.w_lr, cfg.w_cands)
    weights.learn(train, vocab, classes)
    return ppl(weights.losses(held, vocab, classes, train[-32:]))


def kora_ppl(train: list, held: list, vocab, cfg, classes) -> float:
    """Кора-2 с данным поставщиком классов (только с --kora: минуты)."""
    from agi.stream.neuro import Neuro
    from agi.stream.neuro import learn as neuro_learn
    from agi.stream.neuro import losses as neuro_losses
    n = cfg.neuro
    net = Neuro(n.d, n.lr, n.dev_max, rows=n.rows, drop=n.drop, memory=n.memory, keep=n.keep)
    neuro_learn(net, train, vocab, count=n.negatives, classes=classes)
    return ppl(neuro_losses(net, held, vocab, train[-net.span:], classes))


def coverage(weights: Weights, train: list, held: list, vocab, classes) -> float:
    """Доля слов экзамена, которые есть в кандидатах весов (без принуждения)."""
    from agi.stream.features import HEAD_SCAN, featurize
    stream = train + held
    hit = 0
    for at in range(len(train), len(stream)):
        ctx = stream[max(0, at - HEAD_SCAN):at]
        _c, cset = weights.candidates(featurize(ctx, vocab, classes), vocab)
        hit += stream[at] in cset
    return hit / max(1, len(held))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", default="10000,60000")
    parser.add_argument("--origins", type=int, default=3)
    parser.add_argument("--held", type=int, default=600)
    parser.add_argument("--kora", action="store_true")
    parser.add_argument("--dims", type=int, default=M.DIMS)
    parser.add_argument("--clusters", type=int, default=M.CLUSTERS)
    parser.add_argument("--second", type=float, default=M.SECOND)
    parser.add_argument("--words", default="модель,этап,поток,ответ")
    args = parser.parse_args()
    M.SECOND = args.second
    words = tokenize(corpus())
    cfg = DEFAULT
    print("токенов %d, начал %d, экзамен %d; dims %d, классов %d, второй порядок %.2f"
          % (len(words), args.origins, args.held, args.dims, args.clusters, args.second))
    sizes = [int(s) for s in args.sizes.split(",")]
    for size in sizes:
        rows = {}
        for origin in origins_of(len(words), size, args.held, args.origins):
            train_words = words[origin - size:origin]
            held_words = words[origin:origin + args.held]
            vocab, train, held = vocab_from(cfg, train_words, held_words)
            counter = Counter(cfg.order, cfg.alpha)
            counter.learn(train)
            lsh = Classes(cfg.w_bits)
            lsh.rebuild(vocab, counter)
            meaning = M.Meaning(args.clusters, args.dims)
            began = time.monotonic()
            meaning.rebuild(vocab, counter, train)
            spent = time.monotonic() - began
            base = ppl(unigram_losses(vocab, held))
            wl = weights_ppl(train, held, vocab, cfg, lsh)
            wm = weights_ppl(train, held, vocab, cfg, meaning)
            wmodel = Weights(cfg.w_lr, cfg.w_cands)
            wmodel.learn(train, vocab, meaning)
            cov = coverage(wmodel, train, held, vocab, meaning)
            row = rows.setdefault("x", [0.0] * 7)
            for i, v in enumerate((base, wl, wm, cov, spent, float(meaning.kinds), float(meaning.words()))):
                row[i] += v / args.origins
            if size == sizes[-1] and origin == origins_of(len(words), size, args.held, args.origins)[0]:
                ids = {vocab.word_of(w): w for w in vocab.counts() if vocab.word_of(w)}
                for probe in args.words.split(","):
                    if probe in ids:
                        near = meaning.near(ids[probe], 5)
                        print("  %s -> %s" % (probe, ", ".join(
                            "%s(%.2f)" % (vocab.word_of(i), s) for i, s in near)))
        base, wl, wm, cov, spent, kinds, nwords = rows["x"]
        print("опыт %6d: частота %5.1f | веса+LSH %5.1f | веса+смысл %5.1f | кандидаты покрывают %.0f%% "
              "| пересчёт %.2fs, слов %d, классов %d" % (size, base, wl, wm, cov * 100, spent, nwords, kinds))
        if args.kora:
            kl = km = 0.0
            for origin in origins_of(len(words), size, args.held, args.origins):
                vocab, train, held = vocab_from(cfg, words[origin - size:origin], words[origin:origin + args.held])
                counter = Counter(cfg.order, cfg.alpha)
                counter.learn(train)
                lsh = Classes(cfg.w_bits)
                lsh.rebuild(vocab, counter)
                meaning = M.Meaning(args.clusters, args.dims)
                meaning.rebuild(vocab, counter, train)
                kl += kora_ppl(train, held, vocab, cfg, lsh) / args.origins
                km += kora_ppl(train, held, vocab, cfg, meaning) / args.origins
            print("           кора+LSH %.1f | кора+смысл %.1f" % (kl, km))


if __name__ == "__main__":
    main()
