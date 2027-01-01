# -*- coding: utf-8 -*-
"""Замер 551: куски против целых слов и повтор против одного прохода — Башня на русском тексте.

Гипотеза: при малом опыте Башня учится эффективнее, если слышит слова кусками
(BPE-словарь subwords.py) и перечитывает услышанное (повтор), а не видит каждый
токен один раз. Проверка на одном тексте: представления «целые слова» и «куски»,
каждое — 1 проход и N проходов; мера — потеря на отложенном тексте в расчёте на
СЛОВО (для кусков потери кусков слова складываются), отдельно на словах
отложенного текста, которых не было в обучении.

Текст — русские документы самого репозитория (без сети): обучение — README,
CHANGELOG и docs/ (кроме отложенных); отложенное — docs/части/СТАРТ_{1,2,3}.md.

Запуск: python3 scripts/bench551_pieces.py [--passes 4] [--cap 1000] [--limit 250000]
"""
from __future__ import annotations

import argparse
import glob
import math
import os
import sys
import time
from array import array
from typing import Dict, List, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.mind import text                                    # noqa: E402
from agi.stream.subwords import Subwords                      # noqa: E402
from agi.stream.transformer.config import TOWER_LIVE          # noqa: E402
from agi.stream.transformer.model import Tower                # noqa: E402

UNK = 0


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def corpus(limit: int) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]]]:
    """(предметы обучения, предметы отложенного) — до limit предметов обучения."""
    held = sorted(glob.glob(os.path.join(ROOT, "docs", "части", "СТАРТ_*.md")))[:3]
    files = [os.path.join(ROOT, "README.md"), os.path.join(ROOT, "CHANGELOG.md")]
    files += sorted(glob.glob(os.path.join(ROOT, "docs", "*.md")))
    files += sorted(p for p in glob.glob(os.path.join(ROOT, "docs", "части", "*.md")) if p not in held)
    train: List[Tuple[str, str]] = []
    for p in files:
        train.extend(text.tokens(_read(p)))
        if len(train) >= limit:
            break
    test: List[Tuple[str, str]] = []
    for p in held:
        test.extend(text.tokens(_read(p)))
    return train[:limit], test


class Words:
    """Целые слова: невиданное слово -> строка UNK."""

    def __init__(self, train: List[Tuple[str, str]]) -> None:
        self.ids: Dict[str, int] = {}
        self.counts: Dict[int, int] = {}
        for item, _ in train:
            n = self.ids.setdefault(item, len(self.ids) + 1)   # 0 занят UNK
            self.counts[n] = self.counts.get(n, 0) + 1
        self.counts[UNK] = 1
        self.rows = len(self.ids) + 1

    def encode(self, items: List[Tuple[str, str]]) -> Tuple[List[int], List[List[int]], List[bool]]:
        """-> (номера, для каждого слова позиции его токенов, невиданно ли слово)."""
        out, spans, unseen = [], [], []
        for item, kind in items:
            if kind == "w":
                n = self.ids.get(item, UNK)
                spans.append([len(out)])
                unseen.append(item not in self.ids)
            else:
                n = self.ids[item]
            out.append(n)
        return out, spans, unseen


class Pieces:
    """Куски BPE (выученные из слов обучения) + знаки конца своими строками."""

    def __init__(self, train: List[Tuple[str, str]], cap: int) -> None:
        self.sw = Subwords(cap)
        self.known = {item for item, kind in train if kind == "w"}
        table: Dict[str, int] = {}
        for item, kind in train:
            if kind == "w":
                table[item[2:]] = table.get(item[2:], 0) + 1
        while self.sw.learn(table):
            pass
        self.rows: Dict[int, int] = {UNK: 0}
        marks: Dict[str, int] = {}
        stream, spans, unseen = [], [], []
        for item, kind in train:
            if kind == "w":
                start = len(stream)
                for k in self.sw.encode(item[2:]):
                    stream.append(self._row(k))
                spans.append(list(range(start, len(stream))))
            else:
                stream.append(self._mark(marks, item))
        self.train, self.train_spans = stream, spans
        self.marks = marks

    def _row(self, k: int) -> int:
        n = self.rows.get(k)
        if n is None:
            n = self.rows[k] = len(self.rows)
        return n

    def _mark(self, marks: Dict[str, int], item: str) -> int:
        n = marks.get(item)
        if n is None:
            n = self._row(1_000_000 + len(marks))
            marks[item] = n
        return n

    def encode(self, items: List[Tuple[str, str]]) -> Tuple[List[int], List[List[int]], List[bool]]:
        out, spans, unseen = [], [], []
        for item, kind in items:
            if kind == "w":
                start = len(out)
                for k in self.sw.encode(item[2:]):
                    out.append(self._row(k))
                spans.append(list(range(start, len(out))))
                unseen.append(item not in self.known)
            else:
                out.append(self._mark(self.marks, item))
        return out, spans, unseen


def priors(stream: List[int], rows: int) -> List[float]:
    counts: Dict[int, int] = {}
    for n in stream:
        counts[n] = counts.get(n, 0) + 1
    total = sum(counts.values())
    return [math.log((counts.get(i, 0) + 0.1) / total) for i in range(rows)]


def train_tower(stream: List[int], passes: int, rows: int) -> Tuple[Tower, int, float]:
    cfg = TOWER_LIVE
    tower = Tower(rows, cfg, priors(stream, rows))
    ctx, steps, t0 = cfg.ctx, 0, time.perf_counter()
    for _ in range(passes):
        for at in range(0, len(stream) - ctx, ctx):
            tower.step(array("q", stream[at:at + ctx + 1]))
            steps += 1
    return tower, steps, time.perf_counter() - t0


def measure(tower: Tower, stream: List[int], spans: List[List[int]], unseen: List[bool]) -> Dict[str, float]:
    """Потеря на слово (куски слова складываются), отдельно на невиданных словах."""
    ctx = tower.cfg.ctx
    losses = [0.0] * len(stream)
    at = 0
    while at + 1 < len(stream):
        win = array("q", stream[at:at + ctx + 1])
        tower.loss(win)
        for t in range(len(win) - 1):
            losses[at + t + 1] = tower.pos_loss[t]
        at += ctx
    per_word = [sum(losses[p] for p in span) for span in spans]
    unseen_loss = [w for w, u in zip(per_word, unseen) if u]
    return {"слово": sum(per_word) / max(1, len(per_word)),
            "невиданные": (sum(unseen_loss) / len(unseen_loss)) if unseen_loss else float("nan"),
            "токен": sum(losses) / max(1, len(losses))}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", type=int, default=4)
    ap.add_argument("--cap", type=int, default=1000)
    ap.add_argument("--limit", type=int, default=250_000)
    args = ap.parse_args()
    train, test = corpus(args.limit)
    print(f"предметов обучения: {len(train)} (слов {sum(1 for i, k in train if k == 'w')}); отложенных: {len(test)}")

    words = Words(train)
    w_train, _, _ = words.encode(train)
    w_test, w_spans, w_unseen = words.encode(test)
    pieces = Pieces(train, args.cap)
    p_test, p_spans, p_unseen = pieces.encode(test)
    print(f"слова: {words.rows} строк, поток {len(w_train)}; отложенное {len(w_test)} токенов, невиданных слов {sum(w_unseen)}")
    print(f"куски: {len(pieces.rows)} строк ({pieces.sw.learned} слияний), поток {len(pieces.train)}; "
          f"отложенное {len(p_test)} токенов, слов-разбивок {len(p_spans)}")

    print("\n{представление:<8} {проходы:<8} {шагов:>6} {сек:>6} {слово:>8} {невиданные:>10} {токен:>7}".format(
        представление="предст.", проходы="проходы", шагов="шагов", сек="сек", слово="слово", невиданные="невиданные", токен="токен"))
    for name, stream, te, sp, un, rows in (("слова", w_train, w_test, w_spans, w_unseen, words.rows),
                                           ("куски", pieces.train, p_test, p_spans, p_unseen, max(1024, (max(pieces.train + p_test) + 1 + 511) & ~3))):
        for passes in sorted({1, args.passes}):
            tower, steps, sec = train_tower(stream, passes, rows)
            m = measure(tower, te, sp, un)
            print("{:<8} {:<8} {:>6} {:>6.1f} {:>8.3f} {:>10.3f} {:>7.3f}".format(
                name, passes, steps, sec, m["слово"], m["невиданные"], m["токен"]))


if __name__ == "__main__":
    main()
