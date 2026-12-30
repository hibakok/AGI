# -*- coding: utf-8 -*-
"""Замер МНОГОЯДЕРНОГО СНА ВНИМАНИЯ (этап 497): качество и скорость против одной нити.

Протокол — честная мерка этапа 495 (scripts/bench495_attn.py, протокол Б): корпус —
документация проекта; учёба на первых N токенах; экзамен — H токенов ЗАМОРОЖЕННОГО
текста scripts/exam_holdout.txt (одного и того же между сессиями; прежде экзамен
брали из живой документации, которую каждая сессия правит, — числа были несравнимы);
словарь и частоты — только по тексту учёбы; перплексия — по ПОЛНОМУ словарю. Один и тот же
токен выучивается ровно один раз обоими путями:
- одна нить (workers = 0): шаги подряд, как прежде;
- пул k работников: круг = каждому кусок из attnpool.POOL_TOKENS токенов, учатся
  параллельно, затем среднее весов (локальный SGD).
Мера: перплексия на экзамене (пул — не хуже), стена-время и токены/с (пул — кратно
больше на машинах со свободными ядрами). Перплексия одного прогона шумит (соперники
цели случайны) — поэтому каждый режим гоняется на нескольких зернах и сравниваются
СРЕДНИЕ.

Запуск: python3 scripts/bench497_pool.py [--sizes 20000,60000] [--held 600]
           [--workers 0,1,2] [--round 256] [--seeds 5,6,7]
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
from agi.stream.motor import attnpool  # noqa: E402
from agi.stream.motor.attn import Attn, AttnConfig  # noqa: E402
from agi.stream.tokens import Vocab, tokenize  # noqa: E402

RARE = DEFAULT.vocab_max


def rows_of(ids: list) -> array:
    return array("q", [i if i < RARE else RARE for i in ids])


def train_serial(m: Attn, seq: array) -> int:
    """Одна нить: каждый токен одним шагом. Возвращает число выученных токенов."""
    ctx_len = m.cfg.ctx
    for pos in range(ctx_len, len(seq)):
        m.step(array("q", seq[pos - ctx_len:pos]), seq[pos])
    return len(seq) - ctx_len


def train_pool(m: Attn, seq: array, workers: int, counts: list, seed: int) -> int:
    """Пул: круги «раздача -> параллельная учёба -> среднее весов». Возвращает число выученных токенов."""
    ctx_len, each = m.cfg.ctx, attnpool.POOL_TOKENS
    pool = attnpool.AttnPool(m, workers)
    cursor, learned = ctx_len, 0
    try:
        while cursor < len(seq):
            jobs, start = [], cursor
            for _ in range(pool.live()):
                if start >= len(seq):
                    break
                piece = seq[start - ctx_len:min(start + each, len(seq))]
                if len(piece) > ctx_len:
                    jobs.append(piece)
                start += each
            if not jobs:
                break
            pool.dispatch(m, [(piece, False) for piece in jobs], counts, 0, seed)
            seed += 1
            while True:
                results = pool.poll()
                if results is not None:
                    break
                time.sleep(0.001)
            parts = [r["weights"] for r in results if r is not None]
            if parts:
                attnpool.mean_into(m, parts, [r["touch"] for r in results if r is not None])
                m.t = sum(r["t"] for r in results if r) // len(parts)
            learned += sum(len(piece) - ctx_len for piece in jobs)
            cursor = start
    finally:
        pool.close()
    return learned


def exam(m: Attn, full: array, counts: list, total: int, held: int) -> tuple[float, float]:
    """Перплексия Внимания и частотная база на экзамене (полный словарь)."""
    ctx_len = m.cfg.ctx
    loss = base = 0.0
    for pos in range(ctx_len, len(full)):
        loss += m.loss_full(array("q", full[pos - ctx_len:pos]), full[pos])
        base -= math.log((counts[full[pos]] + 0.1) / (total + 0.1 * (RARE + 1)))
    return math.exp(loss / held), math.exp(base / held)


def run(words: list, n: int, held: int, cfg: AttnConfig, workers: int, seed: int) -> dict:
    train, exam_words = words[:n], tokenize(holdout())[:held]     # экзамен — замороженный текст, не живая документация
    vocab = Vocab(DEFAULT)
    train_ids = vocab.encode(" ".join(train))
    vocab.count(train_ids)
    counts = [0] * (RARE + 1)
    for i in train_ids:
        counts[i if i < RARE else RARE] += 1
    total = sum(counts)
    priors = [math.log((c + 0.1) / (total + 0.1 * (RARE + 1))) for c in counts]
    m = Attn(RARE + 1, cfg)
    m.set_priors(priors)
    m.set_counts(counts)
    random.seed(seed)
    seq = rows_of(train_ids)
    t0 = time.perf_counter()
    learned = train_serial(m, seq) if workers == 0 else train_pool(m, seq, workers, counts, seed)
    spent = time.perf_counter() - t0
    full = seq[-m.cfg.ctx:] + rows_of(vocab.encode(" ".join(exam_words)))
    ppl, base = exam(m, full, counts, total, held)
    return {"ppl": ppl, "base": base, "learned": learned, "spent": spent, "speed": learned / spent}


def corpus() -> str:
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from bench_stream import corpus as c
    return c()


def holdout() -> str:
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from bench_stream import holdout as h
    return h()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", default="20000,60000")
    ap.add_argument("--held", type=int, default=600)
    ap.add_argument("--workers", default="0,1,2", help="0 — одна нить; k — пул k работников")
    ap.add_argument("--round", type=int, default=attnpool.POOL_TOKENS, help="токенов на работника за круг")
    ap.add_argument("--seeds", default="5,6,7", help="зёрна случайных соперников (перплексия шумит)")
    ap.add_argument("--nomoments", action="store_true", help="работникам уходят только веса (моменты Адама свои)")
    ap.add_argument("--merge", default=attnpool.MERGE, choices=("sum", "mean"), help="сложение приростов или среднее весов")
    args = ap.parse_args()
    attnpool.POOL_TOKENS = args.round
    attnpool.SHARE_MOMENTS = not args.nomoments
    attnpool.MERGE = args.merge
    cfg = AttnConfig()
    words = tokenize(corpus())
    print(f"корпус: {len(words)} токенов; ядра процессора: {os.cpu_count()}; круг пула: {args.round} токенов на работника")
    for n in [int(s) for s in args.sizes.split(",")]:
        for workers in [int(w) for w in args.workers.split(",")]:
            name = "одна нить" if workers == 0 else f"пул {workers}"
            runs = [run(words, n, args.held, cfg, workers, seed) for seed in [int(x) for x in args.seeds.split(",")]]
            ppls = [r["ppl"] for r in runs]
            mean = sum(ppls) / len(ppls)
            base = sum(r["base"] for r in runs) / len(runs)
            speed = sum(r["speed"] for r in runs) / len(runs)
            each = " ".join(f"{p:.0f}" for p in ppls)
            print(f"учёба {n:>7} т | {name:8}: перплексия в среднем {mean:7.1f} (база {base:6.1f}, {mean / base:.2f} базы;"
                  f" по зёрнам {each}) | {speed:5.0f} т/с", flush=True)


if __name__ == "__main__":
    main()
