# -*- coding: utf-8 -*-
"""Хранение связей: память «слова, сказанные вместе» <-> файл stream.bind.

Отдельный файл (не в stream.json): пар могут быть сотни тысяч, а словарь и
статистика Потока перечитываются при каждом старте — их чтение не должно
дорожать. Формат свой: голова и строки пар — JSON по одной в строке, всё
сжато zlib. Битый или чужой файл — память начинается пустой.

Кирпичики: dumps (данные памяти — bindrows.rows_of -> байты), loads (байты -> данные или None),
save (папка <- данные памяти), load (папка -> данные или None).
"""
from __future__ import annotations

import json
import zlib
from pathlib import Path
from typing import Optional

NAME = "stream.bind"


def dumps(data: list) -> bytes:
    """Данные памяти (Bindings.to_rows) -> сжатые байты: голова и строки пар."""
    head, rows = data
    lines = [json.dumps(head, ensure_ascii=False, separators=(",", ":"))]
    lines.extend(json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in rows)
    return zlib.compress("\n".join(lines).encode("utf-8"), 6)


def loads(blob: bytes) -> Optional[list]:
    """Сжатые байты -> данные памяти или None (битый файл)."""
    try:
        lines = zlib.decompress(blob).decode("utf-8").split("\n")
        head = json.loads(lines[0])
        rows = [json.loads(line) for line in lines[1:] if line]
        return [head, rows]
    except (ValueError, UnicodeDecodeError, zlib.error, IndexError):
        return None


def save(folder: Path, data: list) -> None:
    """Записать память связей в папку данных (атомарно: сначала временный файл)."""
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / NAME
    temp = folder / (NAME + ".tmp")
    temp.write_bytes(dumps(data))
    temp.replace(target)


def load(folder: Path) -> Optional[list]:
    """Прочитать данные памяти из папки (нет файла — None)."""
    try:
        return loads((folder / NAME).read_bytes())
    except OSError:
        return None
