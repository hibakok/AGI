#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАМЕР 447 (ДО кода) — геометрия признаков звука на материале яруса 3.

Красная задача яруса 3 «класс по похожести (звук)»: два класса по
парам примеров (громкий ровный «гром» против тихого рваного «шёпот»),
свежий звук — вопрос «что в звуке ИМЯ». Замеряет, различимы ли
классы ЧИСЛАМИ существующих признаков (soundfeatures: сетка «время ×
громкость» + пауза/смена) — медицина до лекарства (прецедент пробы
444: скаляры bbox проектировались по замеру межклассовых/внутри-
классовых расстояний).

Проверяет ПЯТЬ свойств честного классификатора:

1. МЕЖКЛАССОВОЕ РАССТОЯНИЕ > ВНУТРИКЛАССОВОГО (средние по парам);
2. ближайший сосед свежего громкого звука — «гром» (не «шёпот»);
3. ближайший сосед свежего тихого рваного — «шёпот»;
4. инвариантность к длительности (гром 1.0 с против 1.6 с);
5. ЛОЖНАЯ ТРЕВОГА на пустом потоке (тишина без окон — None, а не
   нулевой вектор: тишина не опыт, то же правило у зрения).

Запуск: python tools/probe447_before.py
"""
from __future__ import annotations

import os
import shutil
import struct
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))


def _write_wav(path: Path, samples: bytes, rate: int = 8000) -> None:
    data_size = len(samples)
    header = b"RIFF" + struct.pack("<I", 36 + data_size) + b"WAVE"
    fmt = b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate, rate, 1, 8)
    data = b"data" + struct.pack("<I", data_size)
    path.write_bytes(header + fmt + data + samples)


def _tone(seconds: float, amplitude: float, pauses: bool = False,
          rate: int = 8000) -> bytes:
    import math

    count = int(seconds * rate)
    out = bytearray()
    for i in range(count):
        quiet = pauses and (i // 1000) % 2 == 1
        if quiet:
            out.append(128)
            continue
        value = int(127.5 + amplitude * 127.5 * math.sin(
            2 * math.pi * 440 * i / rate))
        out.append(max(0, min(255, value)))
    return bytes(out)


def _features_of_samples(samples: bytes):
    """Признаки честным путём: врем. папка + wav.listen + soundfeatures."""
    from agi.perception import soundfeatures, wav

    folder = Path(tempfile.mkdtemp(prefix="probe447_"))
    path = folder / "x.wav"
    _write_wav(path, samples)
    heard = wav.listen(path)
    feats = None
    if heard is not None:
        feats = soundfeatures.of_listened(heard.levels, heard.segments,
                                          heard.pauses)
    shutil.rmtree(folder, ignore_errors=True)
    return feats


def _dist(one, two) -> float:
    """Расстояние признаков: среднее |a-b| по координатам (та же
    валюта, что shape_distance зрения: среднее, не сумма)."""
    return sum(abs(a - b) for a, b in zip(one, two)) / len(one)


def main() -> None:
    louds = [_tone(1.6, 0.9), _tone(1.6, 0.85)]
    quiets = [_tone(1.1, 0.08, pauses=True), _tone(1.1, 0.08, pauses=True)]
    fresh_loud = _tone(1.6, 0.95)
    fresh_quiet = _tone(1.2, 0.05, pauses=True)
    loud_short = _tone(1.0, 0.9)

    vec_loud = [_features_of_samples(s) for s in louds]
    vec_quiet = [_features_of_samples(s) for s in quiets]
    vec_fresh_loud = _features_of_samples(fresh_loud)
    vec_fresh_quiet = _features_of_samples(fresh_quiet)
    vec_short = _features_of_samples(loud_short)

    if any(v is None for v in vec_loud + vec_quiet):
        print("FAIL: признаки не извлеклись")
        return

    # 1. Межклассовые и внутриклассовые расстояния.
    inter = _dist(vec_loud[0], vec_quiet[0])
    intra_loud = _dist(vec_loud[0], vec_loud[1])
    intra_quiet = _dist(vec_quiet[0], vec_quiet[1])
    print("межкласс (гром-шёпот):  {:.4f}".format(inter))
    print("внутрикласс гром:      {:.4f}".format(intra_loud))
    print("внутрикласс шёпот:     {:.4f}".format(intra_quiet))
    ok1 = inter > max(intra_loud, intra_quiet)
    print("[{}] 1. межкласс > внутрикласс".format(
        "OK" if ok1 else "FAIL"))

    # 2–4. Ближайшие соседи по средней векторов класса.
    def vote(vector):
        d_loud = min(_dist(vector, v) for v in vec_loud)
        d_quiet = min(_dist(vector, v) for v in vec_quiet)
        return ("гром", d_loud, d_quiet) if d_loud < d_quiet \
            else ("шёпот", d_quiet, d_loud)

    name, a, b = vote(vec_fresh_loud)
    print("[{}] 2. свежий гром -> {}: {:.4f} против {:.4f}".format(
        "OK" if name == "гром" else "FAIL", name, a, b))
    name, a, b = vote(vec_fresh_quiet)
    print("[{}] 3. свежий шёпот -> {}: {:.4f} против {:.4f}".format(
        "OK" if name == "шёпот" else "FAIL", name, a, b))
    name, a, b = vote(vec_short)
    print("[{}] 4. короткий гром -> {}: {:.4f} против {:.4f}".format(
        "OK" if name == "гром" else "FAIL", name, a, b))

    # 5. Пустой поток — None (тишина не опыт).
    empty = _features_of_samples(bytes(8000))
    print("[{}] 5. пустой поток -> None (тишина не опыт)".format(
        "OK" if empty is None else "FAIL"))

    # Приложение: сырые векторы (для проектирования порогов).
    for label, vec in [("гром-а", vec_loud[0]), ("гром-б", vec_loud[1]),
                       ("шёпот-а", vec_quiet[0]),
                       ("свежий гром", vec_fresh_loud)]:
        print("{}: {}".format(label, [round(x, 3) for x in vec]))


if __name__ == "__main__":
    main()
