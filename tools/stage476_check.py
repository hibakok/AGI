# -*- coding: utf-8 -*-
"""Проверки этапа 476 — фоновая учёба Потока и двоичная арифметика.

Глубокие проверки кирпичиков без запуска программы (ОЗУ, секунды):
подсчёт битов и упаковка знаков; двоичное умножение совпадает с
вещественным эталоном знаков (строки и столбцы) и быстрее вещественного;
шаг фоновой учёбы молчит без опыта и помнит историю в пределах потолка;
рабочий поток учится в паузе, останавливается по реплике, не мешает
обороту и завершается при прощании; счётчик фоновых шагов переживает
запись. Запуск: selfcheck --stages 476.
"""
from __future__ import annotations

import random
import time
from operator import mul

from checklib import ROOT, expect, repl_learn  # noqa: F401 — ROOT: путь репозитория

from agi.stream import TINY, Stream, binary

WORDS = ["кот", "пёс", "дом", "вода", "солнце", "бегать", "прыгать", "и", "в", "на"]


def _feed(stream: Stream, count: int, seed: int) -> None:
    """Напитать поток оборотами из слов-материала (малая модель)."""
    rng = random.Random(seed)
    for _ in range(count):
        stream.turn(" ".join(rng.choice(WORDS) for _ in range(8)),
                    " ".join(rng.choice(WORDS) for _ in range(6)))


def check_bits() -> None:
    """Подсчёт битов и упаковка знаков."""
    expect("476 подсчёт битов: 0, 13, 255, 2^70−1",
           (binary.popcount(0), binary.popcount(13), binary.popcount(255),
            binary.popcount((1 << 70) - 1)) == (0, 3, 8, 70))
    expect("476 упаковка: бит i = 1, когда число ≥ 0",
           binary.pack([1.0, -1.0, 0.0, -0.5, 2.0]) == 0b10101)


def check_matvec() -> None:
    """Двоичное умножение равно вещественному эталону знаков."""
    rng = random.Random(476)
    for size in (8, 64):
        rows = [[rng.uniform(-1.0, 1.0) for _ in range(size)] for _ in range(size)]
        x = [rng.uniform(-1.0, 1.0) for _ in range(size)]
        packed_x = binary.pack(x)
        signs = binary.sign_rows(rows)
        sx = [1.0 if value >= 0 else -1.0 for value in x]
        rows_ref = [sum(map(mul, row, sx)) for row in signs]
        cols_ref = [sum(signs[i][j] * sx[i] for i in range(size)) for j in range(size)]
        expect("476 двоичное умножение: строки d={} равны знакам".format(size),
               binary.matvec(binary.pack_rows(rows), packed_x, size) == rows_ref)
        expect("476 двоичное умножение: столбцы d={} равны знакам".format(size),
               binary.matvec(binary.pack_cols(rows), packed_x, size) == cols_ref)
        expect("476 скалярное произведение: d={} равно знакам".format(size),
               binary.dot_packed(binary.pack(rows[0]), packed_x, size) == rows_ref[0])


def check_binary_speed() -> None:
    """Двоичное умножение быстрее вещественного (d=128, запас для CI)."""
    rng = random.Random(7)
    size = 128
    rows = [[rng.uniform(-1.0, 1.0) for _ in range(size)] for _ in range(size)]
    x = [rng.uniform(-1.0, 1.0) for _ in range(size)]
    packed_rows, packed_x = binary.pack_rows(rows), binary.pack(x)
    began = time.perf_counter()
    for _ in range(5):
        [sum(map(mul, row, x)) for row in rows]
    float_spent = time.perf_counter() - began
    began = time.perf_counter()
    for _ in range(5):
        binary.matvec(packed_rows, packed_x, size)
    binary_spent = time.perf_counter() - began
    expect("476 скорость: двоичное умножение d=128 не медленнее 2x вещественного",
           binary_spent * 2 < float_spent,
           "{:.1f}x".format(float_spent / max(binary_spent, 1e-9)))


def check_replay() -> None:
    """Шаг фоновой учёбы: без опыта молчит; история в пределах потолка."""
    fresh = Stream(TINY)
    expect("476 фон без опыта: шаг молчит", fresh.replay_step() is None
           and fresh.background_steps == 0)
    fresh._remember(list(range(200000)))
    fresh._remember(list(range(200000)))
    expect("476 история опыта: не длиннее потолка HISTORY",
           len(fresh.history) <= 65536 and len(fresh.history) >= 65535)


def check_background() -> None:
    """Рабочий поток: учится в паузе, останавливается, не мешает обороту."""
    stream = Stream(TINY)
    _feed(stream, 30, 476)
    before = stream.steps
    worker = stream.background
    expect("476 фон: до разрешения поток не создан", not worker.alive())
    worker.resume()
    deadline = time.monotonic() + 4.0
    while worker.steps < 3 and time.monotonic() < deadline:
        time.sleep(0.02)
    worker.pause()
    expect("476 фон: в паузе сделаны шаги обучения", worker.steps >= 3
           and stream.background_steps == worker.steps and stream.steps > before)
    expect("476 фон: после паузы модель свободна (поток жив, аварий нет)",
           worker.alive() and worker.error is None and worker._idle.is_set())
    forecast = stream.forecast(stream.context("кот"))
    expect("476 фон: предсказание после паузы работает", forecast is not None)
    stream.turn("кот бегает в доме", "да")
    expect("476 фон: оборот после паузы учится", stream.loss is not None)
    worker.stop()
    expect("476 фон: поток завершён при прощании", not worker.alive())
    expect("476 строка состояния называет фоновые шаги",
           "в паузах между репликами {}".format(worker.steps) in stream.status_line())
    expect("476 статистика: фоновые шаги входят в запись",
           stream._stats()["background_steps"] == worker.steps)


def check_live() -> None:
    """Живой путь: швы паузы диалога не мешают обороту."""
    from agi.console import repl  # noqa: F401 — живой путь подключён
    from agi.core import streammind
    from agi.core.state import AppState

    state = AppState(ram=True)
    _feed(state.stream, 20, 7)
    streammind.background_resume(state)
    deadline = time.monotonic() + 3.0
    while state.stream.background.steps < 2 and time.monotonic() < deadline:
        time.sleep(0.02)
    streammind.background_pause(state)
    reply = repl_learn("привет", state)
    expect("476 живой оборот: после фоновой учёбы ответ есть",
           bool(reply) and state.stream.background.alive())
    streammind.farewell(state)
    expect("476 прощание: фоновая учёба остановлена",
           not state.stream.background.alive())


def run_all() -> None:
    """Все проверки этапа 476 (от кирпичиков к живому обороту)."""
    check_bits()
    check_matvec()
    check_binary_speed()
    check_replay()
    check_background()
    check_live()
