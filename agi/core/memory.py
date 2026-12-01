"""Память: пары «ключ = значение» в ОЗУ.

Интерфейс намеренно прост, чтобы позже добавить сохранение в файл,
не меняя вызывающий код (см. docs/ROADMAP.md, этап 2).
"""
from __future__ import annotations


class Memory:
    """Хранилище фактов на время работы программы."""

    def __init__(self):
        self._items = {}  # dict[str, str]: ключ -> значение

    def set_fact(self, key: str, value: str) -> None:
        """Сохраняет факт (или перезаписывает существующий ключ)."""
        self._items[key] = value

    def get_fact(self, key: str):
        """Возвращает значение по ключу или None, если ключа нет."""
        return self._items.get(key)

    def forget(self, key: str) -> bool:
        """Удаляет ключ. True — если ключ был, False — если его не было."""
        if key in self._items:
            del self._items[key]
            return True
        return False

    def items(self) -> list:
        """Все факты списком пар (ключ, значение), по алфавиту ключей."""
        return sorted(self._items.items())

    def count(self) -> int:
        """Количество фактов в памяти."""
        return len(self._items)
