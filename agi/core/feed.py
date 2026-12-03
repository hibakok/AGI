# -*- coding: utf-8 -*-
"""Список прочитанных файлов опыта: что уже стало знанием (этап 70).

Ступень R6 «Любые файлы как опыт» (docs/Лестница AGI.md), шаг 1:
папка опыта (data/опыт) опрашивается при каждом старте, и прочитанный
файл не должен перечитываться снова и снова от встречи к встрече —
баннер не шумит вчерашней новостью (прецедент — анти-повтор этапа 43
у кандидатов-фактов). Этот модуль — память о прочитанном: «имя файла ->
[размер, время правки]». Файл с теми же метками — уже опыт, молчим;
менялся (правки поверх) — перечитываем: новое содержание честно
становится новостью (знание при этом не дублируется — известное
не перезаписывается, см. passage._absorb).

Формат файла data/feed.json — список записей (новые в конец):

    ["города.txt", 412, 1798012345.0]   # имя, размер байт, время правки

Правила честности:

- метки — размер и время правки файла: полное сравнение содержимого
  (хэш) стоило бы чтения всего файла — а метки читаются мгновенно
  (средний ПК, ограничение этажа 2);
- потолок MAX_FEED: память о прочитанном не растёт бесконечно —
  уходят самые старые записи; забытый файл перечитается один раз
  и честно покажется «уже знал» (знание не теряется и не дублируется);
- битый файл молча отбрасывается: потеря списка — худшее, что случится,
  все файлы перечитаются один раз как «уже знал».

Кирпичик повторяет устройство встреч (core/meets.py): load_records /
save_records из core/storage.py, тихие ошибки, ОЗУ без пути — для
проверок. Модуль маленький и самостоятельный: знает только storage —
ни про папку опыта (её опрашивает filefeed.py), ни про память фактов,
ни про консоль.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from ..system.files import PathLike
from . import storage

# Сколько прочитанных файлов помнить: уходят самые старые — файлы
# пользователя меняются редко, а память программы лёгкая на любом
# домашнем диске.
MAX_FEED = 200


class Feed:
    """Память о прочитанных файлах опыта: «имя -> (размер, время правки)»."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — список только в ОЗУ (так работают проверки);
        иначе — долговременный: грузится при старте, сохраняется при
        каждой записи (см. agi/core/storage.py, load_records).
        """
        self._path = path
        self._items: List[Tuple[str, int, float]] = []
        if self._path is not None:
            self._items = self._parse(storage.load_records(self._path))

    def is_new(self, name: str, size: int, mtime: float) -> bool:
        """Правда ли, что файл ещё не читался (или менялся с тех пор).

        Файла в списке нет — новый. Метки отличаются — файл правили
        поверх прочитанного: перечитать (новое содержание — новая
        новость). Метки те же — уже опыт, перечитывать нечего.
        """
        for one_name, one_size, one_mtime in self._items:
            if one_name == name:
                return one_size != size or one_mtime != mtime
        return True

    def note(self, name: str, size: int, mtime: float) -> None:
        """Запоминает файл прочитанным: имя и его метки.

        Переполнение потолка MAX_FEED уносит самую старую запись
        (прецедент — Meets.record).
        """
        self._items = [item for item in self._items if item[0] != name]
        self._items.append((name, size, mtime))
        del self._items[:-MAX_FEED]
        self._save()

    def count(self) -> int:
        """Сколько файлов в списке прочитанных (для проверок)."""
        return len(self._items)

    def _save(self) -> None:
        """Сохраняет список в файл, если он долговременный.

        Неудачное сохранение не роняет программу: список остаётся в ОЗУ.
        """
        if self._path is not None:
            records = [[one_name, one_size, one_mtime]
                       for one_name, one_size, one_mtime in self._items]
            storage.save_records(self._path, records)

    @staticmethod
    def _parse(records: List[list]) -> List[Tuple[str, int, float]]:
        """Записи из файла -> список: только [строка, число >= 0, число].

        Чужой формат молча отбрасывается — битый файл не роняет программу.
        """
        items: List[Tuple[str, int, float]] = []
        for record in records:
            if len(record) < 3:
                continue
            name, size, mtime = record[0], record[1], record[2]
            if not isinstance(name, str) or not name:
                continue
            if isinstance(size, bool) or not isinstance(size, int) or size < 0:
                continue
            if isinstance(mtime, bool) or not isinstance(mtime, (int, float)):
                continue
            items.append((name, size, float(mtime)))
        return items
