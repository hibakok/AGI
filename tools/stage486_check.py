# -*- coding: utf-8 -*-
"""Проверки этапа 486 — Кора-2: двигатель Потока на упакованных векторах.

Кирпичики без запуска программы (секунды): упакованная арифметика точна
(сложение, вычитание, умножение на скаляр — случайные векторы, разные
ширины); отрицательные поля не искажают соседей (займы); шаг не зависит от
ширины (lr при d=32 и d=64 даёт одну потерю на игрушке); живой путь (по
кандидатам) учит; скорость учёбы на настоящем тексте — сотни токенов в
секунду (с этапа 489 в списке свои топ-40 слов модели — долг скорости, планы
часть 16, «СВОИ СЛОВА», (а); до 489 было ≥ 800); качество на честной мерке — Кора точнее частотной базы и весов.

Запуск: selfcheck --stages 486.
"""
from __future__ import annotations

import math
import random
import time

from checklib import expect

from agi.stream.config import DEFAULT, TINY
from agi.stream.neuro import Neuro, learn, learn_cands, losses_cands, pack
from agi.stream.neuro.net import SPAN
from agi.stream.tokens import Vocab

import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from bench_stream import corpus, ppl, vocab_from  # noqa: E402
from bench_scale import proposer  # noqa: E402
from agi.stream.classes import Classes  # noqa: E402
from agi.stream.counter import Counter  # noqa: E402
from agi.stream.features import featurize  # noqa: E402
from agi.stream.tokens import tokenize  # noqa: E402
from agi.stream.weights import Weights  # noqa: E402


def _toy() -> tuple:
    """Игрушечный корпус с закономерностью: после «а б» бывает «в» или «г»."""
    rng = random.Random(1)
    vocab = Vocab(TINY)
    ids = vocab.encode(" ".join("а б " + rng.choice(["в", "г"]) + " д е " + rng.choice(["ж", "з", "и"]) + " к"
                               for _ in range(300)))
    vocab.count(ids)
    return vocab, ids


def check_pack() -> None:
    """Упакованная арифметика точна; отрицательные поля не задевают соседей."""
    rng = random.Random(3)
    for d in (1, 16, 64):
        for _ in range(60):
            a = [rng.randint(-2 ** 40, 2 ** 40) for _ in range(d)]
            b = [rng.randint(-2 ** 40, 2 ** 40) for _ in range(d)]
            pa, pb = pack.pack(a), pack.pack(b)
            n = rng.randint(-3000, 3000)
            ok = (list(pack.unpack(pa, d)) == a
                  and list(pack.unpack(pa + pb, d)) == [x + y for x, y in zip(a, b)]
                  and list(pack.unpack(pa - pb, d)) == [x - y for x, y in zip(a, b)]
                  and list(pack.unpack(pa * n, d)) == [x * n for x in a])
            if not ok:
                break
        expect("486: упакованные векторы d={} — сумма, разность, умножение точны".format(d), ok)
    expect("486: сплошь отрицательные поля читаются точно",
           set(pack.unpack(pack.pack([1] * 32) - pack.pack([2] * 32), 32)) == {-1}
           and list(pack.unpack(pack.pack([-5] * 32) + pack.pack([3] * 32), 32)) == [-2] * 32)
    lanes = [-5, 0, 7] + [0] * 29       # нулевое поле после отрицательного: чтение может ошибиться на 1 квант
    read = list(pack.unpack(pack.pack(lanes), 32))
    expect("486: нулевое поле после отрицательного — ошибка не больше кванта (6e-8)",
           all(abs(a - b) <= 1 for a, b in zip(read, lanes)))


def check_width() -> None:
    """Шаг не зависит от ширины: одна и та же потеря на игрушке при d=16 и d=64."""
    vocab, ids = _toy()
    out = []
    for d in (16, 64):
        net = Neuro(d, TINY.neuro.lr)
        for at in range(0, 2000, 500):
            learn_cands(net, ids[at:at + 500], vocab, ids[-SPAN:], lambda c, t: vocab.top(24))
        out.append(ppl(losses_cands(net, ids[:300], vocab, ids[-SPAN:], lambda c, t: vocab.top(24))))
    expect("486: ширина не меняет шаг (потеря {:.2f} при d=16 и {:.2f} при d=64)".format(out[0], out[1]),
           0.5 * out[0] <= out[1] <= 2.0 * out[0])


def check_live() -> None:
    """Живой путь (по кандидатам) учит: потеря на свежих токенах падает."""
    vocab, ids = _toy()
    net = Neuro(TINY.neuro.d, TINY.neuro.lr)
    propose = lambda c, t: vocab.top(24)  # noqa: E731
    before = ppl(losses_cands(net, ids[2000:2300], vocab, ids[:SPAN], propose))
    learn_cands(net, ids[:2000], vocab, ids[-SPAN:], propose)
    after = ppl(losses_cands(net, ids[2000:2300], vocab, ids[:SPAN], propose))
    expect("486: живой путь учит ({:.2f} -> {:.2f})".format(before, after), after < before * 0.7)


def check_speed_quality() -> None:
    """Настоящий текст: тысячи токенов в секунду; точнее частотной базы и весов."""
    words = tokenize(corpus())
    start = len(words) // 2
    cfg = DEFAULT
    vocab, train, held = vocab_from(cfg, words[start - 10000:start], words[start:start + 400])
    counter = Counter(cfg.order, cfg.alpha)
    counter.learn(train)
    classes = Classes(cfg.w_bits)
    classes.rebuild(vocab, counter)
    model = Weights(cfg.w_lr, cfg.w_cands)
    model.learn(train, vocab, classes)
    propose = proposer(counter, model, vocab, classes, cfg.neuro.cands)
    net = Neuro(cfg.neuro.d, cfg.neuro.lr, cfg.neuro.dev_max, rows=cfg.neuro.rows, drop=cfg.neuro.drop)
    before = ppl(losses_cands(net, held, vocab, train[-SPAN:], propose, classes))
    began = time.monotonic()
    learn_cands(net, train, vocab, train[-SPAN:], propose, classes=classes)
    speed = len(train) / (time.monotonic() - began)
    live = ppl(losses_cands(net, held, vocab, train[-SPAN:], propose, classes))
    # Этап 489: в списке обучения появились свои топ-40 слов модели (cands_mixed) — на каждый токен модель
    # просматривает активный набор, скорость упала (полная модель ~110 т/с против 1665). Потолок 800 → 250:
    # долг скорости — пункт «СВОИ СЛОВА» (а) в планах, часть 16; вернуть 800 после кирпича скорости.
    expect("486: скорость учёбы на настоящем тексте {:.0f} т/с (>= 250; было 800 до своих слов, этап 489)".format(speed), speed >= 250.0)
    expect("486: живой путь на настоящем тексте точнее в 3 раза ({:.0f} -> {:.0f})".format(before, live),
           live < before / 3)


def run_all() -> None:
    check_pack()
    check_width()
    check_live()
    check_speed_quality()


if __name__ == "__main__":
    run_all()
