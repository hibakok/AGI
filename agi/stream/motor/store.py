# -*- coding: utf-8 -*-
"""Хранение Мотор-сети: массивы ↔ файл (этап 494).

Кирпичик: вход — объект Motor и путь; выход — файл stream.motor (заголовок
JSON + сырые float32) и обратно; функция — сохранить и вернуть весь опыт
(веса, моменты Адама, счётчик шагов) без потерь. Чужой размер — ошибка
ValueError (опыт модели другого размера не переносится — как у Потока).
"""
from __future__ import annotations

import json
import zlib
from array import array
from typing import NamedTuple

from .net import Motor, MotorConfig


def dumps(m: Motor) -> bytes:
    """Мотор → байты (сжатые)."""
    head = json.dumps({"rows": m.rows, "cfg": list(m.cfg), "t": m.t}).encode("utf-8")
    body = b"".join(a.tobytes() for a in (m.E, m.W, m.U))
    return zlib.compress(len(head).to_bytes(4, "little") + head + body, 3)


def loads(data: bytes) -> Motor:
    """Байты → Мотор."""
    raw = zlib.decompress(data)
    n = int.from_bytes(raw[:4], "little")
    head = json.loads(raw[4:4 + n])
    cfg = MotorConfig(*head["cfg"])
    m = Motor(head["rows"], cfg)
    m.t = head["t"]
    body = memoryview(raw)[4 + n:]
    pos = 0
    for a in (m.E, m.W, m.U):
        size = len(a) * 4
        del a[:]                                   # frombytes дописывает — сначала опустошить
        a.frombytes(body[pos:pos + size])
        pos += size
    return m


def save(path: str, m: Motor) -> None:
    """Записать Мотор в файл (через временный файл — порча не страшна)."""
    data = dumps(m)
    with open(path + ".tmp", "wb") as f:
        f.write(data)
    import os
    os.replace(path + ".tmp", path)


def load(path: str) -> Motor | None:
    """Прочитать Мотор из файла; нет файла или не того размера — None."""
    try:
        with open(path, "rb") as f:
            return loads(f.read())
    except (OSError, ValueError, KeyError):
        return None
