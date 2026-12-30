# -*- coding: utf-8 -*-
"""Хранение сети «Внимание»: массивы ↔ файл (этап 495).

Кирпичик: вход — объект Attn и путь; выход — файл stream.attn (заголовок
JSON + сырые float32) и обратно; функция — сохранить и вернуть весь опыт
(вложения, проекции, скрытый слой, выход, моменты Адама, счётчик шагов) без
потерь. Чужой размер — ValueError (опыт модели другого размера не переносится —
как у Мотора и Потока).
"""
from __future__ import annotations

import json
import os
import zlib

from .attn import Attn, AttnConfig

ARRAYS = ("E", "Wkv", "Wq", "W", "U")


def dumps(m: Attn) -> bytes:
    """Внимание → байты (сжатые)."""
    head = json.dumps({"rows": m.rows, "cfg": list(m.cfg), "t": m.t}).encode("utf-8")
    body = b"".join(getattr(m, name).tobytes() for name in ARRAYS)
    return zlib.compress(len(head).to_bytes(4, "little") + head + body, 3)


def loads(data: bytes) -> Attn:
    """Байты → Внимание."""
    raw = zlib.decompress(data)
    n = int.from_bytes(raw[:4], "little")
    head = json.loads(raw[4:4 + n])
    m = Attn(head["rows"], AttnConfig(*head["cfg"]))
    m.t = head["t"]
    body = memoryview(raw)[4 + n:]
    pos = 0
    for name in ARRAYS:
        a = getattr(m, name)
        size = len(a) * 4
        del a[:]                                   # frombytes дописывает — сначала опустошить
        a.frombytes(body[pos:pos + size])
        pos += size
    return m


def save(path: str, m: Attn) -> None:
    """Записать Внимание в файл (через временный файл — порча не страшна)."""
    with open(path + ".tmp", "wb") as f:
        f.write(dumps(m))
    os.replace(path + ".tmp", path)


def load(path: str) -> Attn | None:
    """Прочитать Внимание из файла; нет файла или не того размера — None."""
    try:
        with open(path, "rb") as f:
            return loads(f.read())
    except (OSError, ValueError, KeyError, TypeError):
        return None
