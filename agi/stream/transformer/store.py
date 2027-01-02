# -*- coding: utf-8 -*-
"""Хранение Глубокого Потока: массивы ↔ файл (этап 498).

Кирпичик: вход — объект Tower и путь; выход — файл stream.tower (заголовок
JSON + сырые float32) и обратно; функция — сохранить и вернуть весь опыт
(веса, моменты Адама, счётчик шагов) без потерь. Чужой размер — ValueError
(опыт модели другого размера не переносится — как у Мотора и Внимания).
Этап 508: правило обучения в файле может быть прежним — переносятся веса, моменты и счётчик
шагов при ТОМ ЖЕ размере сети (same_shape); правило берётся действующее.
"""
from __future__ import annotations

import json
import os
from array import array

from .config import TowerConfig
from .model import Tower


SHAPE = ("d", "dff", "layers", "heads", "ctx", "experts", "topk")   # размеры сети: совпали — веса и моменты переносимы, правило обучения может быть другим


def same_shape(a: TowerConfig, b: TowerConfig) -> bool:
    """Одинаковая ли сеть по размерам: совпали — веса и моменты Адама переносимы, даже если правило
    обучения (расписание, распад) в файле прежнее (этап 508: смена правила не роняет опыт)."""
    return all(getattr(a, k) == getattr(b, k) for k in SHAPE)


def chunks(tw: Tower) -> list:
    """Модель → список кусков байтов: заголовок JSON, затем каждый массив (весы, m, v) своим куском —
    без сборки в одно целое (этап 566: выросшая кора — до гигабайтов, копии целого не лезут в память)."""
    head = {"cfg": dict(tw.cfg._asdict()), "rows": tw.rows, "t": tw.t, "names": sorted(tw.p)}
    meta = json.dumps(head, ensure_ascii=False).encode("utf-8")
    return [len(meta).to_bytes(4, "little"), meta] + [tw.p[name].tobytes() for name in sorted(tw.p)]


def dumps(tw: Tower) -> bytes:
    """Модель → байты одним целым (заголовок + все параметры в порядке имён) — для проб и малой коры."""
    return b"".join(chunks(tw))


def loads(data: bytes) -> Tower:
    """Байты → модель (потеря опыта чужого размера — ошибка)."""
    data = memoryview(data)                          # этап 566: без копии Башни из байтов файла
    n = int.from_bytes(data[:4], "little")
    head = json.loads(bytes(data[4:4 + n]).decode("utf-8"))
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
