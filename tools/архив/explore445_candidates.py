#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""РАЗВЕДКА 445 (ДО кода) — уточнение кандидатов яруса 3 (продолжение
probe445_before, сцены В-2/В-3/Б-2).

Первая проба дала факты и вскрыла две моих ошибки замера:

- сцена В: мой «путь к победе» был арифметически неверен, а гейт
  «законч/сыгран» — выдуман. Здесь путь вычислен кодом и сверен
  с миром ДО живого прогона (сцена В-2а), затем прогнан живьём (В-2б);
- сцена Б: «гром» совпал подстрокой «громкости» в честном ответе
  событий — НЕ выводом класса. Здесь честный гейт: класс «гром»
  в ответе на «что в звуке ИМЯ_НОВОЕ» после обучения пары классов
  (аналог «что на картинке X» у зрения).

Запуск: python tools/explore445_candidates.py
"""
from __future__ import annotations

import os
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
    print("{} {} — {}".format(mark, name, tail[:220]))
    if ok:
        PASSED += 1
    else:
        FAILED += 1


def _fresh_state():
    from agi.core.state import AppState

    return AppState(ram=True)


# Совместная партия «поляна»: старт (0,0), ягода (0,2), ключ (3,3),
# выход (3,0); «вперёд» = +row, «вправо» = +col. Путь к победе
# (вычислен и сверен кодом в сцене В-2а): вправо×2 (ягода) → возьми →
# вперёд×3 (к (3,2) мимо ключа? НЕТ — ключ (3,3)) → см. В-2а.
WIN_MOVES = [
    "вправо", "вправо", "возьми",           # (0,2) ягода в руках
    "вперёд", "вперёд", "вперёд", "вправо",  # (3,3) ключ
    "возьми",
    "влево", "влево", "влево",               # (3,0) выход — победа
]


def scene_v2() -> None:
    from agi.worlds import world as world_module

    game = world_module.World(position=(0, 0))
    trace = [game.position]
    for move in WIN_MOVES:
        game.act(move)
        trace.append(game.position)
    _report("В-2а: путь вычислен кодом и побеждает",
            game.finished and trace[-1] == (3, 0),
            "ходов {}, trace={}".format(len(WIN_MOVES), trace))
    state = _fresh_state()
    repl_turn("поиграем вместе", state)
    tail = ""
    won_live = False
    for move in WIN_MOVES:
        tail = str(repl_turn(move, state))
        flat = " ".join(tail.split()).lower()
        if "партия" in flat and ("законч" in flat or "сыгран" in flat
                                 or "побед" in flat):
            won_live = True
            break
    _report("В-2б: живая совместная партия доходит до победы",
            won_live, tail)


def scene_v3() -> None:
    state = _fresh_state()
    repl_turn("поиграем вместе", state)
    for move in WIN_MOVES:
        repl_turn(move, state)
    tail = str(repl_turn("как ты играешь", state))
    flat = " ".join(tail.split()).lower()
    ok = "10" in flat and ("путь" in flat or "парти" in flat)
    _report("В-3: учение наблюдением — лучший путь 10 после победы человека",
            ok, tail)


def _write_wav(path: Path, samples: bytes, rate: int = 8000) -> None:
    import struct

    data_size = len(samples)
    header = b"RIFF" + struct.pack("<I", 36 + data_size) + b"WAVE"
    fmt = b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate,
                                rate, 1, 8)
    data = b"data" + struct.pack("<I", data_size)
    path.write_bytes(header + fmt + data + samples)


def _tone(seconds: float, rate: int, amplitude: float,
          pauses: bool) -> bytes:
    import math

    count = int(seconds * rate)
    out = bytearray()
    for i in range(count):
        quiet = pauses and (i // 1000) % 2 == 1
        if quiet:
            out.append(128)
        else:
            value = int(127.5 + amplitude * 127.5 * math.sin(
                2 * math.pi * 440 * i / rate))
            out.append(max(0, min(255, value)))
    return bytes(out)


def scene_b2() -> None:
    folder = Path(tempfile.mkdtemp(prefix="explore445_"))
    experience = folder / "опыт"
    experience.mkdir(parents=True)
    for name, samples in [
        ("gromkost_a.wav", _tone(1.6, 8000, 0.9, False)),
        ("gromkost_b.wav", _tone(1.6, 8000, 0.85, False)),
        ("tihii_a.wav", _tone(1.1, 8000, 0.08, True)),
        ("tihii_b.wav", _tone(1.1, 8000, 0.08, True)),
        ("gromkost_novyi.wav", _tone(1.6, 8000, 0.95, False)),
    ]:
        _write_wav(experience / name, samples)
    os.environ["AGI_DATA"] = str(folder)
    state = _fresh_state()
    from agi.core import filefeed

    filefeed.read_new(state)
    reply = ""
    for phrase in ["gromkost_a это гром", "gromkost_b это гром",
                   "tihii_a это шёпот", "tihii_b это шёпот",
                   "что в звуке gromkost_novyi"]:
        reply = repl_turn(phrase, state)
    flat = " ".join(str(reply).split()).lower()
    # «громкости» (слово событий) — НЕ класс: вырезаем его, чтобы
    # «гром» остался только честным ответом классом.
    honest = flat.replace("громкости", "")
    ok = "гром" in honest and "вывод" in flat
    _report("Б-2: класс звука по похожести — честный гейт", ok,
            str(reply))
    import shutil

    shutil.rmtree(folder, ignore_errors=True)


def main() -> None:
    print("=" * 72)
    print("РАЗВЕДКА 445 — уточнение кандидатов яруса 3")
    print("=" * 72)
    scene_v2()
    scene_v3()
    scene_b2()
    print("-" * 72)
    print("ИТОГ: {} OK, {} FAIL".format(PASSED, FAILED))


if __name__ == "__main__":
    main()
