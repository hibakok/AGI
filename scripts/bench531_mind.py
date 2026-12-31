# -*- coding: utf-8 -*-
"""Замер роста ума с двумя взглядами: счёт, векторы и их смесь.

Вход: --corpus ФАЙЛ (по умолчанию — документация репозитория), --sizes список
размеров обучения в словах, --held сколько абзацев держится в стороне.
Выход: таблица — размер опыта, удивление счёта (бит на слово), точность
предсказания следующего слова (первым и в тройке) у счёта, у векторов и у
смеси против базовой частоты; вес векторов в смеси; скорость слуха.
Отложенные абзацы ум слышит впервые и по ним не учится; меряются первые
1500 их слов (замер — секунды).

Запуск: python3 scripts/bench531_mind.py [--sizes 2000,10000,30000,60000] [--held 40]
       [--sleep 20] — секунд сна (повторения самых удививших эпизодов) перед замером.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import text  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.mind.mixer import merge  # noqa: E402


def default_corpus() -> str:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parts = []
    for name in ("docs/Поток.md", "docs/Достигнутое.md", "docs/Уроки.md", "docs/Цель AGI.md",
                 "docs/Критический разбор.md", "README.md", "CHANGELOG.md"):
        path = os.path.join(root, name)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as handle:
                parts.append(handle.read())
    return "\n\n".join(parts)


def measure(mind: Mind, held, cap: int = 1500) -> None:
    """Точность взглядов на отложенных абзацах (без учёбы, не более cap слов)."""
    for p in held:
        for item, _ in text.tokens(p):
            mind.lex.id(item)                      # слова отложенного текста уже в словаре
    hits = [0, 0, 0]
    top3 = [0, 0, 0]
    base = total = 0
    bits_sum = 0.0
    uni = [i for i, _ in mind.assoc.predict([], (), 12) if mind.lex.name(i).startswith("w:")][:3]
    for p in held:
        for item, kind in text.tokens(p):
            if kind != "w":
                continue
            if total >= cap:
                break
            number = mind.lex.id(item)
            soft = mind._soft(mind.words[-1]) if mind.words else []
            esoft = mind._esoft(soft, mind.history)
            counted = mind.assoc.predict(mind.history, soft, 10)
            vectors = mind.embed.top(mind.history, esoft, 10)
            mixed = merge([(i, q) for i, q in counted if mind._is_word(i)], vectors, mind.mixer.share(), 3)
            hits[0] += bool(counted) and counted[0][0] == number
            hits[1] += bool(vectors) and vectors[0][0] == number
            hits[2] += bool(mixed) and mixed[0][0] == number
            top3[0] += any(i == number for i, _ in counted[:3])
            top3[1] += any(i == number for i, _ in vectors[:3])
            top3[2] += any(i == number for i, _ in mixed)
            base += number in uni
            bits_sum += -math.log2(max(mind.assoc.probability(mind.history, number, soft, len(mind.lex)), 1e-12))
            mind._push(number, kind)
            total += 1
    n = max(1, total)
    return hits[0] / n, top3[0] / n, hits[1] / n, top3[1] / n, hits[2] / n, top3[2] / n, base / n, bits_sum / n


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", default="")
    parser.add_argument("--sizes", default="2000,10000,30000,60000")
    parser.add_argument("--held", type=int, default=40)
    parser.add_argument("--sleep", type=float, default=0.0, help="секунд сна (повторение эпизодов) перед каждым замером")
    args = parser.parse_args()
    body = args.corpus or default_corpus()
    if args.corpus:
        with open(args.corpus, encoding="utf-8") as handle:
            body = handle.read()
    paragraphs = [" ".join(p.split()) for p in body.split("\n\n") if len(p.split()) >= 6]
    held = paragraphs[-args.held:]
    train = paragraphs[:-args.held]
    print("абзацев обучения: {}; отложено: {}".format(len(train), len(held)))
    print("{:>7} {:>7} {:>6} {:>6} {:>6} {:>6} {:>6} {:>6} {:>6} {:>6} {:>7}".format(
        "слов", "бит", "сч1", "сч3", "век1", "век3", "см1", "см3", "част", "вес_в", "слов/с"))
    mind = Mind()
    fed = 0
    started = time.time()
    marks = [int(x) for x in args.sizes.split(",") if x.strip()]
    for mark in marks:
        while fed < mark and train:
            p = train.pop(0)
            mind.hear(p, "файл")
            fed += len(p.split())
        slept = mind.rehearse(args.sleep) if args.sleep else 0
        c1, c3, v1, v3, m1, m3, base, bits = measure(mind, held)
        if args.sleep:
            print("         сон: повторено эпизодов {}, вспнено {}".format(slept, mind.hits))
        speed = fed / max(1e-9, time.time() - started)
        print("{:>7} {:>7.2f} {:>6.1%} {:>6.1%} {:>6.1%} {:>6.1%} {:>6.1%} {:>6.1%} {:>6.1%} {:>6.2f} {:>7.0f}".format(
            fed, bits, c1, c3, v1, v3, m1, m3, base, mind.mixer.share()[1], speed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
