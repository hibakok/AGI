# -*- coding: utf-8 -*-
"""Честный замер Потока: экзамен — ПРОДОЛЖЕНИЕ того потока, на котором модель училась.

Почему так (этап 484, Наработки/СЕССИЯ_274): прежние замеры (bench480/481)
учили модель на ПЕРВЫХ N токенах корпуса (начало CHANGELOG) и экзаменовали
на ПОСЛЕДНИХ токенах другого документа (конец ROADMAP), а частоты словаря
считали по всему тексту, включая экзамен. Такой экзамен меряет несовпадение
документов, а не умение учиться: по нему все обучаемые взгляды получались
хуже угадывания по частоте. Живая система живёт в ОДНОМ непрерывном потоке
опыта, и её экзамен всегда один — предсказать продолжение прочитанного.

Протокол: корпус = документация проекта (каждый документ целиком, по порядку
имён); несколько НАЧАЛ экзамена, равномерно по потоку; для каждого начала и
размера опыта N: учёба = N токенов ДО начала, экзамен = H токенов ПОСЛЕ;
словарь и частоты — только по тексту учёбы (утечки нет). Перплексия — средняя
−ln P по токенам, возведённая в экспоненту; чем меньше, тем лучше.
Рядом всегда частотная база (угадывание по частоте знака без контекста):
взгляд имеет смысл только если он её превосходит.

Взгляды: частота, счёт, веса, кора (нейронный), глубина; смеси 50/50, «трое».
Запуск: python scripts/bench_stream.py [--sizes 2000,10000] [--origins 3]
                                      [--held 600] [--epochs 1] [--tiny] [--no-deep]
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

from agi.stream.config import DEFAULT, TINY  # noqa: E402
from agi.stream.counter import Counter  # noqa: E402
from agi.stream.deep import DeepNet  # noqa: E402
from agi.stream.meaning import Meaning  # noqa: E402
from agi.stream.neuro import Neuro  # noqa: E402
from agi.stream.neuro import learn as neuro_learn  # noqa: E402
from agi.stream.neuro import losses as neuro_losses  # noqa: E402
from agi.stream.tokens import Vocab, tokenize  # noqa: E402
from agi.stream.weights import Weights  # noqa: E402



HOLDOUT = os.path.join(ROOT, "docs", "Цель AGI.md")      # экзамен: замороженная копия — scripts/exam_holdout.txt


def corpus() -> str:
    """Документация проекта: каждый .md целиком, по порядку имён (без Наработок и без
    файла экзамена — docs/Цель AGI.md: его замороженная копия scripts/exam_holdout.txt
    экзаменует все режимы одним и тем же текстом, этап 497; прежде экзамен брали из
    живой документации, которую каждая сессия правит, — числа сессий были несравнимы)."""
    parts = []
    for path in sorted(glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True)):
        if os.sep + "Наработки" + os.sep in path or os.sep + ".git" + os.sep in path or path == HOLDOUT:
            continue
        with open(path, encoding="utf-8") as handle:
            parts.append(handle.read())
    return "\n".join(parts)


def holdout() -> str:
    """Текст экзамена — замороженный (не меняется между сессиями)."""
    with open(os.path.join(ROOT, "scripts", "exam_holdout.txt"), encoding="utf-8") as handle:
        return handle.read()


def vocab_from(cfg, train_words: list, held_words: list) -> tuple:
    """Словарь, ВЫРОСШИЙ из опыта: слова учёбы получают номера и частоты, слова
    экзамена кодируются тем же словарем (новые — номер без счёта или корзина).
    -> (словарь, номера учёбы, номера экзамена)."""
    vocab = Vocab(cfg)
    train = [vocab.id_of(word) for word in train_words]
    vocab.count(train)
    held = [vocab.id_of(word) for word in held_words]
    return vocab, train, held


def unigram_losses(vocab: Vocab, held: list) -> list:
    """Частотная база: −ln P знака по одной частоте (без контекста)."""
    return [-math.log(vocab.smooth(sym)) for sym in held]


def count_losses(train: list, held: list, order: int, alpha: float) -> list:
    """Счёт: учим на train, предсказываем каждый токен held по настоящему контексту."""
    counter = Counter(order, alpha)
    counter.learn(train)
    stream = train + held
    out = []
    for t in range(len(train), len(stream)):
        ctx = counter.hashes(stream[max(0, t - order):t])
        out.append(-math.log(counter.probs(ctx, [stream[t]])[0]))
    return out


def classes_of(train: list, vocab: Vocab, cfg):
    """Счёт и классы слов, выросшие из опыта train (общи весам и коре)."""
    counter = Counter(cfg.order, cfg.alpha)
    counter.learn(train)
    classes = Meaning(cfg.m_clusters)      # этап 487: классы смысла (прежде — LSH-подписи)
    classes.rebuild(vocab, counter, train)
    return counter, classes


def weight_losses(train: list, held: list, vocab: Vocab, cfg, epochs: int) -> list:
    """Веса: проходы по train (живая система учит ровно один — этап 484), потеря на held без учёбы."""
    _counter, classes = classes_of(train, vocab, cfg)
    weights = Weights(cfg.w_lr, cfg.w_cands)
    for _ in range(epochs):
        weights.learn(train, vocab, classes)
    return weights.losses(held, vocab, classes, train[-32:])


def deep_losses(train: list, held: list, vocab: Vocab, net: DeepNet, epochs: int,
                batch: int) -> tuple:
    """Глубина: проходы окнами по train, затем потеря на held. -> (потери, токенов/с)."""
    began = time.monotonic()
    for _ in range(epochs):
        for start in range(0, len(train) - batch - 1, batch):
            net.learn(train[max(0, start - net.span + 1):start], train[start:start + batch], vocab)
    spent = time.monotonic() - began
    tokens = epochs * max(1, len(train) - batch)
    return net.losses(train[-net.span:], held, vocab), tokens / spent if spent else 0.0


def cortex_losses(train: list, held: list, vocab: Vocab, cfg, epochs: int) -> tuple:
    """Кора (нейронный взгляд, Кора-2): эпохи по train, потеря на held по полному словарю. -> (потери, токенов/с)."""
    neuro = cfg.neuro
    _counter, classes = classes_of(train, vocab, cfg)
    net = Neuro(neuro.d, neuro.lr, neuro.dev_max, rows=neuro.rows, drop=neuro.drop,
                memory=neuro.memory, keep=neuro.keep)   # память состояния — как в живой модели (этап 493)
    began = time.monotonic()
    for _ in range(epochs):
        neuro_learn(net, train, vocab, count=neuro.negatives, classes=classes)
    spent = time.monotonic() - began
    return neuro_losses(net, held, vocab, train[-net.span:], classes), epochs * len(train) / spent if spent else 0.0


def mix(losses: list, share: list) -> float:
    """Перплексия смеси взглядов: −ln Σ share_i·e^{−loss_i}."""
    total = 0.0
    for column in zip(*losses):
        total -= math.log(sum(s * math.exp(-l) for s, l in zip(share, column)) + 1e-300)
    return math.exp(total / len(losses[0]))


def ppl(losses: list) -> float:
    """Перплексия по потерям."""
    return math.exp(sum(losses) / max(1, len(losses)))


def origins_of(total: int, size_max: int, held: int, count: int) -> list:
    """Начала экзамена равномерно по потоку (не ближе size_max к началу и held к концу)."""
    first, last = size_max, total - held
    if last <= first:
        return [max(0, total // 2)]
    return [first + (last - first) * k // max(1, count) + held // 2 for k in range(count)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", default="2000,10000", help="размеры опыта N, через запятую")
    parser.add_argument("--origins", type=int, default=3, help="сколько начал экзамена")
    parser.add_argument("--held", type=int, default=600, help="токенов экзамена после начала")
    parser.add_argument("--epochs", type=int, default=1, help="эпох учёбы весов и глубины")
    parser.add_argument("--tiny", action="store_true", help="малые модели (дымовой прогон)")
    parser.add_argument("--no-deep", action="store_true", help="без глубины (быстро)")
    parser.add_argument("--vocab", type=int, default=0, help="потолок словаря (0 — как в конфиге)")
    parser.add_argument("--wmax", type=float, default=0.0, help="потолок клетки весов (0 — как в коде)")
    args = parser.parse_args()
    cfg = TINY if args.tiny else DEFAULT
    if args.vocab:
        cfg = cfg._replace(vocab_max=args.vocab)
    if args.wmax:
        import agi.stream.weights as weights_module
        weights_module.W_MAX, weights_module.NEG_MAX = args.wmax, args.wmax / 3
    sizes = [int(s) for s in args.sizes.split(",")]
    words = tokenize(corpus())
    held_n = min(args.held, 100 if args.tiny else args.held)
    starts = origins_of(len(words), max(sizes), held_n, args.origins)
    print("токенов {}, начал {}, экзамен {} токенов, эпох {}, словарь до {}".format(
        len(words), len(starts), held_n, args.epochs, cfg.vocab_max))
    rows = {}
    times, times_n = {}, {}
    for start in starts:
        for size in sizes:
            vocab, train, held = vocab_from(cfg, words[start - size:start], words[start:start + held_n])
            base = unigram_losses(vocab, held)
            count = count_losses(train, held, cfg.order, cfg.alpha)
            weights = weight_losses(train, held, vocab, cfg, args.epochs)
            cortex, speed_n = cortex_losses(train, held, vocab, cfg, args.epochs)
            times_n[size] = speed_n
            for name, value in (("кора", ppl(cortex)),):
                rows.setdefault((size, name), []).append(value)
            rows.setdefault((size, "веса+кора"), []).append(mix([weights, cortex], [0.5, 0.5]))
            rows.setdefault((size, "счёт+веса+кора"), []).append(mix([count, weights, cortex], [1 / 3] * 3))
            deep = None
            if not args.no_deep:
                deep, speed = deep_losses(train, held, vocab, DeepNet(cfg.deep), args.epochs, cfg.deep.batch)
                times[size] = speed
            for name, value in (("частота", ppl(base)), ("счёт", ppl(count)), ("веса", ppl(weights))):
                rows.setdefault((size, name), []).append(value)
            rows.setdefault((size, "счёт+веса"), []).append(mix([count, weights], [0.5, 0.5]))
            if deep is not None:
                rows.setdefault((size, "глубина"), []).append(ppl(deep))
                rows.setdefault((size, "счёт+глубина"), []).append(mix([count, deep], [0.5, 0.5]))
                rows.setdefault((size, "трое"), []).append(mix([count, weights, deep], [1 / 3] * 3))
    names = ["частота", "счёт", "веса", "кора", "глубина", "счёт+веса", "веса+кора", "счёт+глубина",
             "счёт+веса+кора", "трое"]
    print("{:<10}".format("опыт") + "".join("{:>16}".format(name) for name in names if (sizes[0], name) in rows))
    for size in sizes:
        cells = []
        for name in names:
            values = rows.get((size, name))
            if values is None:
                continue
            cells.append("{:>16.1f}".format(sum(values) / len(values)))
        note = "   кора {:>6.0f} т/с".format(times_n[size]) if size in times_n else ""
        if size in times:
            note += ", глубина {:>5.0f} т/с".format(times[size])
        print("{:<10}".format(size) + "".join(cells) + note)


if __name__ == "__main__":
    main()
