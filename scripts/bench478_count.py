# -*- coding: utf-8 -*-
"""Замер 478: счётная модель Потока против базовой линии частот.

Тот же протокол, что tools/bitlab.py: текст (вся документация проекта или
--text) -> номера; первые 90% — учёба, последние 10% — отложенный кусок;
мера — перплексия e^(средняя потеря) на ВСЕХ токенах отложенного куска.
Печатает онлайновую потерю учёбы (токен предсказан ДО учёта), узлы, ОЗУ
и потерю от обрезки памяти до бюджета (--nodes).

Запуск: python scripts/bench478_count.py [--order 6] [--alpha 8] [--nodes 600000]
"""
from __future__ import annotations

import argparse
import glob
import math
import os
import sys
import time
import tracemalloc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.stream.counter import Counter  # noqa: E402
from agi.stream.tokens import tokenize  # noqa: E402


def corpus() -> str:
    """Вся документация проекта одним текстом (как в bitlab прошлой сессии)."""
    parts = []
    for path in sorted(glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True)):
        if os.sep + "Наработки" + os.sep in path or os.sep + ".git" + os.sep in path:
            continue
        with open(path, encoding="utf-8") as handle:
            parts.append(handle.read())
    return "\n".join(parts)


def report(model: Counter, held, label: str) -> None:
    """Перплексия на отложенном куске целиком (контекст — последние L токенов учёбы)."""
    loss = model.loss(model.ctx, held) / len(held)
    print("{:<34} узлы {:>8}  перплексия {:.1f}".format(label, model.nodes(), math.exp(loss)))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--order", type=int, default=6)
    parser.add_argument("--alpha", type=float, default=8.0)
    parser.add_argument("--nodes", type=int, default=600000)
    parser.add_argument("--text", default=None)
    args = parser.parse_args()
    text = corpus()
    if args.text:
        with open(args.text, encoding="utf-8") as handle:
            text = handle.read()
    ids = [hash(w) & ((1 << 61) - 1) for w in tokenize(text)]
    cut = int(len(ids) * 0.9)
    train, held = ids[:cut], ids[cut:]
    model = Counter(args.order, args.alpha)
    tracemalloc.start()
    began = time.monotonic()
    online = model.learn(train, measure=True)
    spent = time.monotonic() - began
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print("токенов {}  учёба {:.2f} с ({:.0f} т/с)  ОЗУ {:.0f} МБ ({:.0f} б/узел)".format(
        len(train), spent, len(train) / spent, peak / 2**20,
        peak / max(1, model.nodes())))
    print("онлайновая перплексия учёбы {:.1f} (токен предсказан до учёта)".format(
        math.exp(online / len(train))))
    report(model, held, "порядок {}, без обрезки".format(args.order))
    for budget in (args.nodes * 2, args.nodes, args.nodes // 2, args.nodes // 4):
        model.prune(budget)
        report(model, held, "обрезка до {}".format(budget))


if __name__ == "__main__":
    main()
