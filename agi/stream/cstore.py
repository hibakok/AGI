# -*- coding: utf-8 -*-
"""Хранение счёта: память модели на диске и обратно (свой двоичный формат).

Файл data/stream.count: заголовок (порядок, альфа, правило kn — формат AGNICNT2;
прежний AGNICNT1 читается как прежнее правило), затем по уровням
0..L — узлы: хэш контекста (8 байт), счёт (4), число продолжений (2)
и продолжения (номер 4 байта, счёт 4 байта). Всё сжато zlib стандартной
библиотеки. Формат свой: одна запись — один узел, чтение — один проход.

Вход — Counter и папка; выход — файл (или Counter, или None — файла нет
или он чужой/битый); функция — опыт переживает перезапуск программы.

Кирпичики: save (папка, счёт -> файл), load (папка -> счёт или None),
dumps (счёт -> байты), loads (байты -> счёт или None).
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path
from typing import Optional

from .counter import Counter

NAME = "stream.count"
MAGIC = b"AGNICNT1"          # прежний формат: правило — действующее (счётчики те же)
MAGIC2 = b"AGNICNT2"         # этап 503: добавлен байт правила (kn)
HEAD = struct.Struct("<8sBd")
HEAD2 = struct.Struct("<8sBdB")
NODE = struct.Struct("<QIH")
KID = struct.Struct("<II")
COUNT = struct.Struct("<I")


def dumps(model: Counter) -> bytes:
    """Счёт -> сжатые байты."""
    buf = bytearray()
    buf += HEAD2.pack(MAGIC2, model.order, model.alpha, int(bool(model.kn)))
    for level in range(model.order + 1):
        kids = model.kids[level]
        buf += COUNT.pack(len(model.total[level]))
        for c, n in model.total[level].items():
            kid = kids.get(c, {})
            buf += NODE.pack(c, n, len(kid))
            for s, k in kid.items():
                buf += KID.pack(s, k)
    return zlib.compress(bytes(buf), 6)


def loads(data: bytes) -> Optional[Counter]:
    """Байты -> счёт; чужой или битой файл — None."""
    try:
        raw = zlib.decompress(data)
        magic = raw[:8]
        if magic == MAGIC2:
            _m, order, alpha, kn = HEAD2.unpack_from(raw, 0)
            at = HEAD2.size
        elif magic == MAGIC:
            _m, order, alpha = HEAD.unpack_from(raw, 0)
            kn = 1          # старый файл: правило действующее (этап 503)
            at = HEAD.size
        else:
            return None
        if not 0 <= order <= 16:
            return None
        model = Counter(order, alpha, kn=bool(kn))
        for level in range(order + 1):
            (count,) = COUNT.unpack_from(raw, at)
            at += COUNT.size
            total, kids = model.total[level], model.kids[level]
            for _ in range(count):
                c, n, size = NODE.unpack_from(raw, at)
                at += NODE.size
                kid = {}
                for _ in range(size):
                    s, k = KID.unpack_from(raw, at)
                    at += KID.size
                    kid[s] = k
                total[c] = n
                kids[c] = kid
        model.refit()   # скидки уровней — по прочитанным узлам (этап 503)
        return model
    except (struct.error, zlib.error, ValueError):
        return None


def save(folder: Path, model: Counter) -> None:
    """Записать счёт в папку данных (атомарно: сначала временный файл)."""
    target = folder / NAME
    tmp = folder / (NAME + ".tmp")
    tmp.write_bytes(dumps(model))
    tmp.replace(target)


def load(folder: Path) -> Optional[Counter]:
    """Прочитать счёт из папки данных; нет файла — None."""
    try:
        return loads((folder / NAME).read_bytes())
    except OSError:
        return None
