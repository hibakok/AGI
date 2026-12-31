# -*- coding: utf-8 -*-
"""Замер обучения нового ума (agi/mind) на русском тексте.

Вход: --corpus ФАЙЛ (по умолчанию — документация репозитория), --sizes список
размеров обучения в словах, --held сколько абзацев держится в стороне.
Выход: таблица — размер опыта, удивление (бит на слово) и точность предсказания
следующего слова (первым и в тройке) на отложенном тексте против базовой
частоты; скорость слуха. Числа одного дня сравнимы между столбцами.

Запуск: python3 scripts/bench530_mind.py [--sizes 2000,10000,50000] [--held 80]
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


def measure(mind: Mind, held, learn: bool = True):
    """Точность и удивление на отложенных абзацах (ум их впервые слышит)."""
    hits = top3 = base = total = 0
    bits_sum = base_bits = 0.0
    uni = {pair[0] for pair in [p for p in mind.assoc.predict([], (), 12) if mind.lex.name(p[0]).startswith("w:")][:3]}
    for p in held:
        for item, kind in text.tokens(p):
            if kind != "w":
                continue
            number = mind.lex.id(item)
            soft = mind._soft(mind.words[-1]) if mind.words else []
            top = mind.assoc.predict(mind.history, soft, 3)
            hits += top[0][0] == number
            top3 += any(i == number for i, _ in top)
            base += number in uni
            bits_sum += -math.log2(max(mind.assoc.probability(mind.history, number, soft, len(mind.lex)), 1e-12))
            base_bits += -math.log2(max(mind.assoc.probability([], number, (), len(mind.lex)), 1e-12))
            total += 1
            if learn:
                mind.assoc.learn(mind.history, number, soft)
            mind._push(number, kind)
    n = max(1, total)
    return hits / n, top3 / n, base / n, bits_sum / n, base_bits / n


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", default="")
    parser.add_argument("--sizes", default="2000,10000,30000,60000")
    parser.add_argument("--held", type=int, default=40)
    args = parser.parse_args()
    body = args.corpus or default_corpus()
    if args.corpus:
        with open(args.corpus, encoding="utf-8") as handle:
            body = handle.read()
    paragraphs = [" ".join(p.split()) for p in body.split("\n\n") if len(p.split()) >= 6]
    held = paragraphs[-args.held:]
    train = paragraphs[:-args.held]
    print("абзацев обучения: {}; отложено: {}".format(len(train), len(held)))
    print("{:>9} {:>10} {:>9} {:>9} {:>9} {:>9} {:>9}".format(
        "слов", "бит/слово", "топ-1", "топ-3", "частота", "бит базы", "слов/с"))
    mind = Mind()
    fed = 0
    started = time.time()
    marks = [int(x) for x in args.sizes.split(",") if x.strip()]
    for mark in marks:
        while fed < mark and train:
            p = train.pop(0)
            mind.hear(p, "файл")
            fed += len(p.split())
        acc1, acc3, base, bits, base_bits = measure(mind, held, learn=False)
        speed = fed / max(1e-9, time.time() - started)
        print("{:>9} {:>10.2f} {:>8.1%} {:>8.1%} {:>8.1%} {:>9.2f} {:>9.0f}".format(
            fed, bits, acc1, acc3, base, base_bits, speed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
