"""История встреч: каждая встреча — дата, ответов и доля надёжности (этап 28).

Кирпичик динамики развития во времени (уровень 9 «Глобальных планов»):
самооценка, растянутая во времени, — Агни сравнивает себя с собой между
встречами, а не только внутри одной сессии. В конце встречи программа
записывает её итог (main.run: сколько ответов дал и какова была доля
надёжности — core/reliability.py), а при старте баннер вспоминает
прошлую встречу и «статус» сравнивает эту встречу с прошлой
(console/history.py).

Формат файла data/meets.json — список записей (новые в конец):

    ["01.12.2026 12:30", 12, 75]   # дата, ответов, надёжность %

Число ответов показывает, стоит ли доверять доле: надёжность встречи
из двух ответов — случайность, из двадцати — уже характер.

Правила честности:

- доля — целое число 0–100 (посторонние значения не читаются из файла);
- записывается только непустая встреча (ответов 0 — нечего оценивать);
- потолок MAX_MEETS: история не растёт бесконечно — уходят самые
  старые записи, память программы лёгкая на любом домашнем диске.

Кирпичик повторяет устройство слепых зон (core/gaps.py): load_records /
save_records из core/storage.py, тихие ошибки, ОЗУ без пути — для
проверок. Модуль маленький и самостоятельный: не знает ни про консоль,
ни про счётчики — только хранит записи и отдаёт их.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from ..system.files import PathLike
from . import storage

# Сколько встреч держать в истории: уходят самые старые — свежий рост
# виден всегда, а файл не растёт бесконечно.
MAX_MEETS = 50


class Meets:
    """История встреч: записи «дата, ответов, надёжность %»."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — история только в ОЗУ (так работают проверки);
        иначе — история долговременная: грузится при старте, сохраняется
        при каждой записи (см. agi/core/storage.py, load_records).
        """
        self._path = path
        self._items: List[Tuple[str, int, int]] = []
        if self._path is not None:
            self._items = self._parse(storage.load_records(self._path))

    def record(self, date: str, answers: int, share: int) -> bool:
        """Дописывает итог встречи: (дата, ответов, надёжность %).

        Пустая встреча (ответов 0) не записывается — нечего оценивать,
        история не засоряется пустыми встречами; вернёт False. Доля
        честно обрезается до 0–100. Переполнение потолка MAX_MEETS
        уносит самую старую запись. True — встреча записана.
        """
        if answers <= 0 or not date:
            return False
        share = max(0, min(100, share))
        self._items.append((date, answers, share))
        del self._items[:-MAX_MEETS]
        self._save()
        return True

    def last(self) -> Optional[Tuple[str, int, int]]:
        """Последняя записанная встреча или None (история пуста)."""
        return self._items[-1] if self._items else None

    def items(self) -> List[Tuple[str, int, int]]:
        """Вся история списком (дата, ответов, надёжность %), старые в конце."""
        return list(self._items)

    def _save(self) -> None:
        """Сохраняет историю в файл, если она долговременная.

        Неудачное сохранение не роняет программу: история остаётся в ОЗУ.
        """
        if self._path is not None:
            records = [[date, answers, share]
                       for date, answers, share in self._items]
            storage.save_records(self._path, records)

    @staticmethod
    def _parse(records: List[list]) -> List[Tuple[str, int, int]]:
        """Записи из файла -> история: только [строка, число > 0, 0–100].

        Чужой формат молча отбрасывается — битый файл не роняет программу.
        """
        items: List[Tuple[str, int, int]] = []
        for record in records:
            if len(record) < 3:
                continue
            date, answers, share = record[0], record[1], record[2]
            if not isinstance(date, str) or not date:
                continue
            if not isinstance(answers, int) or isinstance(answers, bool) \
                    or answers <= 0:
                continue
            if not isinstance(share, int) or isinstance(share, bool) \
                    or not 0 <= share <= 100:
                continue
            items.append((date, answers, share))
        return items
