#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Диагностика красной сцены 86 после скаляров этапа 444.

Сцена «сцены говорят обучаемыми пространствами» упала после
добавления скаляров bbox в вектор формы. Проба воспроизводит
сцену ЖИВЫМ оборотом (тот же материал, что stage86_check) и
печатает диагноз: длины векторов на каждом шаге, что говорят
проекция (guess_word) и мост (view), какие пометки собирает
cinemind. Только чтение и печать — код не меняется.
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402


def _hail(size: int, phase: int = 0) -> list:
    """«град» — светлые точки на тёмном (материал stage86)."""
    return [((240, 240, 250) if (r * 5 + c * 3 + phase) % 9 < 2
             else (70, 70, 90))
            for r in range(size) for c in range(size)]


def _fog(size: int, phase: int = 0) -> list:
    """«туман» — ровный серый с лёгкой рябью (материал stage86)."""
    return [((160 + (r + phase) % 3 * 10, 160, 150))
            for r in range(size) for c in range(size)]


def main() -> int:
    root = Path(tempfile.mkdtemp(prefix="probe86_"))
    op = root / "опыт"
    op.mkdir(parents=True)
    from agi.perception import ppm

    (op / "град1.ppm").write_bytes(ppm.build(16, 16, _hail(16)))
    (op / "град2.ppm").write_bytes(ppm.build(16, 16, _hail(16, phase=2)))
    (op / "туман1.ppm").write_bytes(ppm.build(16, 16, _fog(16)))
    (op / "туман2.ppm").write_bytes(ppm.build(16, 16, _fog(16, phase=1)))
    video = op / "явление"
    video.mkdir()
    for i in range(4):
        (video / "00{}.ppm".format(i)).write_bytes(
            ppm.build(16, 16, _hail(16, phase=i % 2)))
    for i in range(4):
        (video / "0{}.ppm".format(4 + i)).write_bytes(
            ppm.build(16, 16, _fog(16, phase=i % 2)))
    os.environ["AGI_DATA"] = str(root)
    from agi.core import filefeed
    from agi.core.state import AppState

    state = AppState(ram=True)
    report = filefeed.read_new(state)
    print("ЧТЕНИЕ ОПЫТА:", report[:120].replace("\n", " | "))

    # Длины векторов альбома и видеотеки.
    for name in state.album.names():
        vec = state.album.features(name)
        print("альбом {}: длина {}".format(name, len(vec)))
    for name in state.videolib.names():
        vecs = state.videolib.vectors(name)
        lens = sorted({len(v) for v in vecs})
        print("видео {}: кадров {}, длины векторов {}".format(
            name, len(vecs), lens))

    for phrase in ("град1 это град", "град2 это град",
                   "туман1 это туман", "туман2 это туман"):
        repl_turn(phrase, state)
    print("пары выучены")

    # Что говорят обучаемые пространства ДО вопроса.
    from agi.core import embedspace, embedvideo

    frames = embedvideo.scene_frames(state, "явление")
    print("кадры-представители сцен: {}".format(len(frames)))
    for i, fr in enumerate(frames):
        guess = embedspace.guess_word(state.embed, fr)
        seen = state.embed.vision.view(fr)
        top = seen[0] if seen else None
        print("сцена {}: длина {}, проекция {!r}, мост top {!r}".format(
            i, len(fr), guess, top))

    reply = repl_turn("что происходит в видео явление", state)
    print("\nОТВЕТ:\n{}\n".format(reply))
    print("ДИАГНОЗ: {}".format(
        "СМЫСЛ ЖИВ" if "в смысле" in str(reply) else
        ("ГЛАЗАМИ (мост жив, проекция молчит)" if "глазами" in str(reply)
         else "ОБА МОЛЧАТ")))
    shutil.rmtree(root, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
