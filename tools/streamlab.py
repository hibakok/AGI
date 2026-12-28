# -*- coding: utf-8 -*-
"""Лаборатория обучения Потока: кривая потери и перплексия на отложенном.

Главная мера прогресса к AGI в числах: умеет ли единая модель УЧИТЬСЯ
— потеря предсказания на тексте, который модель не видела (перплексия
e^потери). Корпус — процедурный разговор (вопросы и ответы о выдуманных
предметах: модель не может угадать ответ частотой) или файл --text.
Запуск: python tools/streamlab.py [--full] [--text файл] [--steps N]
"""
from __future__ import annotations

import argparse
import random
import sys
import time

from checklib import ROOT

sys.path.insert(0, str(ROOT))

from agi.stream import DEFAULT, TINY, Stream  # noqa: E402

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
    """Перплексия (e^средней потери) на свежих оборотах без шага обучения."""
    from agi.stream.tokens import END_ID
    from agi.stream.train import window_grads

    losses = []
    for _ in range(24):
        user, agent = dialogue(rng)
        stream.opt.zero()
        ids = ([1] + stream.vocab.encode(user) + [END_ID, 2]
               + stream.vocab.encode(agent) + [END_ID])
        losses.append(window_grads(stream.net, ids, stream.vocab,
                                   random.Random(1), stream.config.negatives))
    stream.opt.zero()          # градиенты замера не должны течь в следующий шаг
    return sum(losses) / len(losses)


def run(config, steps: int, every: int, text=None) -> None:
    """Учить steps оборотов (или окон файла), печатая потерю и перплексию."""
    rng = random.Random(4)
    stream = Stream(config)
    if text:
        words = text.split()
        stream.text(" ".join(words[:config.window]))
        stream.opt.zero()
        feed = lambda step: stream.text(" ".join(  # noqa: E731
            words[(step * config.window) % len(words):][:config.window]))[0]
    else:
        stream.turn(*dialogue(rng))
        stream.opt.zero()
        feed = lambda step: stream.turn(*dialogue(rng))  # noqa: E731
    began = time.monotonic()
    print("шаги  потеря(учёба)  перплексия(свежее)  т/с")
    for step in range(1, steps + 1):
        loss = feed(step)
        if step % every == 0 or step == steps:
            fresh = holdout(stream, random.Random(9))
            spent = time.monotonic() - began
            print("{:>5}  {:>13.3f}  {:>18.2f}  {:>6.0f}".format(
                step, loss, pow(2.718281828, fresh), stream.tokens / spent))


def main() -> None:
    """Аргументы: --full (полная модель), --text файл, --steps N."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--text")
    parser.add_argument("--steps", type=int, default=400)
    parser.add_argument("--every", type=int, default=100)
    args = parser.parse_args()
    text = None
    if args.text:
        with open(args.text, encoding="utf-8") as handle:
            text = handle.read()
    run(DEFAULT if args.full else TINY, args.steps, args.every, text)


if __name__ == "__main__":
    main()
