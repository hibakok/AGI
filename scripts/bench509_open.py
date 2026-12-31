# -*- coding: utf-8 -*-
"""Замер ОТКРЫТОГО СЛОВАРЯ (этап 509): одна Башня, один текст — два кодирования.

Зачем: прежде слово без номера превращалось в «неизвестное слово» (одна строка
Башни) — 20–30 % токенов русского текста были неразличимы. Теперь такое слово
режется на подслова (subwords.py). Перплексия на токен при разных кодированиях
НЕ сравнима (кусков больше, каждый дешевле), поэтому общая мера — БИТЫ НА СИМВОЛ
текста: сумма −log2 p всех целей удержанного отрезка, делённая на число символов
этого отрезка. Меньше — лучше.

Режимы (одна и та же Башня, тот же размер): open — текст кодируется Vocab.encode
(слова с номером + куски); rare — прежнее правило: слово без номера — один токен,
который для Башни лежит в строке «неизвестное слово» (ЕГО БИТЫ НЕСРАВНИМЫ: 39 %
токенов — «неизвестно», информация выброшена, предсказывать легко; приводится для
наглядности); kn — честная база: символьная n-грамма Кнезера–Нея (agi/stream/counter.py,
порядок 6) на том же тексте — моделирует весь текст, как и open. Учёба — окна ctx+1 по
первому проходу, один шаг Адама на окно, действующее правило (TOWER_LIVE).

Запуск: python3 scripts/bench509_open.py --corpus ФАЙЛ [--tokens 1000000] [--held 20000]
           [--modes open,rare] [--d 128 --layers 4 --heads 8 --dff 512]
Смещение разметки: оба режима учатся на ОДНОМ тексте (первые `tokens` СЛОВ текста)
и экзаменуются на одном отрезке (последние `held` символов); повышения слов — как в живой
программе (Vocab.count на порции).
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time
from array import array

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.stream.config import DEFAULT, Config  # noqa: E402
from agi.stream.subwords import SUB_BASE  # noqa: E402
from agi.stream.tokens import tokenize, Vocab  # noqa: E402
from agi.stream.transformer import Tower  # noqa: E402
from agi.stream.transformer.config import TOWER_LIVE  # noqa: E402


def encode(vocab: Vocab, text: str, mode: str) -> array:
    """Текст -> строки Башни: open — слова с номером и куски; rare — слово без номера одним токеном
    («неизвестное слово»). Как в живой программе: услышанные порции идут в Vocab.count — частые
    слова-кандидаты ПОВЫШАЮТСЯ в собственные номера (этап 484); повышенные (номер ≥ vocab_max)
    для Башни, как и в жизни, — «неизвестное слово»."""
    base, unknown = vocab.config.vocab_max, vocab.config.vocab_max + vocab.pieces.total()
    out, pending = [], []

    def flush() -> None:
        if pending:
            vocab.count(pending)
            out.extend(pending)
            del pending[:]

    for word in tokenize(text):
        index = vocab._ids.get(word)
        if index is None:
            index = vocab.id_of(word)
        if index in vocab._words:
            pending.append(index if index < base else unknown)
        elif mode == "open":
            pending.extend(base + i - SUB_BASE for i in vocab.pieces.encode(word))   # кусок -> строка Башни
            if vocab.pieces.hear() and vocab.pieces.heard % 100 == 0:
                vocab.pieces.learn(vocab._waiting)
        else:
            pending.append(unknown)
        if len(pending) >= 4096:
            flush()
    flush()
    return array("q", out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--tokens", type=int, default=1000000)
    ap.add_argument("--held", type=int, default=20000)
    ap.add_argument("--modes", default="open,rare")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    text = open(args.corpus, encoding="utf-8").read()
    split = len(text) - args.held
    train_text, held_text = text[:split], text[split:]
    words = tokenize(train_text)
    cut = sum(len(w) + 1 for w in words[:args.tokens])      # первые tokens СЛОВ (одинаковый текст для режимов)
    train_text = train_text[:cut]
    cfg = DEFAULT._replace(tower=TOWER_LIVE)
    ctx = cfg.tower.ctx
    rows = cfg.vocab_max + Vocab(cfg).pieces.total() + 1 + 4
    print("корпус: учёба %d симв., экзамен %d симв.; Башня %d строк" % (len(train_text), len(held_text), rows))
    for mode in args.modes.split(","):
        if mode == "kn":      # честная база: символьная n-грамма Кнезера–Нея того же проекта — моделирует ВЕСЬ текст
            from agi.stream.counter import Counter
            kn, began = Counter(6, 8.0, True), time.time()
            kn.learn([ord(c) for c in train_text])
            chars = [ord(c) for c in held_text]
            nats = sum(kn.loss(kn.hashes(chars[max(0, at - 6):at]), [chars[at]]) for at in range(1, len(chars)))
            print("kn    символьная Кнезер–Ней (порядок 6): БИТ/СИМВОЛ %.3f, %.0f с" % (nats / math.log(2) / len(held_text), time.time() - began))
            continue
        vocab = Vocab(cfg)
        began = time.time()
        train = encode(vocab, train_text, mode)
        held = encode(vocab, held_text, mode)
        enc = time.time() - began
        pieces = sum(1 for i in held if i >= cfg.vocab_max) / max(1, len(held))
        tw = Tower(rows, cfg.tower, seed=args.seed)
        began = time.time()
        steps = 0
        for at in range(0, len(train) - ctx, ctx):
            tw.step(train[at:at + ctx + 1])
            steps += 1
        spent = time.time() - began
        nats = 0.0
        lead = train[-ctx:] if len(train) >= ctx else train
        seq = array("q", lead) + held
        for at in range(ctx, len(seq)):
            window = seq[max(0, at - ctx):at + 1]          # до ctx входов + цель: последняя позиция окна
            tw.loss(window)
            nats += tw.pos_loss[len(window) - 2]        # потеря последней позиции окна = цель seq[at]
        bpc = nats / math.log(2) / max(1, len(held_text))
        print("%-5s токенов экзамена %d (куски %.0f%%), шагов %d, %.0f т/с, перплексия/токен %.1f, БИТ/СИМВОЛ %.3f, кодирование %.1f с, слияний %d" % (
            mode, len(held), 100 * pieces, steps, len(train) / max(spent, 1e-9), math.exp(nats / max(1, len(held))), bpc, enc, vocab.pieces.learned))


if __name__ == "__main__":
    main()
