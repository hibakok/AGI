"""Долговременное хранение фактов: словарь ↔ файл JSON.

Чтение и запись идут только через system/files. При любой неприятности
(нет файла, нет прав, битый JSON, не тот формат) функции возвращают
пустую память или False — программа не падает.
"""
from __future__ import annotations

import json
from typing import Dict, List

from ..system import files
from ..system.files import PathLike


def load_facts(path: PathLike) -> Dict[str, str]:
    """Читает факты из JSON-файла.

    Возвращает словарь «ключ = значение». Пустой словарь — если файла
    нет, читать нельзя, содержимое — не JSON или не словарь строк.
    Никогда не бросает исключений.
    """
    text = files.read_text(path)
    if text is None:
        return {}
    try:
        data = json.loads(text)
    except ValueError:  # битый JSON
        return {}
    if not isinstance(data, dict):
        return {}
    # В дело идут только пары «строка = строка»; остальное (числа,
    # вложенные словари и списки) молча отбрасывается.
    return {
        key: value
        for key, value in data.items()
        if isinstance(key, str) and isinstance(value, str)
    }


def save_facts(path: PathLike, facts: Dict[str, str]) -> bool:
    """Сохраняет факты в JSON-файл.

    Ключи сортируются по алфавиту, кириллица пишется как есть (файл
    можно читать человеку). True — удалось, False — нет (например,
    нет прав на запись).
    """
    text = json.dumps(facts, ensure_ascii=False, sort_keys=True, indent=2)
    return files.write_text(path, text)


def load_records(path: PathLike) -> List[list]:
    """Читает из JSON-файла список записей (например, целей).

    Возвращает список списков. Пустой список — если файла нет, читать
    нельзя, содержимое — не JSON или не список. Элементы не проверяются:
    их разбор — дело вызывающего (см. core/goals.py, _parse_record).
    Никогда не бросает исключений.
    """
    text = files.read_text(path)
    if text is None:
        return []
    try:
        data = json.loads(text)
    except ValueError:  # битый JSON
        return []
    if not isinstance(data, list):
        return []
    # В дело идут только сами записи-списки; остальное молча отбрасывается.
    return [record for record in data if isinstance(record, list)]


def save_records(path: PathLike, records: List[list]) -> bool:
    """Сохраняет список записей в JSON-файл (по одному на строке).

    Кириллица пишется как есть, отступ 2 — файл можно читать человеку.
    True — удалось, False — нет. Импортируется вместе с load_records
    (см. core/goals.py).
    """
    text = json.dumps(records, ensure_ascii=False, indent=2)
    return files.write_text(path, text)
