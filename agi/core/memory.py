"""Память: пары «ключ = значение».

Если при создании указать путь к файлу — память долговременная: факты
загружаются при старте и сохраняются при каждом изменении (см.
agi/core/storage.py). Без пути память живёт только в ОЗУ — так работают
проверки. Вызывающий код одинаков в обоих случаях: методы те же.
"""
from __future__ import annotations

from typing import Optional

from ..system.files import PathLike
from . import storage


class Memory:
    """Хранилище фактов: в ОЗУ, а при наличии пути — и в файле."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — память только в ОЗУ; иначе — долговременная."""
        self._path = path  # путь к файлу или None
        self._items = {}   # dict[str, str]: ключ -> значение
        if self._path is not None:
            self._items = storage.load_facts(self._path)

    def set_fact(self, key: str, value: str) -> None:
        """Сохраняет факт (или перезаписывает существующий ключ)."""
        self._items[key] = value
        self._save()

    def get_fact(self, key: str) -> Optional[str]:
        """Возвращает значение по ключу или None, если ключа нет."""
        return self._items.get(key)

    def forget(self, key: str) -> bool:
        """Удаляет ключ. True — если ключ был, False — если его не было."""
        if key not in self._items:
            return False
        del self._items[key]
        self._save()
        return True

    def items(self) -> list:
        """Все факты списком пар (ключ, значение), по алфавиту ключей."""
        return sorted(self._items.items())

    def count(self) -> int:
        """Количество фактов в памяти."""
        return len(self._items)

    def _save(self) -> None:
        """Сохраняет факты в файл, если память долговременная.

        Неудачное сохранение не роняет программу: память продолжает
        работать в ОЗУ.
        """
        if self._path is not None:
            storage.save_facts(self._path, self._items)
