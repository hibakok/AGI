#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""РАЗВЕДКА 445-Б (ДО кода) — последние кандидаты яруса 3.

Сцены первой разведки дали: совместная партия зелёная (победа
за 11 ходов живой речью), учение наблюдением зелёное (лучший
путь честно называет 11), класс звука по похожести — честно
красный (карта слепоты яруса 3). Здесь проверяем оставшиеся
кандидаты с НОВЫМ материалом (слова «вельд»/«притча» заняты
ярусом 2 — цепочка 5 звеньев получает свежие слова):

- «докажи X» после цепочки из 5 фактов (proofthink);
- «подскажи» в совместной партии — делиться ходом из опыта;
- «покажи похожее на <имя звука>» — кросс-модальный поиск после
  чтения WAV из папки опыта.

Запуск: python tools/explore445b_candidates.py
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
    print("{} {} — {}".format(mark, name, tail[:200]))
    if ok:
        PASSED += 1
    else:
        FAILED += 1


def _fresh_state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _write_wav(path: Path, samples: bytes, rate: int = 8000) -> None:
    import struct

    data_size = len(samples)
    header = b"RIFF" + struct.pack("<I", 36 + data_size) + b"WAVE"
    fmt = b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate,
                                rate, 1, 8)
    data = b"data" + struct.pack("<I", data_size)
    path.write_bytes(header + fmt + data + samples)


def _tone(seconds: float, rate: int, amplitude: float) -> bytes:
    import math

    count = int(seconds * rate)
    out = bytearray()
    for i in range(count):
        value = int(127.5 + amplitude * 127.5 * math.sin(
            2 * math.pi * 440 * i / rate))
        out.append(max(0, min(255, value)))
    return bytes(out)


def scene_proof() -> None:
    """«докажи X» после цепочки из 5 фактов (свежие слова)."""
    state = _fresh_state()
    for phrase in [
        "корвель это лунка",
        "лунка это жонка",
        "жонка это пелеста",
        "пелеста это дымка",
        "дымка это повесть",
    ]:
        repl_turn(phrase, state)
    reply = repl_turn("докажи корвель", state)
    flat = " ".join(str(reply).split()).lower()
    ok = "повесть" in flat and ("вывод" in flat or "докажу" in flat
                                or "доказательство" in flat
                                or "цепоч" in flat)
    _report("Д-2: «докажи» по цепочке 5 звеньев", ok, str(reply))


def scene_hint() -> None:
    """«подскажи» в совместной партии после победы (опыт человека)."""
    state = _fresh_state()
    repl_turn("поиграем вместе", state)
    moves = ["вправо", "вправо", "возьми", "вперёд", "вперёд",
             "вперёд", "вправо", "возьми", "влево", "влево", "влево"]
    for move in moves:
        repl_turn(move, state)
    reply = repl_turn("поиграем вместе", state)
    reply2 = repl_turn("подскажи", state)
    flat = " ".join(str(reply2).split()).lower()
    ok = ("опыт" in flat or "вперёд" in flat or "вправо" in flat
          or "ход" in flat) and "не знаю" not in flat
    _report("М-2: «подскажи» делится ходом из опыта", ok,
            str(reply2))


def scene_similar() -> None:
    """«покажи похожее на <имя звука>» после чтения WAV из опыта."""
    folder = Path(tempfile.mkdtemp(prefix="explore445b_"))
    experience = folder / "опыт"
    experience.mkdir(parents=True)
    _write_wav(experience / "shumkam.wav", _tone(1.2, 8000, 0.9))
    os.environ["AGI_DATA"] = str(folder)
    state = _fresh_state()
    from agi.core import filefeed

    filefeed.read_new(state)
    reply = repl_turn("покажи похожее на shumkam", state)
    flat = " ".join(str(reply).split()).lower()
    ok = "shumkam" in flat and ("похож" in flat or "звук" in flat)
    _report("З-2: «покажи похожее» видит звук из опыта", ok, str(reply))
    import shutil

    shutil.rmtree(folder, ignore_errors=True)


def main() -> None:
    print("=" * 72)
    print("РАЗВЕДКА 445-Б — последние кандидаты яруса 3")
    print("=" * 72)
    scene_proof()
    scene_hint()
    scene_similar()
    print("-" * 72)
    print("ИТОГ: {} OK, {} FAIL".format(PASSED, FAILED))


if __name__ == "__main__":
    main()
