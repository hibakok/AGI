# -*- coding: utf-8 -*-
"""Замер 551 (живой ум): куски против целых слов в НАСТОЯЩЕМ уме при равном времени сна.

Отличие от bench551_pieces: словарь не подогнан заранее — ум слышит текст по
порядку, слова приходят новыми, Башня перестраивается по мере роста строк
(как в живой программе). Мера — потеря на отложенном тексте в расчёте на слово,
число строк Башни, число перестроек, шаги и время. Режимы: pieces=True (куски)
и pieces=False (целые слова) — остальное одинаково.

Запуск: python3 scripts/bench551_mind.py [--sleep 120] [--limit 250000]
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.mind import text                                    # noqa: E402
from agi.mind.deep import Deep                               # noqa: E402
from agi.mind.lexicon import Lexicon                         # noqa: E402
from agi.mind.mind import Mind                               # noqa: E402
from agi.stream.transformer.config import TOWER_LIVE         # noqa: E402


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def corpus(limit):
    import glob
    held = sorted(glob.glob(os.path.join(ROOT, "docs", "части", "СТАРТ_*.md")))[:3]
    files = [os.path.join(ROOT, "README.md"), os.path.join(ROOT, "CHANGELOG.md")]
    files += sorted(glob.glob(os.path.join(ROOT, "docs", "*.md")))
    files += sorted(p for p in glob.glob(os.path.join(ROOT, "docs", "части", "*.md")) if p not in held)
    train = []
    for p in files:
        train.extend(text.tokens(_read(p)))
        if len(train) >= limit:
            break
    test = []
    for p in held:
        test.extend(text.tokens(_read(p)))
    return train[:limit], test


def held_loss(mind: Mind, test) -> float:
    """Потеря на СЛОВО отложенного текста: куски слова складываются (знаки конца не в счёт)."""
    deep, ctx = mind.deep, mind.deep.cfg.ctx
    lex = mind.lex
    items = [lex.id(name) for name, _ in test]              # отложенное только читается (note), не учится
    for i in items:
        deep.note(i)
    rows, owner = [], []                                    # строка -> индекс слова, которому она принадлежит
    words = []                                              # индекс слова -> [(позиции строк)]
    for name, _ in test:
        spelled = deep.speller.spell(name)
        start = len(rows)
        rows.extend(deep._row(r, False) for r in spelled)
        if name.startswith("w:"):
            words.append(list(range(start, len(rows))))
    losses = [0.0] * len(rows)
    tower = deep.engine()
    at = 0
    while at + 1 < len(rows):
        win = array("q", rows[at:at + ctx + 1])
        tower.loss(win)
        for t in range(len(win) - 1):
            losses[at + t + 1] = tower.pos_loss[t]
        at += ctx
    per_word = [sum(losses[p] for p in span) for span in words if span]
    return sum(per_word) / max(1, len(per_word))


def run(pieces: bool, train, test, sleep: float, experts: int = 1) -> dict:
    mind = Mind()
    cfg = TOWER_LIVE if experts <= 1 else TOWER_LIVE._replace(experts=experts)   # этап 559: --experts — разреженная кора
    mind.deep = Deep(mind.lex, cfg, pieces=pieces)
    t0 = time.perf_counter()
    mind.hear_items(train, "файл", bulk=True)
    fed = time.perf_counter() - t0
    t1 = time.perf_counter()
    mind.rehearse(sleep)
    slept = time.perf_counter() - t1
    loss = held_loss(mind, test)
    return {"режим": "куски" if pieces else "слова", "экспертов": experts, "строк": len(mind.deep.names), "перестроек": mind.deep.rebuilds,
            "шагов": mind.deep.steps, "повторов": mind.deep.replayed, "корм с": round(fed, 1), "сон с": round(slept, 1),
            "потеря на слово": round(loss, 3)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sleep", type=float, default=120.0)
    ap.add_argument("--limit", type=int, default=250_000)
    ap.add_argument("--experts", type=int, default=1, help="1 — плотная Башня (как прежде); 16 — разреженная кора (этап 559)")
    ap.add_argument("--pieces", default="both", help="both — куски и слова; only — только куски (живой режим ума)")
    args = ap.parse_args()
    train, test = corpus(args.limit)
    print(f"предметов обучения {len(train)}, отложенных {len(test)}; сон {args.sleep:.0f} с на режим")
    for pieces in ((True,) if args.pieces == "only" else (False, True)):
        r = run(pieces, train, test, args.sleep, args.experts)
        print("{режим}, экспертов {экспертов}: строк Башни {строк}, перестроек {перестроек}, шагов {шагов} (повторов {повторов}), "
              "корм {корм с} с, сон {сон с} с, потеря на слово {потеря на слово}".format(**r))


if __name__ == "__main__":
    main()
