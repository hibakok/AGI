# -*- coding: utf-8 -*-
"""Замер ВНИМАНИЯ на Моторе (этап 495): связывание на расстоянии + честный протокол Потока.

Протокол А (болезнь): индукционная головка — в потоке идут пары «ключ → значение»
(значение случайно в каждом примере), затем через случайное число пустых слов
повторяется ключ, и цель урока — значение этой пары. Запомнить пару нельзя,
помогает только связывание внутри окна. Расстояние от пары до вопроса — до 56
токенов: Мотор этапа 494 видит 8 токенов, внимание — 64. Мера — потеря цели по
полному словарю в зависимости от расстояния (случайное угадывание ≈ 4,1).

Протокол Б (честная мерка, как scripts/bench494_motor.py): корпус — документация
проекта; учёба на первых N токенах, экзамен на следующих H; словарь и частоты —
только по тексту учёбы; перплексия — по ПОЛНОМУ словарю (6000 слов + «редкое»);
рядом частотная база.

Экзамен — замороженный текст scripts/exam_holdout.txt (с этапа 497; прежние числа README —
экзамен на продолжении живой документации, несравним с текущим).
Запуск: python3 scripts/bench495_attn.py [--bind] [--sizes 20000,60000] [--held 600]
           [--ctx 64] [--heads 4] [--d 64] [--h 256] [--lr 0.002]
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys
import time
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.stream.config import DEFAULT  # noqa: E402
from agi.stream.motor.attn import Attn, AttnConfig  # noqa: E402
from agi.stream.motor.net import Motor, MotorConfig  # noqa: E402
from agi.stream.tokens import Vocab, tokenize  # noqa: E402

RARE = DEFAULT.vocab_max
FILLERS, KEYS, VALUES = 40, 30, 30


def rows_of(ids: list) -> array:
    return array("q", [i if i < RARE else RARE for i in ids])


def bind(models: dict, examples: int = 2500, seed: int = 7) -> None:
    """Протокол А (индукционная головка): в потоке идут пары «ключ → значение» (значение
    случайно в каждом примере — запомнить пару нельзя, помогает только связывание внутри
    окна), между парой и вопросом — случайное число пустых слов; вопрос — повтор ключа,
    цель урока — значение этой пары. Потеря цели ДО шага учёбы, по расстояниям."""
    rng = random.Random(seed)
    rows = FILLERS + KEYS + VALUES + 4
    buckets = [(1, 4), (5, 8), (9, 16), (17, 32), (33, 56)]
    stats = {name: [[0.0, 0] for _ in buckets] for name in models}
    for name, m in models.items():
        ctx_len = m.cfg.ctx
        for _ in range(examples):
            key = FILLERS + rng.randrange(KEYS)
            value = FILLERS + KEYS + rng.randrange(VALUES)
            gap = rng.randrange(0, 50)
            seq = [key, value] + [rng.randrange(FILLERS) for _ in range(gap)] + [key, value]
            seq = [rows - 4] * (ctx_len - 2) + seq
            for pos in range(ctx_len - 1, len(seq) - 1):
                ctx = array("q", seq[pos - ctx_len + 1:pos + 1])
                if pos + 1 == len(seq) - 1:           # вопрос: потеря ДО шага, затем учёба (как в жизни)
                    loss = m.loss_full(ctx, value)
                    dist = gap + 2
                    for b, (lo, hi) in enumerate(buckets):
                        if lo <= dist <= hi:
                            stats[name][b][0] += loss
                            stats[name][b][1] += 1
                            break
                m.step(ctx, seq[pos + 1])
        print(f"  {name}:")
        for b, (lo, hi) in enumerate(buckets):
            s, n = stats[name][b]
            print(f"    расстояние {lo:>2}–{hi:<2}: потеря цели {s / max(1, n):6.3f}  (примеров {n})")


def run(words: list, n: int, held: int, make) -> tuple[float, float, float]:
    train, exam = words[:n], tokenize(holdout())[:held]   # замороженный экзамен (этап 497): одно и то же между сессиями
    vocab = Vocab(DEFAULT)
    train_ids = vocab.encode(" ".join(train))
    vocab.count(train_ids)
    counts = [0] * (RARE + 1)
    for i in train_ids:
        counts[i if i < RARE else RARE] += 1
    total = sum(counts)
    priors = [math.log((c + 0.1) / (total + 0.1 * (RARE + 1))) for c in counts]
    m = make()
    m.set_priors(priors)
    m.set_counts(counts)
    seq = rows_of(train_ids)
    ctx_len = m.cfg.ctx
    t0 = time.process_time()
    for pos in range(ctx_len, len(seq)):
        m.step(array("q", seq[pos - ctx_len:pos]), seq[pos])
    speed = len(seq) / (time.process_time() - t0)
    full = seq[-ctx_len:] + rows_of(vocab.encode(" ".join(exam)))
    loss = base = 0.0
    for pos in range(ctx_len, len(full)):
        loss += m.loss_full(array("q", full[pos - ctx_len:pos]), full[pos])
        base -= math.log((counts[full[pos]] + 0.1) / (total + 0.1 * (RARE + 1)))
    return math.exp(loss / held), math.exp(base / held), speed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bind", action="store_true", help="протокол А: связывание на расстоянии")
    ap.add_argument("--sizes", default="20000,60000")
    ap.add_argument("--held", type=int, default=600)
    ap.add_argument("--ctx", type=int, default=64)
    ap.add_argument("--heads", type=int, default=4)
    ap.add_argument("--d", type=int, default=64)
    ap.add_argument("--h", type=int, default=256)
    ap.add_argument("--lr", type=float, default=0.002)
    args = ap.parse_args()
    from agi.stream.motor import ref
    print(f"двигатель: {'эталон Python' if ref.build()[1] else 'машинный код'}")
    if args.bind:
        rows = FILLERS + KEYS + VALUES + 4
        small = dict(negs=32, table=1 << 12)
        models = {"Мотор (окно 8)": Motor(rows, MotorConfig(dc=16, ctx=8, h=64, **small), [-math.log(rows)] * rows),
                  "Внимание (окно 64)": Attn(rows, AttnConfig(d=16, ctx=64, h=64, heads=2, **small), [-math.log(rows)] * rows)}
        for m in models.values():
            m.set_counts([1] * rows)
        bind(models)
        return
    attn = AttnConfig(d=args.d, ctx=args.ctx, h=args.h, heads=args.heads, lr=args.lr)
    motor = MotorConfig()
    words = tokenize(corpus())
    print(f"корпус: {len(words)} токенов; внимание d={args.d}, окно {args.ctx}, голов {args.heads}, h={args.h}, lr={args.lr}")
    for n in [int(s) for s in args.sizes.split(",")]:
        ppl, base, speed = run(words, n, args.held, lambda: Attn(RARE + 1, attn))
        print(f"учёба {n:>8} т: ВНИМАНИЕ {ppl:7.1f}  частотная база {base:7.1f}  ({ppl / base:.2f} базы)  скорость {speed:6.0f} т/с", flush=True)
        ppl, base, speed = run(words, n, args.held, lambda: Motor(RARE + 1, motor))
        print(f"учёба {n:>8} т: мотор    {ppl:7.1f}  частотная база {base:7.1f}  ({ppl / base:.2f} базы)  скорость {speed:6.0f} т/с", flush=True)


def corpus() -> str:
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from bench_stream import corpus as c
    return c()


def holdout() -> str:
    """Замороженный текст экзамена (этап 497): одно и то же между сессиями."""
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from bench_stream import holdout as h
    return h()


if __name__ == "__main__":
    main()
