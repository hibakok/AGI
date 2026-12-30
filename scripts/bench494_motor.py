# -*- coding: utf-8 -*-
"""Замер Мотора по честному протоколу Потока (этап 494): экзамен — продолжение потока.

Протокол тот же, что scripts/bench_stream.py (этап 484): корпус — документация
проекта; учёба на первых N токенах, экзамен на следующих H; словарь и частоты —
только по тексту учёбы. Рядом частотная база (угадывание по частоте).
Перплексия — по ПОЛНОМУ словарю модели (6000 своих слов + класс «редкое»).

Запуск: python3 scripts/bench494_motor.py [--sizes 20000,60000] [--held 600]
           [--negs 128] [--lr 0.002] [--dc 32] [--ctx 8] [--h 256] [--exact]
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.stream.config import DEFAULT  # noqa: E402
from agi.stream.motor.net import Motor, MotorConfig  # noqa: E402
from agi.stream.tokens import Vocab, tokenize  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "scripts"))
from bench_stream import corpus, holdout  # noqa: E402

RARE = DEFAULT.vocab_max


def rows_of(ids: list) -> array:
    """Номера строк Мотора: своё слово — его номер, корзина — класс «редкое»."""
    return array("q", [i if i < RARE else RARE for i in ids])


def run(words: list, n: int, held: int, cfg: MotorConfig) -> tuple[float, float, float]:
    """Учеба на n токенах, экзамен на held; возврат — (перплексия Мотора, базы, т/с)."""
    train, exam = words[:n], tokenize(holdout())[:held]   # замороженный экзамен (этап 497): одно и то же между сессиями
    vocab = Vocab(DEFAULT)
    train_ids = vocab.encode(" ".join(train))
    vocab.count(train_ids)
    counts = [0] * (RARE + 1)
    for i in train_ids:
        counts[i if i < RARE else RARE] += 1
    total = sum(counts)
    priors = [math.log((c + 0.1) / (total + 0.1 * (RARE + 1))) for c in counts]
    m = Motor(RARE + 1, cfg, priors)
    m.set_counts(counts)
    seq = rows_of(train_ids)
    t0 = time.process_time()
    for pos in range(cfg.ctx, len(seq)):
        m.step(seq[pos - cfg.ctx:pos], seq[pos])
    speed = len(seq) / (time.process_time() - t0)
    full = seq[-cfg.ctx:] + rows_of(vocab.encode(" ".join(exam)))
    loss = base = 0.0
    for pos in range(cfg.ctx, len(full)):
        loss += m.loss_full(full[pos - cfg.ctx:pos], full[pos])
        base -= math.log((counts[full[pos]] + 0.1) / (total + 0.1 * (RARE + 1)))
    return math.exp(loss / held), math.exp(base / held), speed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", default="20000,60000")
    ap.add_argument("--held", type=int, default=600)
    ap.add_argument("--negs", type=int, default=128)
    ap.add_argument("--lr", type=float, default=0.002)
    ap.add_argument("--dc", type=int, default=32)
    ap.add_argument("--ctx", type=int, default=8)
    ap.add_argument("--h", type=int, default=256)
    ap.add_argument("--exact", action="store_true", help="точный режим (полный softmax)")
    args = ap.parse_args()
    cfg = MotorConfig(dc=args.dc, ctx=args.ctx, h=args.h, lr=args.lr, negs=0 if args.exact else args.negs)
    words = tokenize(corpus())
    from agi.stream.motor import ref
    print(f"корпус: {len(words)} токенов; мотор: {'эталон Python' if ref.build()[1] else 'машинный код'}; "
          f"режим {'точный' if args.exact else 'сэмплированный'}; {cfg.dc}x{cfg.ctx}, h={cfg.h}, lr={cfg.lr}")
    for n in [int(s) for s in args.sizes.split(",")]:
        ppl, base, speed = run(words, n, args.held, cfg)
        print(f"учёба {n:>8} т: Мотор {ppl:7.1f}  частотная база {base:7.1f}  "
              f"({ppl / base:.2f} базы)  скорость учёбы {speed:6.0f} т/с", flush=True)


if __name__ == "__main__":
    main()
