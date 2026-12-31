# -*- coding: utf-8 -*-
"""Замер ГЛУБОКОГО ПОТОКА (этап 498): честный протокол Потока — как у Внимания (bench495).

Корпус — документация проекта; учёба на первых N токенах ОКНАМИ по ctx токенов (все позиции
окна учатся одним шагом), экзамен на следующих 600 токенах замороженного текста
(scripts/exam_holdout.txt): для каждой позиции — окно из ctx предыдущих токенов, потеря
последней позиции по ПОЛНОМУ словарю (6000 слов + «редкое»). Рядом — частотная база.
Сравнивать с bench495_attn.py / bench494_motor.py (тот же экзамен, та же перплексия).

Другой корпус (этап 507): --corpus ФАЙЛ — учить на токенах текстового файла, экзамен —
последние `held` токенов ТОГО ЖЕ файла (никогда не в учёбе); --marks 500000,1000000 —
учить ОДИН раз до наибольшей отметки и мерить в каждой (прежде на каждый размер учили
заново, а документации хватает только на 1,2 млн токенов).

Запуск: python3 scripts/bench498_tower.py [--d 128] [--layers 4] [--heads 8] [--dff 512]
           [--ctx 128] [--lr 0.001] [--sizes 20000,60000] [--held 600] [--seed 0] [--accum 1]
           [--decay 0] [--cycle 0] [--floor 0.1] [--anneal 0] [--corpus ФАЙЛ] [--marks 300000,1000000]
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
from agi.stream.transformer import Tower  # noqa: E402
from agi.stream.transformer.config import TowerConfig  # noqa: E402
from agi.stream.tokens import Vocab  # noqa: E402

RARE = DEFAULT.vocab_max
LINE = "учёба %8d т: БАШНЯ %7.1f  частотная база %7.1f  (%.2f базы)  скорость %6.0f т/с"


def rows_of(ids: list) -> array:
    return array("q", [i if i < RARE else RARE for i in ids])


def run(words: list, n: int, held: int, cfg: TowerConfig, seed: int, marks=None,
        exam_words=None, report=None, accum: int = 1) -> list:
    """Учёба на первых n токенах words (окнами по ctx, все позиции шагом) и экзамен на held
    токенах exam_words (нет — замороженный текст документации): для каждой позиции — окно из
    ctx предыдущих токенов, потеря последней позиции по ПОЛНОМУ словарю. marks — учить один
    раз до n и мерить в каждой отметке (иначе одна мера после n); report — печать строки отметки сразу (долгий
    замер не молчит до конца). Частотная база — счёт слов,
    увиденных к моменту меры. -> [(токенов учёбы, перплексия Башни, база, скорость т/с)]."""
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from bench_stream import corpus as _c, holdout as _h  # noqa: F401 — проверка импорта
    exam = list(exam_words) if exam_words is not None else _tokenize(_h())[:held]
    vocab = Vocab(DEFAULT)
    train_ids = vocab.encode(" ".join(words[:n]))
    total_counts = [0] * (RARE + 1)
    for i in train_ids:
        total_counts[i if i < RARE else RARE] += 1
    total = sum(total_counts)
    priors = [math.log((c + 0.1) / (total + 0.1 * (RARE + 1))) for c in total_counts]
    tw = Tower(RARE + 1, cfg, priors, seed)
    seq = rows_of(train_ids)
    full = seq[-cfg.ctx:] + rows_of(vocab.encode(" ".join(exam)))
    exam_rows = full[cfg.ctx:]
    counts = [0] * (RARE + 1)                 # счёт слов, увиденных к текущей отметке
    todo = sorted(m for m in (marks or [n]) if 0 < m <= n)

    def measure(seen: int) -> tuple:
        """Потеря экзамена (последняя позиция каждого окна) и частотная база на увиденных к моменту словах."""
        loss = 0.0
        for pos in range(cfg.ctx, len(full)):
            tw.loss(full[pos - cfg.ctx:pos + 1])
            loss += tw.pos_loss[cfg.ctx - 1]
        base = -sum(math.log((counts[r] + 0.1) / (seen + 0.1 * (RARE + 1))) for r in exam_rows)
        ppl, base = math.exp(loss / held), math.exp(base / held)
        return seen, ppl, base, ppl / base, seen / (time.process_time() - t0)

    out = []
    t0 = time.process_time()
    pending = []                                           # накопление градиента (этап 508): accum окон — один шаг
    for s in range(cfg.ctx + 1, len(seq) + 1, cfg.ctx):     # окно: ctx входов + ctx целей (этап 499)
        window = seq[s - cfg.ctx - 1:s]
        pending.append(window)
        for i in window[:-1]:
            counts[i] += 1
        if len(pending) >= accum:
            tw.step_many(pending)
            pending = []
        if todo and s - 1 >= todo[0]:
            todo.pop(0)
            row = measure(s - 1)
            out.append(row)
            if report:
                report(row)
    if pending:
        tw.step_many(pending)
    if todo:                                                # отметка на границе корпуса (последнее окно её не достаёт)
        row = measure(len(seq))
        out.append(row)
        if report:
            report(row)
    return out


def _tokenize(text: str) -> list:
    from agi.stream.tokens import tokenize
    return tokenize(text)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--d", type=int, default=128)
    ap.add_argument("--layers", type=int, default=4)
    ap.add_argument("--heads", type=int, default=8)
    ap.add_argument("--dff", type=int, default=512)
    ap.add_argument("--ctx", type=int, default=128)
    ap.add_argument("--lr", type=float, default=0.001)
    ap.add_argument("--sizes", default="20000,60000")
    ap.add_argument("--held", type=int, default=600)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--decay", type=float, default=0.0)      # весовой распад AdamW (этап 499)
    ap.add_argument("--cycle", type=int, default=0)          # шагов в круге спуска (0 — постоянный шаг)
    ap.add_argument("--floor", type=float, default=0.1)      # нижняя граница шага внутри круга (доля lr)
    ap.add_argument("--anneal", type=int, default=0)          # пожизненный спад: после N шагов множитель √(N/t) (этап 508)
    ap.add_argument("--accum", type=int, default=1)            # окон в одном шаге Адама — накопление градиента (этап 508)
    ap.add_argument("--corpus", default="")                  # текстовый файл вместо документации (этап 507)
    ap.add_argument("--marks", default="")                   # отметки учёбы одним прогоном (этап 507)
    args = ap.parse_args()
    words, exam_words = _tokenize(corpus_text(args.corpus)), None
    if args.corpus:
        words, exam_words = words[:-args.held], words[-args.held:]
    cfg = TowerConfig(d=args.d, layers=args.layers, heads=args.heads, dff=args.dff, ctx=args.ctx, lr=args.lr,
                      decay=args.decay, cycle=args.cycle, lr_floor=args.floor,
                      anneal=args.anneal)
    print("ГЛУБОКИЙ ПОТОК d=%d слоёв=%d голов=%d dff=%d окно=%d lr=%g распад=%g круг=%d пол=%g спад=%d; корпус %s: %d токенов" % (
        args.d, args.layers, args.heads, args.dff, args.ctx, args.lr, args.decay, args.cycle, args.floor, args.anneal,
        args.corpus or "документация", len(words)), flush=True)
    marks = [int(m) for m in args.marks.split(",")] if args.marks else None
    if marks:
        run(words, min(len(words), max(marks)), args.held, cfg, args.seed, marks, exam_words,
            report=lambda row: print(LINE % row, flush=True), accum=max(1, args.accum))
        return
    for n in [int(s) for s in args.sizes.split(",")]:
        print(LINE % run(words, n, args.held, cfg, args.seed)[0], flush=True)


def corpus_text(path: str) -> str:
    """Текст корпуса: файл по пути (пустой путь — документация проекта, как прежде)."""
    if not path:
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        from bench_stream import corpus
        return corpus()
    with open(path, encoding="utf-8") as f:
        return f.read()


if __name__ == "__main__":
    main()
