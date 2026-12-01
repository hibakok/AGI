"""Долговременное хранение пар «фраза, счётчик» (слепые зоны).

Кирпичик для core/gaps.py: отдельные функции не в storage.py, потому
что там живёт общий формат словарей и записей, а слепым зонам нужен
свой разбор (фраза + число раз). Устройство повторяет load_records /
save_records: тихие ошибки, JSON без ascii-маскировки, отступ 2 —
файл можно читать человеку.
"""
from __future__ import annotations

import json
from typing import List

from ..system import files
from ..system.files import PathLike


def load_gaps(path: PathLike) -> List[list]:
    """Читает слепые зоны из JSON-файла.

    Возвращает список записей [фраза, счётчик]. Пустой список — если
    файла нет, читать нельзя, содержимое — не JSON или не список.
    Никогда не бросает исключений.
    """
    raw = files.read_text(path)
    if raw is None:
        return []
    try:
        data = json.loads(raw)
    except ValueError:  # битый JSON
        return []
    if not isinstance(data, list):
        return []
    return [record for record in data if isinstance(record, list)]


def save_gaps(path: PathLike, records: List[list]) -> bool:
    """Сохраняет слепые зоны в JSON-файл (по одной на строку).

    Кириллица пишется как есть, отступ 2 — файл можно читать человеку.
    True — удалось, False — нет (зоны остаются в ОЗУ).
    """
    text = json.dumps(records, ensure_ascii=False, indent=2)
    return files.write_text(path, text)
