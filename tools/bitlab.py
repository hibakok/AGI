# -*- coding: utf-8 -*-
"""Лаборатория Потока-Б: кривые обучения двоичной и вещественной моделей при равном времени.

Честная мера: обе модели читают один и тот же текст одно и то же число
секунд; на отложенном куске считается перплексия (e^потери). Текст —
процедурная цепь Маркова (--markov, словарь 8 слов) или файл --text
(первые 90% — учёба, последние 10% — отложенный кусок).

Запуск: python tools/bitlab.py --model bit --seconds 60 [--d 64 --layers 4
--heads 2 --topk 8 --lr-bit 0.02 --batch 1024]; --model float —
вещественная модель (Config) на тех же окнах.
"""
from __future__ import annotations

import argparse
import random
import sys
import time
from math import exp

from checklib import ROOT

sys.path.insert(0, str(ROOT))

from agi.stream import Config  # noqa: E402
from agi.stream.model import Net  # noqa: E402
from agi.stream.bitconfig import BIT, BitConfig  # noqa: E402
from agi.stream.bitnet import BitNet  # noqa: E402
from agi.stream.bittrain import batch_train, eval_loss  # noqa: E402
from agi.stream.grads import Adam  # noqa: E402
from agi.stream.tokens import Vocab  # noqa: E402
from agi.stream.train import train_window, window_grads  # noqa: E402

WORDS = ["кот", "пёс", "дом", "река", "солнце", "тень", "лес", "гром"]
HELD_WINDOWS = 48      # окон отложенного куска для оценки перплексии
CHAIN = {"кот": ["пёс", "дом"], "пёс": ["кот", "лес"], "дом": ["река"],
         "река": ["солнце", "тень", "дом"], "солнце": ["тень"],
         "тень": ["кот", "гром"], "лес": ["гром", "пёс"], "гром": ["лес"]}


def markov_text(rng: random.Random, count: int) -> str:
    """Процедурный текст: слова связаны цепью, следующее зависит от предыдущего."""
    out = [rng.choice(WORDS)]
    for _ in range(count):
        out.append(rng.choice(CHAIN[out[-1]]))
    return " ".join(out)


def load_text(args) -> str:
    """Текст опыта: из файла или процедурный."""
    if args.text:
        with open(args.text, encoding="utf-8") as handle:
            return handle.read()
    return markov_text(random.Random(77), args.markov)


def split_ids(text: str, vocab: Vocab, window: int):
    """Номера текста: учёба (первые 90%) и окна отложенного куска (последние 10%)."""
    ids = vocab.encode(text)
    vocab.count(ids)
    cut = int(len(ids) * 0.9)
    vocab._counts = {}
    vocab._pow = {}
    vocab.pow_total = 0.0
    vocab.total = 0
    vocab._table = []
    vocab._logn = {}
    vocab.count(ids[:cut])              # частоты — только по тексту учёбы
    train = ids[:cut]
    held = [ids[i:i + window + 1] for i in range(cut, len(ids) - window - 1, window)]
    if len(held) > HELD_WINDOWS:          # оценка не должна стоить дороже учёбы
        step = len(held) // HELD_WINDOWS
        held = held[::step][:HELD_WINDOWS]
    return train, held


def windows_of(rng: random.Random, train, window: int, batch: int):
    """Случайные окна партии (перекрывающиеся — как фоновая учёба Потока)."""
    out = []
    while len(out) * window < batch:
        start = rng.randrange(0, len(train) - window - 1)
        out.append(train[start:start + window + 1])
    return out


def run_bit(args, vocab: Vocab, train, held) -> None:
    """Двоичная модель: партии окон, шаг счётчиков на партию, Адам — на окно."""
    cfg = BIT._replace(d=args.d, dff=args.d * 4, layers=args.layers,
                       heads=args.heads, topk=args.topk, batch=args.batch,
                       lr_bit=args.lr_bit, lr=args.lr,
                       vocab_max=vocab.config.vocab_max)
    rng = random.Random(args.seed)
    net = BitNet(cfg, vocab.size(), rng)
    opt = Adam(net.params, net.emb, cfg.lr, cfg.clip, net.bias)
    print("двоичных весов {}, вещественных {}".format(
        net.bit_size(), sum(len(p.w) * len(p.w[0]) for p in net.params)))
    start = time.monotonic()
    steps = 0
    tokens = 0
    reports = 0
    next_report = args.seconds / 4
    while True:
        spent = time.monotonic() - start
        if spent >= args.seconds:
            break
        if spent >= next_report:
            _report(spent, tokens, steps, eval_loss(net, held, vocab,
                                                    random.Random(1), cfg.negatives))
            reports += 1
            next_report += args.seconds / 4
        windows = windows_of(rng, train, cfg.window, cfg.batch)
        if args.opt_per_window:
            from agi.stream.bittrain import window_grads
            for ids in windows:
                window_grads(net, ids, vocab, rng, cfg.negatives)
                opt.update()
            net.vote()
            net.step()
        else:
            batch_train(net, opt, windows, vocab, rng, cfg.negatives)
        steps += 1
        tokens += len(windows) * cfg.window
    spent = time.monotonic() - start
    _report(spent, tokens, steps, eval_loss(net, held, vocab,
                                            random.Random(1), cfg.negatives), final=True)


def run_float(args, vocab: Vocab, train, held) -> None:
    """Вещественная модель: одно окно — один шаг Адама (как в живом Потоке)."""
    cfg = Config(d=args.d, dff=args.d * 2, layers=args.layers,
                 heads=args.heads, window=args.window,
                 vocab_max=vocab.config.vocab_max, lr=args.lr)
    rng = random.Random(args.seed)
    net = Net(cfg, vocab.size(), rng)
    net.vocab_prior = vocab
    opt = Adam(net.params, net.emb, cfg.lr, cfg.clip, net.bias)
    start = time.monotonic()
    steps = 0
    tokens = 0
    next_report = args.seconds / 4
    while True:
        spent = time.monotonic() - start
        if spent >= args.seconds:
            break
        if spent >= next_report:
            losses = [window_grads(net, w, vocab, random.Random(1), cfg.negatives)
                      for w in held]
            opt.zero()
            _report(spent, tokens, steps, sum(losses) / len(losses))
            next_report += args.seconds / 4
        ids = windows_of(rng, train, cfg.window, cfg.window)[0]
        train_window(net, opt, ids, vocab, rng, cfg.negatives)
        steps += 1
        tokens += cfg.window
    spent = time.monotonic() - start
    losses = [window_grads(net, w, vocab, random.Random(1), cfg.negatives) for w in held]
    opt.zero()
    _report(spent, tokens, steps, sum(losses) / len(losses), final=True)


def _report(spent: float, tokens: int, steps: int, loss: float,
            final: bool = False) -> None:
    """Строка отчёта: время, шаги, скорость, потеря и перплексия на отложенном."""
    print("{:>6.1f} с  шагов {:>6}  {:>6.0f} т/с  потеря {:>6.3f}  перплексия {:>7.2f}{}".format(
        spent, steps, tokens / max(spent, 1e-9), loss, exp(loss),
        "  <-- итог" if final else ""))


def main() -> None:
    """Разбор аргументов и запуск выбранной модели."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=("bit", "float"), default="bit")
    parser.add_argument("--seconds", type=float, default=60.0)
    parser.add_argument("--d", type=int, default=64)
    parser.add_argument("--layers", type=int, default=4)
    parser.add_argument("--heads", type=int, default=2)
    parser.add_argument("--topk", type=int, default=8)
    parser.add_argument("--batch", type=int, default=1024)
    parser.add_argument("--window", type=int, default=64)
    parser.add_argument("--lr-bit", type=float, default=0.02)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--seed", type=int, default=3)
    parser.add_argument("--markov", type=int, default=60000)
    parser.add_argument("--text", default=None)
    parser.add_argument("--opt-per-window", action="store_true",
                        help="Адам вещественных параметров на каждое окно")
    args = parser.parse_args()
    vocab = Vocab(BIT if args.model == "bit" else Config())
    train, held = split_ids(load_text(args), vocab, args.window)
    print("токенов учёбы {}, окон отложенного {}, модель {}".format(
        len(train), len(held), args.model))
    if args.model == "bit":
        run_bit(args, vocab, train, held)
    else:
        run_float(args, vocab, train, held)


if __name__ == "__main__":
    main()
