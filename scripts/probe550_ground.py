# -*- coding: utf-8 -*-
"""Проба этапа 550: заземлённый голос Башни — проверка ДО кода.

Зачем: голос обучаемой модели строился только по памяти разговора. Проверяется
гипотеза: если показать модели знание в контексте (<ф> факт ... <п> вопрос <к> <а>),
слабая модель отвечает копированием из контекса точнее, чем без него, и с большей
уверенностью на каждом слове — иначе заземление ничего не даёт и gates по
уверенности не отличают знание от лепета.

Вход: --tokens сколько токенов Википедии выучить (дамп части 0: копия /tmp/dump0.pkl
или выгрузка seekdump; иначе --corpus текстовый файл), --seconds бюджет учёбы, --d/--layers размеры.
Выход: для каждой пробы — продолжение без заземления и с заземлением, вероятность
каждого слова, минимальная (порог голоса) и средняя; потеря на отложенном хвосте.
Запуск: python3 scripts/probe550_ground.py [--tokens 600000] [--seconds 240]
"""
from __future__ import annotations

import argparse
import math
import os
import pickle
import sys
import time
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from agi.stream.config import DEFAULT  # noqa: E402
from agi.stream.tokens import AGENT_ID, END_ID, FILE_ID, USER_ID, Vocab, tokenize  # noqa: E402
from agi.stream.transformer import Tower  # noqa: E402
from agi.stream.transformer.config import TOWER_LIVE, TowerConfig  # noqa: E402
from agi.stream.transformer.speak import speak  # noqa: E402

RARE = DEFAULT.vocab_max


def corpus(tokens: int, path: str) -> list:
    """Слова корпуса: дамп (pickle) или текстовый файл — до tokens токенов."""
    if path:
        with open(path, encoding="utf-8") as handle:
            return tokenize(handle.read())[:tokens]
    import random
    from agi.core import seeker, seekdump  # noqa: E402 — дамп части 0: локальная копия или сеть (~60 МБ, 40 с)
    try:
        pages = pickle.load(open("/tmp/dump0.pkl", "rb"))
    except OSError:
        pages = seekdump.load(0, seeker.plain)
        pickle.dump(pages, open("/tmp/dump0.pkl", "wb"))
    random.Random(7).shuffle(pages)        # случайные страницы всей части: общий русский, не первая сотня статей
    words: list = []
    for page in pages:
        words.extend(tokenize(page))
        if len(words) >= tokens:
            break
    return words[:tokens]


def rows_of(vocab: Vocab, ids: list) -> array:
    return array("q", [i if i < RARE else RARE for i in ids])


def say(tw: Tower, vocab: Vocab, ctx: list, limit: int = 16) -> tuple:
    """Жадное продолжение контекста: (слова, вероятности, был ли конец)."""
    rows = rows_of(vocab, ctx)
    said, probs, ended = speak(tw, rows, limit, END_ID)
    return vocab.decode(said), probs, ended


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokens", type=int, default=600000)
    ap.add_argument("--seconds", type=float, default=240.0)
    ap.add_argument("--d", type=int, default=TOWER_LIVE.d)
    ap.add_argument("--layers", type=int, default=TOWER_LIVE.layers)
    ap.add_argument("--heads", type=int, default=TOWER_LIVE.heads)
    ap.add_argument("--dff", type=int, default=TOWER_LIVE.dff)
    ap.add_argument("--corpus", default="")
    ap.add_argument("--no-train", action="store_true")
    args = ap.parse_args()
    cfg = TowerConfig(d=args.d, layers=args.layers, heads=args.heads, dff=args.dff, ctx=TOWER_LIVE.ctx,
                      lr=TOWER_LIVE.lr, warmup=TOWER_LIVE.warmup, anneal=TOWER_LIVE.anneal)
    vocab = Vocab(DEFAULT)
    t0 = time.time()
    words = corpus(args.tokens + 20000, args.corpus)
    train_ids = vocab.encode(" ".join(words[:args.tokens]))
    # 5 % оборотов диалога из тех же предложений: «<п> фраза <к> <а> следующая фраза <к>» — формат разговора
    import random as _r
    rng = _r.Random(3)
    cut = 0
    while cut < len(train_ids) - 120:
        cut += rng.randint(18, 36)
        n = rng.randint(4, 9)
        turn = [USER_ID] + train_ids[cut:cut + n] + [END_ID, AGENT_ID] + train_ids[cut + n:cut + 2 * n] + [END_ID]
        if len(turn) < 32:
            train_ids[cut:cut + 2 * n] = turn
        cut += 2 * n + 10
    held = vocab.encode(" ".join(words[args.tokens:args.tokens + 4000]))
    print("корпус: {} токенов учёбы, {} отложенных; токенизация {:.1f} с".format(
        len(train_ids), len(held), time.time() - t0), flush=True)
    counts = [0] * (RARE + 1)
    for i in train_ids:
        counts[i if i < RARE else RARE] += 1
    total = sum(counts)
    priors = [math.log((c + 0.1) / (total + 0.1 * (RARE + 1))) for c in counts]
    tw = Tower(RARE + 1, cfg, priors, 0)
    seq = rows_of(vocab, train_ids)
    t0 = time.time()
    steps = 0
    end = t0 + args.seconds
    for s in range(cfg.ctx + 1, len(seq) + 1, cfg.ctx):
        if time.monotonic() > end:
            break
        tw.step_many([seq[s - cfg.ctx - 1:s]])
        steps += 1
    learned = steps * cfg.ctx
    print("учёба: {} шагов = {} токенов за {:.1f} с ({:.0f} т/с)".format(
        steps, learned, time.time() - t0, learned / max(1e-9, time.time() - t0)), flush=True)
    if steps == 0:
        return
    # отложенная потеря (последняя позиция каждого окна, полный словарь)
    full = seq[-cfg.ctx:] + rows_of(vocab, held)
    loss = 0.0
    n = 0
    for pos in range(cfg.ctx, len(full), 8):
        tw.loss(full[pos - cfg.ctx:pos + 1])
        loss += tw.pos_loss[cfg.ctx - 1]
        n += 1
    print("отложенная перплексия: {:.1f}".format(math.exp(loss / n)), flush=True)
    fact = ["ворона это птица", "кит это зверь", "киты дышат лёгкими"]
    talk = ["привет", "здравствуй я агни чем могу помочь", "кто ты", "я агни"]
    talk_ids = [USER_ID] + vocab.encode(talk[0]) + [END_ID, AGENT_ID] + vocab.encode(talk[1]) + [END_ID] \
        + [USER_ID] + vocab.encode(talk[2]) + [END_ID, AGENT_ID] + vocab.encode(talk[3]) + [END_ID]
    probes = [("ворона это птица?", "ворона это птица"),
              ("ворона это зверь?", "ворона это птица"),
              ("кто дышит лёгкими?", "киты дышат лёгкими"),
              ("что такое кит", "кит это зверь"),
              ("привет", ""),
              ("как дела", "")]
    for question, ground in probes:
        tail = [USER_ID] + vocab.encode(question) + [END_ID, AGENT_ID]
        base = (talk_ids + tail)[-cfg.ctx:]
        g_ids = [FILE_ID] + vocab.encode(ground) if ground else []
        grounded = (talk_ids + g_ids + tail)[-(cfg.ctx - 2):] if ground else base
        for name, ctx in (("без заземления", base), ("с заземлением ", grounded)):
            words_out, probs, ended = say(tw, vocab, ctx)
            inner = probs[1:] if len(probs) > 1 else probs
            print("{:<20} {:<16} p_min {:.2f} p_avg {:.2f} конец {} | {}".format(
                question, name, min(inner) if inner else 0.0,
                sum(probs) / max(1, len(probs)), "да" if ended else "нет",
                " ".join(words_out)[:90]), flush=True)


if __name__ == "__main__":
    main()
