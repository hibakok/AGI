"""Счётчики сессии: сколько реплик обменяли, команд выполнено, фраз сказано.

Кирпичик «самонаблюдения» (этап 4 docs/ROADMAP.md). Считает события
диалога, чтобы команды «статус» и «дневник» могли рассказать о сессии.
Живёт в ОЗУ, на диск ничего не пишет, хранит только целые числа.
"""
from __future__ import annotations


class Counters:
    """Счётчики текущей сессии: словарь «имя -> целое число»."""

    def __init__(self):
        """Начинает все счётчики с нуля."""
        self._numbers = {}  # dict[str, int]: имя счётчика -> значение

    def bump(self, name: str) -> None:
        """Увеличивает счётчик с именем name на 1 (отсутствующий — с 0)."""
        self._numbers[name] = self._numbers.get(name, 0) + 1

    def value(self, name: str) -> int:
        """Значение счётчика name (0, если его ещё не было)."""
        return self._numbers.get(name, 0)

    def items(self) -> list:
        """Все счётчики списком пар (имя, значение), по алфавиту имён."""
        return sorted(self._numbers.items())

    def count(self) -> int:
        """Сколько разных счётчиков заведено."""
        return len(self._numbers)
