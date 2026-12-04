"""Надёжная работа с файлами: прочитать текст, записать текст.

Каждая функция сама обрабатывает неприятности: невозможное чтение даёт
None, невозможная запись — False (существующий файл при этом не
портится). Вызывающий код никогда не падает из-за файлов.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Union

PathLike = Union[str, os.PathLike]


def ensure_dir(path: PathLike) -> bool:
    """Создаёт папку, если её нет (этап 70: папка опыта data/опыт).

    Уже существует — True. Создать нельзя (нет прав) — False; программа
    не падает: папка опыта без записи просто молчит, пока не появится.
    Родительские папки создаются при необходимости (как у write_text).
    """
    try:
        Path(path).mkdir(parents=True, exist_ok=True)
        return True
    except OSError:
        return False


def read_text(path: PathLike) -> Optional[str]:
    """Читает текстовый файл (UTF-8).

    Возвращает содержимое или None, если файла нет, читать нельзя
    или содержимое не является текстом в UTF-8.
    """
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError):
        return None


def read_bytes(path: PathLike) -> Optional[bytes]:
    """Читает бинарный файл целиком (этап 74: картинки ветви зрения).

    Возвращает содержимое или None, если файла нет, читать нельзя
    или файл пуст — ветвь восприятия честно скажет «не смог
    посмотреть», не падая.
    """
    try:
        with open(path, "rb") as handle:
            data = handle.read()
        return data or None
    except OSError:
        return None


def write_text(path: PathLike, text: str) -> bool:
    """Записывает текстовый файл атомарно (UTF-8, концы строк — «\\n»).

    Сначала пишет во временный файл рядом с целью, потом заменяет цель.
    Родительская папка создаётся при необходимости. Возвращает True при
    успехе и False, если записать не удалось (например, нет прав);
    существующий файл при этом остаётся нетронутым.
    """
    path = Path(path)
    temporary = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(temporary, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())  # убедиться, что данные дошли до диска
        os.replace(temporary, path)
        return True
    except OSError:
        _remove_quietly(temporary)
        return False


def _remove_quietly(path: PathLike) -> None:
    """Удаляет файл, игнорируя любые ошибки (вспомогательный кирпичик)."""
    try:
        os.remove(path)
    except OSError:
        pass
