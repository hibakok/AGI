"""Цели пользователя: список «что сделать» с отметками о выполнении.

Кирпичик этапа 5 docs/ROADMAP.md. Цели хранятся в отдельном файле
data/goals.json в виде списка записей (порядок важен: номер цели —
её место в списке, поэтому это записи, а не словарь, как у фактов):

    [["текст цели", false], ["другая цель", true]]

В ОЗУ каждая цель — Goal(text, done). Без пути (path=None) цели живут
только в ОЗУ — так работают проверки.
"""
from __future__ import annotations

from collections import namedtuple
from typing import List, Optional, Tuple

from ..system.files import PathLike
from . import storage

# Цель: текст и выполнена ли (done).
Goal = namedtuple("Goal", ["text", "done"])


class Goals:
    """Список целей: добавление, отметка выполнения, чтение."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — цели только в ОЗУ (так работают проверки);
        иначе — цели долговременные: грузятся при старте, сохраняются
        при каждом изменении (см. agi/core/storage.py, load_records)."""
        self._path = path
        self._items: List[Goal] = []  # все цели по порядку
        if self._path is not None:
            for record in storage.load_records(self._path):
                goal = _parse_record(record)
                if goal is not None:
                    self._items.append(goal)

    def add(self, text: str) -> int:
        """Добавляет цель в конец списка и возвращает её номер (с 1).

        Пустой текст не добавляется — возвращается 0.
        """
        clean = text.strip()
        if not clean:
            return 0
        self._items.append(Goal(clean, False))
        self._save()
        return len(self._items)

    def mark_done(self, number: int) -> bool:
        """Отмечает цель с номером number (с 1) выполненной.

        True — цель нашлась и отмечена (повторно — тоже True),
        False — цели с таким номером нет.
        """
        if not isinstance(number, int) or number < 1 or number > len(self._items):
            return False
        index = number - 1
        self._items[index] = self._items[index]._replace(done=True)
        self._save()
        return True

    def items(self) -> List[Tuple[int, str, bool]]:
        """Все цели списком (номер, текст, выполнена), по порядку."""
        return [
            (number, goal.text, goal.done)
            for number, goal in enumerate(self._items, start=1)
        ]

    def count(self) -> int:
        """Сколько всего целей (выполненных и открытых)."""
        return len(self._items)

    def open_count(self) -> int:
        """Сколько незавершённых целей (для напоминания при старте)."""
        return sum(1 for goal in self._items if not goal.done)

    def _save(self) -> None:
        """Сохраняет цели в файл, если они долговременные.

        Неудачное сохранение не роняет программу: цели остаются в ОЗУ.
        """
        if self._path is not None:
            records = [[goal.text, goal.done] for goal in self._items]
            storage.save_records(self._path, records)


def _parse_record(record: list) -> Optional[Goal]:
    """Превращает запись из файла [текст, выполнено] в Goal или None.

    Чужой формат (не список, не две части, текст не строка, флаг не
    bool) молча отбрасывается — битый файл не роняет программу.
    """
    if len(record) < 2:
        return None
    text, done = record[0], record[1]
    if not isinstance(text, str) or not isinstance(done, bool):
        return None
    if not text.strip():
        return None
    return Goal(text.strip(), done)
