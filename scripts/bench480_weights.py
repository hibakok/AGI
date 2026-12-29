# -*- coding: utf-8 -*-
"""Замер 480: обучаемые Веса против счёта — три честных вопроса кодом.

(1) МАЛЫЙ ОПЫТ: учёба на первых N токенах текста, отложенный кусок модель
не видела; счёт при малом опыте рушится (незнакомые контексты), веса держатся
на признаках (слова, суффиксы, классы). (2) ПОЛНЫЙ ОПЫТ: N = 90% текста —
смесь 50/50 не должна быть хуже счёта. (3) НОВОЕ СОЧЕТАНИЕ: предложения
отложенного куска и те же слова в обратном порядке: веса должны ставить
естественный порядок выше перевёрнутого. Веса учатся ДВА прохода (как во сне).

Запуск: python scripts/bench480_weights.py [--train 60000] [--all] [--text путь]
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

from agi.stream.classes import Classes  # noqa: E402
from agi.stream.config import DEFAULT  # noqa: E402
from agi.stream.counter import Counter  # noqa: E402
from agi.stream.tokens import USER_ID, END_ID, Vocab, tokenize  # noqa: E402
from agi.stream.weights import Weights  # noqa: E402


def corpus() -> str:
    """Вся документация проекта одним текстом (как bench478)."""
    parts = []
    for path in sorted(glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True)):
        if os.sep + "Наработки" + os.sep in path or os.sep + ".git" + os.sep in path:
            continue
        with open(path, encoding="utf-8") as handle:
            parts.append(handle.read())
    return "\n".join(parts)


def sentences(ids: List[int], vocab, need: int) -> List[List[int]]:
    """Первые need предложений текста из >= 4 произносимых слов."""
    out, cur = [], []
    for one in ids:
        word = vocab.word_of(one)
        if word == ".":
            if len(cur) >= 4 and all(vocab.word_of(w) is not None and vocab.word_of(w).isalpha() for w in cur):
                out.append(cur)
                if len(out) >= need:
                    return out
            cur = []
        elif word is not None and word.isalpha():
            cur.append(one)
        else:
            cur = []
    return out


def report(train: List[int], held: List[int], vocab, label: str) -> None:
    """Учесть счёт и веса на train; перплексия счёта, весов (1 и 2 проход) и смеси."""
    counter = Counter(DEFAULT.order, DEFAULT.alpha)
    counter.learn(train)
    classes = Classes(DEFAULT.w_bits)
    classes.rebuild(vocab, counter)
    weights = Weights(DEFAULT.w_lr, DEFAULT.w_cands)
    began = time.monotonic()
    first = weights.learn(train, vocab, classes) / len(train)
    spent = time.monotonic() - began
    second = weights.learn(train, vocab, classes) / len(train)
    lead = counter.hashes(train[-DEFAULT.order:])
    pc = counter.probs(lead, held)
    lead_w = train[-32:]
    began = time.monotonic()
    pw = weights.losses(held, vocab, classes, lead_w)
    held_spent = time.monotonic() - began
    mix = [-math.log(0.5 * a + 0.5 * math.exp(-b) + 1e-12) for a, b in zip(pc, pw)]
    print("{:<12} токенов {:>7} | счёт {:>8.1f} | веса {:>8.1f} | смесь 50/50 {:>8.1f} | "
          "онлайн весов {:.2f} -> {:.2f} | учёба {:.0f} т/с | клетки {}, классы {}".format(
              label, len(train), math.exp(-sum(map(math.log, pc)) / len(pc)),
              math.exp(sum(pw) / len(pw)), math.exp(sum(mix) / len(mix)),
              first, second, len(train) / spent, weights.nodes(), classes.size()))


def composition(train: List[int], held: List[int], vocab) -> None:
    """(3) Новые сочетания: естественный порядок против обратного (средняя -ln P на слово)."""
    counter = Counter(DEFAULT.order, DEFAULT.alpha)
    counter.learn(train)
    classes = Classes(DEFAULT.w_bits)
    classes.rebuild(vocab, counter)
    weights = Weights(DEFAULT.w_lr, DEFAULT.w_cands)
    weights.learn(train, vocab, classes)
    weights.learn(train, vocab, classes)
    print("новые сочетания (средняя -ln P на слово: естественный порядок / обратный; меньше — лучше):")
    better_w = better_c = 0
    for one in sentences(held, vocab, 5):
        rows = []
        for order in (one, one[::-1]):
            ids = [USER_ID] + order + [END_ID]
            pc = counter.probs(counter.hashes([]), ids)[1:-1]
            pw = weights.losses(ids, vocab, classes)[1:-1]
            rows.append((-sum(map(math.log, pc)) / len(pc), sum(pw) / len(pw)))
        better_w += rows[0][1] < rows[1][1]
        better_c += rows[0][0] < rows[1][0]
        print("  {:<48} счёт {:>6.2f} / {:>6.2f}   веса {:>6.2f} / {:>6.2f}".format(
            " ".join(vocab.word_of(w) for w in one)[:48], rows[0][0], rows[1][0],
            rows[0][1], rows[1][1]))
    print("  естественный порядок выше: веса {}/5, счёт {}/5".format(better_w, better_c))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", type=int, default=60000)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--text", default=None)
    args = parser.parse_args()
    text = corpus()
    if args.text:
        with open(args.text, encoding="utf-8") as handle:
            text = handle.read()
    words = tokenize(text)
    vocab = Vocab(DEFAULT)
    ids = vocab.encode(text)
    vocab.count(ids)
    cut = int(len(ids) * 0.9)
    train, held = ids[:cut], ids[cut:]
    print("токенов {}, слов {}, отложено {}".format(len(ids), vocab.words(), len(held)))
    for size in (2000, 5000, 20000, min(args.train, len(train))):
        report(train[:size], held[:4000], vocab, "учение {:>6}".format(size))
    if args.all:
        report(train, held, vocab, "все 90%")
        composition(train, held, vocab)
    else:
        composition(train[:args.train], held, vocab)


if __name__ == "__main__":
    from typing import List
    main()
