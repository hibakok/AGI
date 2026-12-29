# -*- coding: utf-8 -*-
"""Хранение Коры: сеть <-> файл своего формата (struct + zlib, без библиотек).

Файл stream.neuro: магия, размеры (d, h, span, шаг, соперники, шаги),
число векторов, векторы (номер + d вещественных по 8 байт — без потерь точности), строки W и
смещение. Чужой формат или другие размеры — False, и Кора остаётся новой
(опыт прежнего размера не переносится — как у Глубины).

Кирпичики: dumps (кора -> сжатые байты), loads (байты, кора -> True/False),
save (папка, кора -> файл), load (папка, кора -> True/False).
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

from .net import Neuro

MAGIC = b"AGNINEU1"
NAME = "stream.neuro"
_HEAD = struct.Struct("<iiifii")   # d, h, span, lr, negatives(0), steps
_COUNT = struct.Struct("<i")
_KEY = struct.Struct("<q")


def dumps(net: Neuro) -> bytes:
    """Кора -> сжатые байты."""
    d, h = net.d, net.h
    row = struct.Struct("<%dd" % d)
    out = bytearray(MAGIC + _HEAD.pack(d, h, net.span, net.lr, 0, net.steps))
    out += _COUNT.pack(len(net.emb))
    for word, vector in net.emb.items():
        out += _KEY.pack(word) + row.pack(*vector)
    wide = struct.Struct("<%dd" % (net.span * d))
    for line in net.mix:
        out += wide.pack(*line)
    out += struct.Struct("<%dd" % h).pack(*net.bias)
    return zlib.compress(bytes(out), 1)


def loads(data: bytes, net: Neuro) -> bool:
    """Байты -> кора; не та модель или битый файл -> False (кора не тронута)."""
    try:
        raw = zlib.decompress(data)
    except zlib.error:
        return False
    if not raw.startswith(MAGIC) or len(raw) < len(MAGIC) + _HEAD.size:
        return False
    d, h, span, _lr, _neg, steps = _HEAD.unpack_from(raw, len(MAGIC))
    if (d, h, span) != (net.d, net.h, net.span):
        return False
    try:
        row = struct.Struct("<%dd" % d)
        at = len(MAGIC) + _HEAD.size
        (count,) = _COUNT.unpack_from(raw, at)
        at += _COUNT.size
        emb = {}
        for _ in range(count):
            (word,) = _KEY.unpack_from(raw, at)
            at += _KEY.size
            emb[word] = list(row.unpack_from(raw, at))
            at += row.size
        mix = []
        width = struct.Struct("<%dd" % (span * d))
        for _ in range(h):
            mix.append(list(width.unpack_from(raw, at)))
            at += width.size
        bias = list(struct.Struct("<%dd" % h).unpack_from(raw, at))
    except struct.error:
        return False
    net.emb, net.mix, net.bias, net.steps = emb, mix, bias, steps
    return True


def save(folder: Path, net: Neuro) -> None:
    """Записать кору в папку данных (атомарно: сначала временный файл)."""
    target = folder / NAME
    tmp = folder / (NAME + ".tmp")
    tmp.write_bytes(dumps(net))
    tmp.replace(target)


def load(folder: Path, net: Neuro) -> bool:
    """Прочитать кору из папки данных; нет файла или другая — False."""
    try:
        return loads((folder / NAME).read_bytes(), net)
    except OSError:
        return False
