# -*- coding: utf-8 -*-
"""Линейка: обучаемый Поток против сильной дешёвой базы (Кнезер–Ней, кэш).

Зачем (сессия 292): все числа Потока сравнивались только с частотной базой
(угадывание по частоте слова без контекста) на потоке из 10–60 тыс. токенов.
Непонятно было, даёт ли нейронное обучение что-то сверх простой счётной
памяти. Здесь рядом с взглядами Потока стоит сильная база, которая не учится
нейронно: интерполированные n-граммы Кнезера–Ней (порядок 5, чистый Python)
и кэш недавних слов. Вывод «обучение полезно» можно делать только когда
смесь взглядов стойко точнее этой базы; иначе сначала лечится база.

Протокол как в scripts/bench_stream.py: учёба = N токенов до начала экзамена,
экзамен = продолжение в H токенов; словарь и частоты — только по опыту.
Перплексия = exp(среднее −ln P); чем меньше, тем лучше.

Запуск: python tools/yardstick.py [--corpus docs|stdlib] [--sizes 20000,300000]
                                  [--held 600] [--origins 1] [--no-neuro] [--quick]
`--quick` — без нейронных взглядов (секунды): только базы и счёт.
"""
from __future__ import annotations

import argparse
import glob
import math
import os
import sys
import sysconfig
import time
from collections import deque
from typing import Callable, List, Optional, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from bench_scale import proposer  # noqa: E402
from bench_stream import (classes_of, corpus as docs_corpus, count_losses,  # noqa: E402
                          mix, origins_of, ppl, unigram_losses, vocab_from,
                          weight_losses)
from agi.stream.config import DEFAULT  # noqa: E402
from agi.stream.neuro import Neuro, learn_cands, losses_cands  # noqa: E402
from agi.stream.neuro.net import SPAN  # noqa: E402
from agi.stream.tokens import tokenize  # noqa: E402
from agi.stream.weights import Weights  # noqa: E402


def stdlib_corpus() -> str:
    """Код стандартной библиотеки Python одним текстом (есть на каждом ПК)."""
    folder = sysconfig.get_paths()["stdlib"]
    parts = []
    for path in sorted(glob.glob(os.path.join(folder, "**", "*.py"), recursive=True)):
        if "test" in path.split(os.sep) or os.sep + "site-packages" in path:
            continue
        try:
            with open(path, encoding="utf-8") as handle:
                parts.append(handle.read())
        except (OSError, UnicodeError):
            continue
    return "\n".join(parts)


class KneserNey:
    """Интерполированные n-граммы Кнезера–Ней: счётчики — один проход, затем P(слово | контекст)."""
    def __init__(self, order: int = 5) -> None:
        self.order = order
        self.counts = {}      # контекст (кортеж) -> {следующее слово: счёт}
        self.totals = {}      # контекст -> сумма продолжений
        self.left = {}        # слово -> число разных левых соседей (частота продолжений)
        self.discount = [0.5] * (order + 1)   # скидка D на каждый порядок
        self.types = 0        # число разных пар слово-слово (норма униграммы)
        self.escape = 0.0     # масса ухода для слов без опыта (оценка Тьюринга: n1/N)
        self.oov: Callable[[int], float] = lambda _w: 1e-9   # пол для слова без опыта

    def learn(self, ids: List[int]) -> None:
        """Считает n-граммы порядков 1..order; скидки — по числу редких n-грамм."""
        counts, order = self.counts, self.order
        for t, word in enumerate(ids):
            for n in range(1, order):
                if t >= n:
                    node = counts.setdefault(tuple(ids[t - n:t]), {})
                    node[word] = node.get(word, 0) + 1
        singles = [0] * (order + 1)
        doubles = [0] * (order + 1)
        singles_1 = 0
        for ctx, node in counts.items():
            self.totals[ctx] = sum(node.values())
            n = len(ctx) + 1
            if n == 2:
                for word in node:
                    self.left.setdefault(word, set()).add(ctx[0])
                self.types += len(node)
            elif n == 1:
                singles_1 = singles[n]   # для массы ухода: однократные слова
            for value in node.values():
                if value == 1:
                    singles[n] += 1
                elif value == 2:
                    doubles[n] += 1
        for n in range(2, order + 1):
            if singles[n] + doubles[n]:
                self.discount[n] = singles[n] / (singles[n] + 2 * doubles[n])
        tokens = max(1, sum(counts.get((), {}).values()))
        self.escape = min(0.5, singles_1 / tokens)

    def _backoff(self, ctx: Tuple[int, ...], word: int) -> float:
        """P(word | ctx) от длинного контекста к короткому; невиданный контекст — короче."""
        while ctx:
            node = self.counts.get(ctx)
            if node is not None:
                total = self.totals[ctx]
                discount = self.discount[len(ctx) + 1]
                share = discount * len(node) / total
                return max(node.get(word, 0) - discount, 0.0) / total + \
                    share * self._backoff(ctx[1:], word)
            ctx = ctx[1:]
        seen = self.left.get(word)
        if seen:
            return (1.0 - self.escape) * len(seen) / self.types
        return self.escape * self.oov(word)

    def prob(self, ctx: Tuple[int, ...], word: int) -> float:
        """Вероятность слова после контекста (короче order − 1 — берётся хвост)."""
        return self._backoff(ctx[-(self.order - 1):], word)


def kn_losses(model: KneserNey, train: List[int], held: List[int]) -> list:
    """−ln P каждого слова экзамена по настоящему контексту (модель заморожена)."""
    stream = train + held
    out = []
    for t in range(len(train), len(stream)):
        out.append(-math.log(max(model.prob(tuple(stream[max(0, t - model.order + 1):t]),
                                           stream[t]), 1e-300)))
    return out


def cache_losses(model: KneserNey, train: List[int], held: List[int],
                 window: int = 256, share: float = 0.2) -> list:
    """Кэш: доля share вероятности — недавним словам окна (экспоненциальной утечки нет:
    окно скользящее). Кэш живой — видит уже раскрытые слова экзамена."""
    stream = train + held
    recent = deque(train[-window:], maxlen=window)
    tally = {}
    for word in recent:
        tally[word] = tally.get(word, 0) + 1
    out = []
    for t in range(len(train), len(stream)):
        word = stream[t]
        base = model.prob(tuple(stream[max(0, t - model.order + 1):t]), word)
        hit = tally.get(word, 0) / window
        out.append(-math.log(max((1 - share) * base + share * hit, 1e-300)))
        leaving = recent[0] if len(recent) == window else None
        if leaving is not None:
            tally[leaving] -= 1
        recent.append(word)
        tally[word] = tally.get(word, 0) + 1
    return out


def cortex_live(train: List[int], held: List[int], vocab, counter, classes,
                weights) -> Tuple[list, float]:
    """Кора живым путём (как в программе): -> (потери, токенов/с)."""
    propose = proposer(counter, weights, vocab, classes, DEFAULT.neuro.cands)
    net = Neuro(DEFAULT.neuro.d, DEFAULT.neuro.lr, DEFAULT.neuro.dev_max,
                rows=DEFAULT.neuro.rows, drop=DEFAULT.neuro.drop,
                memory=DEFAULT.neuro.memory, keep=DEFAULT.neuro.keep)
    began = time.monotonic()
    learn_cands(net, train, vocab, train[-SPAN:], propose, classes=classes)
    spent = time.monotonic() - began
    return losses_cands(net, held, vocab, train[-SPAN:], propose, classes), \
        len(train) / spent if spent else 0.0


def measure(words: List[str], size: int, held_n: int, start: int, full: bool) -> dict:
    """Один опыт: все базы и взгляды при N токенах учёбы до начала start."""
    vocab, train, held = vocab_from(DEFAULT, words[start - size:start],
                                    words[start:start + held_n])
    kn = KneserNey()
    kn.learn(train)
    kn.oov = vocab.smooth
    losses = {"частота": unigram_losses(vocab, held),
              "счёт": count_losses(train, held, DEFAULT.order, DEFAULT.alpha),
              "кн-5": kn_losses(kn, train, held),
              "кн-5+кэш": cache_losses(kn, train, held)}
    speed = {}
    if full:
        began = time.monotonic()
        losses["веса"] = weight_losses(train, held, vocab, DEFAULT, 1)
        counter, classes = classes_of(train, vocab, DEFAULT)
        weights = Weights(DEFAULT.w_lr, DEFAULT.w_cands)
        weights.learn(train, vocab, classes)
        live, speed["кора"] = cortex_live(train, held, vocab, counter, classes, weights)
        losses["кора-живая"] = live
        losses["трое"] = mix([losses["счёт"], losses["веса"], live], [1 / 3] * 3)
        losses["кн+веса+кора"] = mix([losses["кн-5"], losses["веса"], live], [1 / 3] * 3)
        speed["веса+классы"] = time.monotonic() - began
    return {name: ppl(value) for name, value in losses.items()}, speed


def main() -> None:
    """Точка входа: печатает таблицу перплексий по размерам опыта."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", default="docs", choices=["docs", "stdlib"])
    parser.add_argument("--sizes", default="20000,100000")
    parser.add_argument("--held", type=int, default=600)
    parser.add_argument("--origins", type=int, default=1)
    parser.add_argument("--no-neuro", action="store_true", help="без нейронных взглядов")
    parser.add_argument("--quick", action="store_true", help="то же, что --no-neuro")
    args = parser.parse_args()
    text = stdlib_corpus() if args.corpus == "stdlib" else docs_corpus()
    words = tokenize(text)
    sizes = [int(s) for s in args.sizes.split(",")]
    starts = origins_of(len(words), max(sizes), args.held, args.origins)
    print("ЛИНЕЙКА: корпус {}, токенов {}, начал {}, экзамен {} токенов;Python {}".format(
        args.corpus, len(words), len(starts), args.held, sys.version.split()[0]))
    names = ["частота", "счёт", "кн-5", "кн-5+кэш", "веса", "кора-живая", "трое", "кн+веса+кора"]
    print("{:<9}".format("опыт") + "".join("{:>15}".format(name) for name in names))
    for start in starts:
        for size in sizes:
            row, speed = measure(words, size, args.held, start,
                                 not (args.no_neuro or args.quick))
            print("{:<9}".format(size) + "".join(
                "{:>15}".format("{:.1f}".format(row[name]) if name in row else "—")
                for name in names), flush=True)
            notes = ["{} {:.0f} т/с".format(name, speed[name]) for name in speed
                     if speed[name] >= 1] + ["{} {:.1f} с".format(name, speed[name])
                                              for name in speed if speed[name] < 1]
            if notes:
                print("          " + ", ".join(notes), flush=True)


if __name__ == "__main__":
    main()
