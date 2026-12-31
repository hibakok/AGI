# -*- coding: utf-8 -*-
"""Корпус для честных замеров обучения: части дампа русской Википедии -> текстовый файл.

Зачем: документации проекта хватает на 1,2 млн токенов, а замер «правило на масштабе»
нужен на 3–10 млн и более; API Википедии местами под лимитом. Здесь тот же путь, что
читает живая программа (agi/core/seekdump.py + чистильщик искателя), поэтому
лабораторный корпус — ровно то, что увидит Башня в жизни.

Запуск: python3 scripts/fetch_corpus.py ВЫХОД.txt [--parts 1] [--words 9000000]
Затем: python3 scripts/bench498_tower.py --corpus ВЫХОД.txt --marks 300000,1000000,2000000
"""
from __future__ import annotations

import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.core import seekdump  # noqa: E402
from agi.core.seeker import plain  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--parts", type=int, default=1)       # сколько частей дампа выгрузить подряд
    ap.add_argument("--words", type=int, default=9_000_000)
    a = ap.parse_args()
    began, pages, words = time.time(), [], 0
    for index in range(a.parts):
        got = seekdump.load(index, plain)
        print("часть %d: статей %d" % (index + 1, len(got)), flush=True)
        for text in got:
            pages.append(text)
            words += len(text.split())
            if words >= a.words:
                break
        if words >= a.words or not got:
            break
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n\n".join(pages))
    print("статей %d, слов %d, %.1f МБ, %.0f с -> %s" % (
        len(pages), words, sum(map(len, pages)) * 2 / 1e6, time.time() - began, a.out), flush=True)


if __name__ == "__main__":
    main()
