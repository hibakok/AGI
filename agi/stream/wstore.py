# -*- coding: utf-8 -*-
"""Хранение весов: клетки обучаемого взгляда на диск и обратно.

Файл data/stream.weights: заголовок (шаги, кандидаты, сдвиг «остального»,
его сумма квадратов, число клеток), число признаков, затем признаки —
ключ (8 байт), число клеток и клетки (номер 4 байта, вес 8, сумма
квадратов 8). Сжато zlib. Формат свой: одна запись — одна клетка, чтение —
один проход.

Кирпичики: dumps (веса -> байты), loads (байты -> веса или None), save
(папка, веса -> файл), load (папка, шаг, кандидаты -> веса или None).
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path
from typing import Optional

from .weights import Weights

NAME = "stream.weights"
MAGIC = b"AGNIWGT1"
HEAD = struct.Struct("<8sqBddq")
COUNT = struct.Struct("<I")
FEAT = struct.Struct("<qI")
CELL = struct.Struct("<Idd")


def dumps(model: Weights) -> bytes:
    """Веса -> сжатые байты."""
    buf = bytearray(HEAD.pack(MAGIC, model.steps, model.cands, model.other,
                              model.other_g, model.cells))
    buf += COUNT.pack(len(model.w))
    for feat, row in model.w.items():
        grow = model.g[feat]
        buf += FEAT.pack(feat, len(row))
        for c, value in row.items():
            buf += CELL.pack(c, value, grow.get(c, 0.0))
    return zlib.compress(bytes(buf), 1)   # скорость важнее степени сжатия: запись идёт во сне часто


def loads(data: bytes, lr: float, cands: int) -> Optional[Weights]:
    """Байты -> веса; чужой или битый файл — None."""
    try:
        raw = zlib.decompress(data)
        magic, steps, kept, other, other_g, cells = HEAD.unpack_from(raw, 0)
        if magic != MAGIC:
            return None
        model = Weights(lr, int(kept) or cands)
        at = HEAD.size
        (count,) = COUNT.unpack_from(raw, at)
        at += COUNT.size
        for _ in range(count):
            feat, size = FEAT.unpack_from(raw, at)
            at += FEAT.size
            row: dict = {}
            grow: dict = {}
            for _ in range(size):
                c, value, square = CELL.unpack_from(raw, at)
                at += CELL.size
                row[c] = value
                grow[c] = square
            model.w[feat] = row
            model.g[feat] = grow
        model.steps = int(steps)
        model.other, model.other_g = other, other_g
        model.cells = int(cells) or sum(len(row) for row in model.w.values())
        return model
    except (struct.error, zlib.error, ValueError):
        return None


def save(folder: Path, model: Weights) -> None:
    """Записать веса в папку данных (атомарно: сначала временный файл)."""
    target = folder / NAME
    tmp = folder / (NAME + ".tmp")
    tmp.write_bytes(dumps(model))
    tmp.replace(target)


def load(folder: Path, lr: float, cands: int) -> Optional[Weights]:
    """Прочитать веса из папки данных; нет файла или чужой — None."""
    try:
        return loads((folder / NAME).read_bytes(), lr, cands)
    except OSError:
        return None
