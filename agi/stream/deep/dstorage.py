# -*- coding: utf-8 -*-
"""Хранение Глубины: сеть <-> файл своего формата (без JSON и сторонних библиотек).

Файл stream.deep: заголовок, β и счётчики, слои (столбцы и строки клеток
по 16 бит), коды токенов, строки головки. Чужой формат или другие размеры —
False, и сеть остаётся новой (опыт прежнего размера не переносится).

Кирпичики: save (папка, сеть -> файл), load (папка, сеть -> True/False).
"""
from __future__ import annotations

import struct
from pathlib import Path

from .bits import spread
from .net import DeepNet

MAGIC = b"AGNIDEEP1"
NAME = "stream.deep"
_HEAD = struct.Struct("<diii")   # β, шаги, перевороты, число слоёв
_ITEM = struct.Struct("<iii")     # n_in, n_out, radix
_KEY = struct.Struct("<i")


def save(folder: Path, net: DeepNet) -> None:
    """Записать сеть в папку данных."""
    for layer in net.layers:        # устаревшие таблицы — пересобрать: чтение вернёт ту же сеть
        if layer.stale:
            layer.rebuild()
            layer.stale = False
    out = bytearray(MAGIC)
    out += _HEAD.pack(net.beta, net.steps, net.flips, len(net.layers))
    for layer in net.layers:
        out += _ITEM.pack(layer.n_in, layer.n_out, layer.forward_lut.radix)
        out += b"".join(cell.to_bytes(2 * layer.n_out, "little") for cell in layer.colp)
        out += b"".join(cell.to_bytes(2 * layer.n_in, "little") for cell in layer.colt)
    out += _rows(net.codes)
    out += _rows(net.head)
    (folder / NAME).write_bytes(bytes(out))


def load(folder: Path, net: DeepNet) -> bool:
    """Прочитать сеть из папки данных; не та модель -> False (сеть не тронута)."""
    try:
        raw = (folder / NAME).read_bytes()
    except OSError:
        return False
    if not raw.startswith(MAGIC) or len(raw) < len(MAGIC) + _HEAD.size:
        return False
    beta, steps, flips, count = _HEAD.unpack_from(raw, len(MAGIC))
    at = len(MAGIC) + _HEAD.size
    if count != len(net.layers):
        return False
    layers = []
    for layer in net.layers:
        n_in, n_out, radix = _ITEM.unpack_from(raw, at)
        at += _ITEM.size
        need = 2 * n_in * n_out * 2
        if (n_in, n_out, radix) != (layer.n_in, layer.n_out, layer.forward_lut.radix) or len(raw) < at + need:
            return False
        colp = [int.from_bytes(raw[p:p + 2 * n_out], "little") for p in range(at, at + 2 * n_in * n_out, 2 * n_out)]
        colt = [int.from_bytes(raw[p:p + 2 * n_in], "little") for p in range(at + 2 * n_in * n_out, at + need, 2 * n_in)]
        layers.append((colp, colt))
        at += need
    try:
        codes, at = _read_rows(raw, at, net.n_e)
        head, at = _read_rows(raw, at, net.width)
    except (IndexError, struct.error):
        return False
    for layer, (colp, colt) in zip(net.layers, layers):
        layer.colp, layer.colt = colp, colt
        layer.A = [0] * layer.n_out
        layer.N = [0] * layer.n_out
        layer.prev = layer.prev_n = None
    net.codes.packed, net.codes.wideb = codes, {k: spread(v, net.n_e) for k, v in codes.items()}
    net.head.packed, net.head.wideb = head, {k: spread(v, net.width) for k, v in head.items()}
    net.beta, net.steps, net.flips = beta, steps, flips
    net.rebuild_all()
    return True


def _rows(rows) -> bytes:
    """Строки набора: счёт и пары «ключ, биты»."""
    out = bytearray(_KEY.pack(len(rows.packed)))
    for key, value in rows.packed.items():
        out += _KEY.pack(key)
        out += value.to_bytes(rows.n // 8, "little")
    return bytes(out)


def _read_rows(raw: bytes, at: int, bits: int) -> tuple:
    count = _KEY.unpack_from(raw, at)[0]
    at += _KEY.size
    size = bits // 8
    table = {}
    for _ in range(count):
        key = _KEY.unpack_from(raw, at)[0]
        at += _KEY.size
        table[key] = int.from_bytes(raw[at:at + size], "little")
        at += size
    return table, at
