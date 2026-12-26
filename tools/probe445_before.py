#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПРОБА 445 (ДО кода) — кандидаты ЯРУСА 3 экзамена ума.

Правило контура «экзамен ума» (docs/Экзамен ума.md): состав нового
яруса выбирается ЖИВЫМИ ЗАМЕРАМИ ДО кода (прецедент яруса 2, сессия
239, АКТ4). Эта проба — замер кандидатов яруса 3 по трём НОВЫМ
предметам (README наработок сессии 240 назвал направление: звук WAV
в папке опыта, многословные миры, длинные рассуждения):

- «звук»: файл опыта WAV учит сам; вопрос о звуке по ИМЕНИ;
- «миры»: совместная партия живой речью (многословные ходы мира);
- «рассуждение»: цепочка из 5 звеньев; обратный вопрос «что такое
  X» после изучения встречного факта о классе.

Каждая сцена — новое ОЗУ-состояние, живой оборот repl_turn (тот же
путь реплики, что у пользователя). Проба честная: без правок кода,
только измерение фактических способностей. Результаты — карта
слепоты для состава яруса 3: зелёные задачи тоже нужны (ярус обязан
мерить и то, что работает), красные — фронт будущих этапов.

Запуск: python tools/probe445_before.py
"""
from __future__ import annotations

import os
import struct
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import repl_turn  # noqa: E402

PASSED = 0
FAILED = 0


def _report(name: str, ok: bool, tail: str) -> None:
    global PASSED, FAILED
    mark = "[ OK ]" if ok else "[FAIL]"
    print("{} {} — {}".format(mark, name, tail[:160]))
    if ok:
        PASSED += 1
    else:
        FAILED += 1


def _fresh_state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _write_wav(path: Path, samples_8bit: bytes, rate: int = 8000) -> None:
    """Пишет минимальный WAV PCM 8 бит моно (свой декодер обязан взять)."""
    data_size = len(samples_8bit)
    header = b"RIFF" + struct.pack("<I", 36 + data_size) + b"WAVE"
    fmt = b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate,
                                rate, 1, 8)
    data = b"data" + struct.pack("<I", data_size)
    path.write_bytes(header + fmt + data + samples_8bit)


def _tone_samples(seconds: float, rate: int, amplitude: float,
                  pauses: bool) -> bytes:
    """Синтез: чистый тон amplitude (0…1) с паузами или без."""
    import math

    count = int(seconds * rate)
    out = bytearray()
    for i in range(count):
        window_quiet = pauses and (i // 1000) % 2 == 1
        if window_quiet:
            out.append(128)
        else:
            value = int(127.5 + amplitude * 127.5 * math.sin(
                2 * math.pi * 440 * i / rate))
            out.append(max(0, min(255, value)))
    return bytes(out)


def _sound_folder(pairs) -> Path:
    folder = Path(tempfile.mkdtemp(prefix="probe445_"))
    experience = folder / "опыт"
    experience.mkdir(parents=True)
    for name, samples in pairs:
        _write_wav(experience / name, samples)
    return folder


# ---------------------------------------------------------------------
# СЦЕНА А: звук — файл опыта учит сам (задача «файл учит» яруса 3).
# ---------------------------------------------------------------------
def scene_a() -> None:
    os.environ["AGI_DATA"] = str(_sound_folder([
        ("tolchee.wav", _tone_samples(1.6, 8000, 0.9, False)),
        ("shelpest.wav", _tone_samples(1.6, 8000, 0.1, True)),
    ]))
    state = _fresh_state()
    from agi.core import filefeed

    filefeed.read_new(state)
    reply = repl_turn("что происходит в звуке tolchee", state)
    flat = " ".join(str(reply).split()).lower()
    ok = "звук" in flat and ("сегмент" in flat or "окн" in flat
                            or "громк" in flat or "звуч" in flat
                            or "тиш" in flat or "пауз" in flat)
    _report("А: звук из файла — события по имени", ok, str(reply))


# ---------------------------------------------------------------------
# СЦЕНА Б: звук — класс по похожести (громкий ровный против тихого
# рваного) — аналог «что на картинке X» для слуха.
# ---------------------------------------------------------------------
def scene_b() -> None:
    folder = _sound_folder([
        ("gromkost_a.wav", _tone_samples(1.6, 8000, 0.9, False)),
        ("gromkost_b.wav", _tone_samples(1.6, 8000, 0.85, False)),
        ("tihii_a.wav", _tone_samples(1.1, 8000, 0.08, True)),
        ("tihii_b.wav", _tone_samples(1.1, 8000, 0.08, True)),
        ("gromkost_novyi.wav", _tone_samples(1.6, 8000, 0.95, False)),
    ])
    os.environ["AGI_DATA"] = str(folder)
    state = _fresh_state()
    from agi.core import filefeed

    filefeed.read_new(state)
    phrases = [
        "gromkost_a это гром", "gromkost_b это гром",
        "tihii_a это шёпот", "tihii_b это шёпот",
        "что в звуке gromkost_novyi",
    ]
    reply = ""
    for phrase in phrases:
        reply = repl_turn(phrase, state)
    flat = " ".join(str(reply).split()).lower()
    ok = "гром" in flat
    _report("Б: класс звука по похожести", ok, str(reply))


# ---------------------------------------------------------------------
# СЦЕНА В: миры — совместная партия живой речью; победа за 10 ходов.
# Старт (0,0), ягода (0,2), ключ (3,3), выход (3,0): «вперёд» = +row.
# Путь: вправо×2 → возьми → вперёд×3 → возьми → назад×3 → победа.
# ---------------------------------------------------------------------
def scene_c() -> None:
    state = _fresh_state()
    reply = repl_turn("поиграем вместе", state)
    flat = " ".join(str(reply).split()).lower()
    started = "парти" in flat and ("вместе" in flat or "ход" in flat)
    _report("В: начало совместной партии", started, str(reply))
    moves = ["вправо", "вправо", "возьми", "вперёд", "вперёд", "вперёд",
             "возьми", "назад", "назад", "назад"]
    finished_ok = False
    tail = ""
    for move in moves:
        reply = repl_turn(move, state)
        tail = str(reply)
        if "партия" in " ".join(tail.split()).lower() \
                and ("законч" in tail.lower() or "сыгран" in tail.lower()):
            finished_ok = True
            break
    _report("В: победа совместной партии за 10 ходов", finished_ok, tail)


# ---------------------------------------------------------------------
# СЦЕНА Г: рассуждение — цепочка из 5 звеньев.
# ---------------------------------------------------------------------
def scene_d() -> None:
    state = _fresh_state()
    for phrase in [
        "мырла это борт",
        "борт это вельд",
        "вельд это притча",
        "притча это повесть",
        "повесть это сказ",
    ]:
        repl_turn(phrase, state)
    reply = repl_turn("мырла", state)
    flat = " ".join(str(reply).split()).lower()
    ok = "сказ" in flat
    _report("Г: цепочка из 5 звеньев", ok, str(reply))


# ---------------------------------------------------------------------
# СЦЕНА Д: рассуждение — длинный вопрос по встречному факту о классе.
# «дарв это шарада» -> «что такое шарада» называет встречный факт;
# проверяем длиннее: два встречных факта, вопрос о втором классе.
# ---------------------------------------------------------------------
def scene_e() -> None:
    state = _fresh_state()
    reply = ""
    for phrase in ["дарв это шарада", "зул это шарада",
                   "что такое шарада"]:
        reply = repl_turn(phrase, state)
    flat = " ".join(str(reply).split()).lower()
    ok = ("дарв" in flat or "зул" in flat) and "шарад" in flat
    _report("Д: встречный факт о классе", ok, str(reply))


def main() -> None:
    print("=" * 72)
    print("ПРОБА 445 (ДО кода) — кандидаты яруса 3 экзамена ума")
    print("=" * 72)
    scene_a()
    scene_b()
    scene_c()
    scene_d()
    scene_e()
    print("-" * 72)
    print("ИТОГ: {} OK, {} FAIL".format(PASSED, FAILED))


if __name__ == "__main__":
    main()
