# -*- coding: utf-8 -*-
"""Хранение Коры: сеть <-> файл своего формата (struct + zlib, без библиотек).

Файл stream.neuro (магия AGNINEU2, этап 486): размеры (d, шаг, потолок
отклонения), число шагов, входные строки (ключ признака + d полей по 8 байт),
выходные строки (номер слова + d полей), смещение; с этапа 493 далее —
глубина памяти состояния (число) и d строк матрицы R. Файл без матрицы
(старая модель) читается тоже: R остаётся свежей. Чужой формат, другое
d, шаг или потолок — False, и Кора остаётся новой (опыт прежнего размера не
переносится).

Кирпичики: dumps (кора -> сжатые байты), loads (байты, кора -> True/False),
save (папка, кора -> файл), load (папка, кора -> True/False).
"""
from __future__ import annotations

import struct
import zlib
from collections import deque
from pathlib import Path

from . import pack
from .net import Neuro

MAGIC = b"AGNINEU2"
NAME = "stream.neuro"
_HEAD = struct.Struct("<iddqii")   # d, lr, dev_max, steps, входных строк, выходных строк
_KEY = struct.Struct("<q")
_MEM = struct.Struct("<i")      # глубина памяти состояния (этап 493)


def _rows(out: bytearray, table: dict, width: int, keep: int) -> None:
    """Таблица «ключ -> упакованный вектор» -> байты."""
    for key, vec in table.items():
        out += _KEY.pack(key) + (vec & keep).to_bytes(width, 'little')


def dumps(net: Neuro) -> bytes:
    """Кора -> сжатые байты (таблицы приводятся к форме файла: поле за модулем 2^64)."""
    width = 8 * net.d
    keep = pack.mask(net.d)
    for table in (net.emb, net.out):
        for key, vec in table.items():
            table[key] = vec & keep
    net.bias &= keep
    out = bytearray(MAGIC + _HEAD.pack(net.d, net.lr, net.dev_max, net.steps,
                                       len(net.emb), len(net.out)))
    _rows(out, net.emb, width, keep)
    _rows(out, net.out, width, keep)
    out += (net.bias & keep).to_bytes(width, 'little')
    out += _MEM.pack(net.memory)
    for row in net.rec:                                   # память состояния: строки R (этап 493)
        out += (row & keep).to_bytes(width, 'little')
    return zlib.compress(bytes(out), 1)


def loads(data: bytes, net: Neuro) -> bool:
    """Байты -> кора; не та модель или битый файл -> False (кора не тронута)."""
    try:
        raw = zlib.decompress(data)
    except zlib.error:
        return False
    if not raw.startswith(MAGIC) or len(raw) < len(MAGIC) + _HEAD.size:
        return False
    d, lr, dev, steps, n_in, n_out = _HEAD.unpack_from(raw, len(MAGIC))
    if d != net.d or abs(lr - net.lr) > 1e-9 or abs(dev - net.dev_max) > 1e-9:
        return False
    width, keep = 8 * d, pack.mask(d)
    at = len(MAGIC) + _HEAD.size
    try:
        emb, out = {}, {}
        for _ in range(n_in):
            (key,) = _KEY.unpack_from(raw, at)
            at += _KEY.size
            emb[key] = int.from_bytes(raw[at:at + width], 'little')
            at += width
        for _ in range(n_out):
            (word,) = _KEY.unpack_from(raw, at)
            at += _KEY.size
            out[word] = int.from_bytes(raw[at:at + width], 'little')
            at += width
        bias = int.from_bytes(raw[at:at + width], 'little')
        at += width
    except struct.error:
        return False
    if at + _MEM.size <= len(raw):                      # память состояния (этап 493): файл с матрицей R
        (depth,) = _MEM.unpack_from(raw, at)            # модель определяет файл: R читается и в сеть, созданную без памяти
        at += _MEM.size
        if depth > 0 and at + width * d <= len(raw):
            net.rec = [pack.signed(int.from_bytes(raw[at + i * width:at + (i + 1) * width], 'little'), d)
                       for i in range(d)]
            net.memory = depth
            net.trace = deque(maxlen=depth)
            net.recT = pack.transpose(net.rec, d)
    net.reset()
    net._warmed = ((), 0)                             # другие веса: прогретое состояние устарело (этап 493)
    net.emb, net.out, net.bias, net.steps = emb, out, bias, steps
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
