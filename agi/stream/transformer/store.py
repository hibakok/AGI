# -*- coding: utf-8 -*-
"""Хранение Глубокого Потока: массивы ↔ файл (этап 498).

Кирпичик: вход — объект Tower и путь; выход — файл stream.tower (заголовок
JSON + сырые float32) и обратно; функция — сохранить и вернуть весь опыт
(веса, моменты Адама, счётчик шагов) без потерь. Чужой размер — ValueError
(опыт модели другого размера не переносится — как у Мотора и Внимания).
"""
from __future__ import annotations

import json
import os
from array import array

from .config import TowerConfig
from .model import Tower


def dumps(tw: Tower) -> bytes:
    """Модель → байты: заголовок JSON, затем все параметры в порядке имён (веса, m, v)."""
    head = {"cfg": dict(tw.cfg._asdict()), "rows": tw.rows, "t": tw.t, "names": sorted(tw.p)}
    body = b"".join(tw.p[name].tobytes() for name in sorted(tw.p))
    meta = json.dumps(head, ensure_ascii=False).encode("utf-8")
    return len(meta).to_bytes(4, "little") + meta + body


def loads(data: bytes) -> Tower:
    """Байты → модель (потеря опыта чужого размера — ошибка)."""
    n = int.from_bytes(data[:4], "little")
    head = json.loads(data[4:4 + n].decode("utf-8"))
    cfg = TowerConfig(**head["cfg"])
    tw = Tower(head["rows"], cfg)
    if head["names"] != sorted(tw.p):
        raise ValueError("файл Глубокого Потока другой схемы")
    pos = 4 + n
    for name in head["names"]:
        a = tw.p[name]
        chunk = array("f")
        chunk.frombytes(data[pos:pos + 4 * len(a)])     # frombytes дописывает — поэтому во временную копию
        a[:] = chunk
        pos += 4 * len(a)
    tw.t = head["t"]
    return tw


def save(tw: Tower, path: str) -> None:
    """Записать модель в файл (через временный файл — не роняя прежний при сбое)."""
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(dumps(tw))
    os.replace(tmp, path)


def load(path: str) -> Tower:
    """Прочитать модель из файла."""
    with open(path, "rb") as f:
        return loads(f.read())
