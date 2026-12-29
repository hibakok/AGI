# -*- coding: utf-8 -*-
"""Замер 481: Глубина (обучаемая двоичная сеть) против счёта и весов — кодом.

Тот же протокол, что bench480: вся документация проекта одним текстом, 90%
учёба / 10% отложено; перплексия на отложенном куске. Глубина учится окнами
по batch токенов (шаг: голоса, перевороты, пересборка таблиц), число эпох —
--epochs (как «сон» живой системы). Потеря Глубины на отложенном тексте —
оценка знаменателя 64 случайными соперниками (отношение, см. net.losses).
Печатает скорость обучения токенов/с на ядро.

Запуск: python scripts/bench481_deep.py [--train 60000] [--epochs 3] [--held 4000] [--tiny]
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
from agi.stream.counter import Counter  # noqa: E402
from agi.stream.deep import DEEP_TINY, DeepConfig, DeepNet  # noqa: E402
from agi.stream.deep.config import DeepConfig as DC  # noqa: E402
from agi.stream.config import DEFAULT, TINY  # noqa: E402
from agi.stream.tokens import USER_ID, Vocab, tokenize  # noqa: E402
from agi.stream.weights import Weights  # noqa: E402


def corpus() -> str:
    """Вся документация проекта одним текстом (как bench478/480)."""
    parts = []
    for path in sorted(glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True)):
        if os.sep + "Наработки" + os.sep in path or os.sep + ".git" + os.sep in path:
            continue
        with open(path, encoding="utf-8") as handle:
            parts.append(handle.read())
    return "\n".join(parts)


def deep_epochs(net: DeepNet, train: list, vocab: Vocab, epochs: int) -> tuple:
    """Учесть Глубину эпохами по train (окна batch, подряд). -> (шагов, токенов/с, переворотов)."""
    batch = net.config.batch
    began = time.monotonic()
    steps = 0
    for _ in range(epochs):
        for start in range(0, len(train) - batch - 1, batch):
            net.learn(train[max(0, start - net.span + 1):start], train[start:start + batch], vocab)
            steps += 1
    spent = time.monotonic() - began
    return steps, steps * batch / spent if spent > 0 else 0.0, net.flips


def report(train: list, held: list, vocab: Vocab, label: str, epochs: int, deep_config) -> None:
    """Перплексия счёта, весов, Глубины и смесей на отложенном куске."""
    counter = Counter(DEFAULT.order, DEFAULT.alpha)
    counter.learn(train)
    classes = Classes(DEFAULT.w_bits)
    classes.rebuild(vocab, counter)
    weights = Weights(DEFAULT.w_lr, DEFAULT.w_cands)
    weights.learn(train, vocab, classes)
    weights.learn(train, vocab, classes)
    pc = counter.probs(counter.hashes(train[-DEFAULT.order:]), held)
    pw = weights.losses(held, vocab, classes, train[-32:])
    net = DeepNet(deep_config)
    before = math.exp(sum(net.losses(train[-net.span:], held[:500], vocab)) / min(500, len(held)))
    steps, speed, flips = deep_epochs(net, train, vocab, epochs)
    began = time.monotonic()
    pd = net.losses(train[-net.span:], held, vocab)
    spent = time.monotonic() - began
    mix_c = [-math.log(0.5 * a + 0.5 * math.exp(-b) + 1e-12) for a, b in zip(pc, pd)]
    mix_w = [-math.log(0.5 * math.exp(-a) + 0.5 * math.exp(-b) + 1e-12) for a, b in zip(pw, pd)]
    mix_all = [-math.log(0.34 * a + 0.33 * math.exp(-w) + 0.33 * math.exp(-b) + 1e-12)
               for a, w, b in zip(pc, pw, pd)]
    ppl = lambda losses: math.exp(sum(losses) / len(losses))
    print("{:<12} токенов {:>7} | счёт {:>7.1f} | веса {:>7.1f} | глубина {:>7.1f} (до учёбы {:>6.1f}, β {:.3f}) | "
          "смесь счёт+глубина {:>7.1f} | веса+глубина {:>7.1f} | трое {:>7.1f} | шагов {}, эпох {}, {:>6.0f} т/с учёба, {:>6.0f} т/с замер, переворотов {}".format(
              label, len(train), ppl([-math.log(a) for a in pc]), ppl(pw), ppl(pd), before, net.beta,
              ppl(mix_c), ppl(mix_w), ppl(mix_all), steps, epochs, speed, len(held) / spent if spent else 0.0, flips))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", type=int, default=60000)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--held", type=int, default=4000)
    parser.add_argument("--tiny", action="store_true", help="малые модели и куски — дымовой прогон за секунды")
    args = parser.parse_args()
    text = corpus()
    words = tokenize(text)
    vocab = Vocab(DEFAULT)
    ids = vocab.encode(text)
    vocab.count(ids)
    cut = int(len(ids) * 0.9)
    train, held = ids[:cut], ids[cut:]
    deep_config = DC(span=4, bits=32, width=64, batch=64, negatives=16) if args.tiny else DEFAULT.deep
    sizes = (2000, 5000, args.train) if args.tiny else (20000, 60000, min(args.train, len(train)))
    epochs = 1 if args.tiny else args.epochs
    held = held[:1000 if args.tiny else args.held]
    print("токенов {}, слов {}, отложено {}; конфиг Глубины {}".format(len(ids), vocab.words(), len(held), deep_config))
    for size in sizes:
        report(train[:size], held, vocab, "учение {:>6}".format(size), epochs, deep_config)


if __name__ == "__main__":
    main()
