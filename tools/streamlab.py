# -*- coding: utf-8 -*-
"""Лаборатория обучения Потока: онлайновая потеря и перплексия на свежем.

Главная мера прогресса к AGI в числах: умеет ли единая модель УЧИТЬСЯ
— потеря предсказания на тексте, который модель не видела. Живая модель
с этапа 478 — СЧЁТ (agi/stream/counter.py), поэтому «свежее» честно по
построению: каждый токен предсказывается ДО того, как сосчитан
(онлайновая потеря). Дополнительно считается перплексия на отложенных
оборотах/окнах, которых модель не слышала. Корпус — процедурный разговор
(вопросы и ответы о выдуманных предметах) или файл --text (первые 90% —
учёба, последние 10% — отложенный кусок). Нейронная лаборатория (модули
model/train/bit*) меряется tools/bitlab.py.

Запуск: python tools/streamlab.py [--order 6] [--alpha 8] [--text файл]
       [--turns 2000] [--every 500]
"""
from __future__ import annotations

import argparse
import random
import sys
import time
from math import exp

from checklib import ROOT

sys.path.insert(0, str(ROOT))

from agi.stream import Stream  # noqa: E402
from agi.stream.config import Config  # noqa: E402

WORDS = ["кит", "сова", "тунва", "зорб", "клым", "нарва", "пёс", "гром",
         "лампа", "река", "тень", "пломб", "арка", "дым", "крот"]


def dialogue(rng: random.Random) -> tuple:
    """Один оборот процедурного разговора: вопрос и ответ с предметами."""
    subject, obj, place = rng.sample(WORDS, 3)
    kind = rng.randrange(4)
    if kind == 0:
        return ("что такое {}".format(subject), "{} это зверь из {}".format(subject, place))
    if kind == 1:
        return ("где живёт {}".format(subject), "{} живёт в {}".format(subject, place))
    if kind == 2:
        return ("чем питается {}".format(subject), "{} ест {}".format(subject, obj))
    return ("что ты знаешь про {}".format(subject), "{} живёт в и не ест {}".format(place, obj))


def holdout(stream: Stream, rng: random.Random) -> float:
    """Перплексия (e^средней потери) на свежих оборотах без учёта в счёт."""
    losses = []
    for _ in range(24):
        ids = [1] + stream.vocab.encode(dialogue(rng)[0]) + [3, 2] \
            + stream.vocab.encode(dialogue(rng)[1]) + [3]
        losses.append(stream.counter.loss(stream.counter.ctx, ids) / len(ids))
    return exp(sum(losses) / len(losses))


def run(config: Config, turns: int, every: int, text=None) -> None:
    """Учить обороты (или файл) и печатать онлайновую потерю, перплексию, скорость."""
    rng = random.Random(4)
    stream = Stream(config)
    began = time.monotonic()
    print("шаги  потеря(онлайн, свежее)  перплексия(отложенное)  т/с  узлы")
    if text:
        words = text.split()
        chunk = 4000
        for start in range(0, len(words), chunk):
            loss = stream.turn(" ".join(words[start:start + chunk]), "конец") or 0.0
            if (start // chunk + 1) % max(1, every // chunk) == 0 or start + chunk >= len(words):
                report(stream, loss, began, holdout(stream, random.Random(9)))
        return
    for step in range(1, turns + 1):
        loss = stream.turn(*dialogue(rng))
        if step % every == 0 or step == turns:
            report(stream, loss, began, holdout(stream, random.Random(9)))


def report(stream: Stream, loss: float, began: float, fresh: float) -> None:
    """Строка отчёта: шаги, онлайновая потеря, перплексия отложенного, скорость, узлы."""
    spent = time.monotonic() - began
    print("{:>5}  {:>22.3f}  {:>22.1f}  {:>6.0f}  {}".format(
        stream.steps, loss, fresh, stream.tokens / max(spent, 1e-9), stream.counter.nodes()))


def main() -> None:
    """Аргументы: --order, --alpha (счёт), --text файл, --turns, --every."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--order", type=int, default=6)
    parser.add_argument("--alpha", type=float, default=8.0)
    parser.add_argument("--text")
    parser.add_argument("--turns", type=int, default=2000)
    parser.add_argument("--every", type=int, default=500)
    args = parser.parse_args()
    text = None
    if args.text:
        with open(args.text, encoding="utf-8") as handle:
            text = handle.read()
    run(Config(order=args.order, alpha=args.alpha), args.turns, args.every, text)


if __name__ == "__main__":
    main()
