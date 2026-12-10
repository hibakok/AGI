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

    ["города.txt", 412, 1798012345.0]              # имя, размер, правка
    ["книга.txt", 9000, 1798012345.0, 128]          # + позиция книги (этап 198)

Четвёртое поле — позиция «книги» (текста длиннее потолка предложений
ученика): сколько смысловых предложений уже скормлено нейро-основе.
Файлы опыта пишут факты ЦЕЛИКОМ при первом чтении, а единственный
ученик ест длинный текст ПОРЦИЯМИ (SENTENCE_CAP за встречу — потолок
назван в embedtext); позиция живёт здесь, у списка прочитанных: файл
с незаконченной книгой — «новый» на каждой встрече, пока не дочитан
(прецедент MAX_FILES: встреча не тяжелеет, остаток честно обещан
«в следующие встречи»). Запись без поля — книга дочитана (или текст
короткий): старые файлы читаются как раньше.

Правила честности:

- метки — размер и время правки файла: полное сравнение содержимого
  (хэш) стоило бы чтения всего файла — а метки читаются мгновенно
  (средний ПК, ограничение этажа 2); позиция честна только при ТЕХ ЖЕ
  метках: файл правили — книга новая, чтение с нуля;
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
        self._items: List[Tuple[str, int, float, int]] = []
        if self._path is not None:
            self._items = self._parse(storage.load_records(self._path))

    def is_new(self, name: str, size: int, mtime: float) -> bool:
        """Правда ли, что файл ещё не читался (или менялся с тех пор).

        Файла в списке нет — новый. Метки отличаются — файл правили
        поверх прочитанного: перечитать (новое содержание — новая
        новость). Метки те же — уже опыт, перечитывать нечего
        (недочитанная КНИГА — отдельный случай: is_pending; здесь
        только «новое ли содержание», чтобы фоновый опрос не гонял
        книгу по кругу от любого чужого файла).
        """
        for item in self._items:
            if item[0] == name:
                return item[1] != size or item[2] != mtime
        return True

    def is_pending(self, name: str, size: int, mtime: float) -> bool:
        """Правда ли, что книга файла недочитана (ученик ест порциями).

        Запись с ТЕМИ ЖЕ метками и позицией — чтение продолжится
        со следующей встречи (прецедент MAX_FILES: встреча не тяжелеет).
        Файл правили или записи нет — False: это новое чтение,
        а не продолжение (позиция старой книги не переносится).
        """
        for item in self._items:
            if item[0] == name and item[1] == size and item[2] == mtime:
                return len(item) > 3
        return False

    def position(self, name: str, size: int, mtime: float) -> int:
        """С какой позиции смысловых предложений продолжить книгу.

        0 — с начала: файла в списке нет, метки правились (книга новая)
        или позиция не записана. Позиция честна только при ТЕХ ЖЕ
        метках (иначе чтение с середины чужого содержимого)."""
        for item in self._items:
            if item[0] == name and item[1] == size and item[2] == mtime \
                    and len(item) > 3:
                return item[3]
        return 0

    def note(self, name: str, size: int, mtime: float) -> None:
        """Запоминает файл прочитанным ЦЕЛИКОМ: имя и его метки.

        Позиция книги (если была) снимается — книга дочитана.
        Переполнение потолка MAX_FEED уносит самую старую запись
        (прецедент — Meets.record).
        """
        self._items = [item for item in self._items if item[0] != name]
        self._items.append((name, size, mtime))
        del self._items[:-MAX_FEED]
        self._save()

    def note_portion(self, name: str, size: int, mtime: float,
                     fed: int) -> None:
        """Запоминает файл прочитанным ДО ПОЗИЦИИ fed смысловых
        предложений (книга длиннее одной встречи): следующая встреча
        продолжит с этой позиции (is_pending — файл снова «новый»)."""
        self._items = [item for item in self._items if item[0] != name]
        self._items.append((name, size, mtime, max(0, int(fed))))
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
            records = [list(item) for item in self._items]
            storage.save_records(self._path, records)

    @staticmethod
    def _parse(records: List[list]) -> List[Tuple[str, int, float, int]]:
        """Записи из файла -> список: [строка, число >= 0, число] и
        необязательная позиция книги [число >= 0].

        Чужой формат молча отбрасывается — битый файл не роняет программу.
        """
        items: List[Tuple[str, int, float, int]] = []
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
            if len(record) > 3:
                fed = record[3]
                if isinstance(fed, bool) or not isinstance(fed, int) \
                        or fed < 0:
                    continue  # битая позиция — книга читается заново
                items.append((name, size, float(mtime), fed))
            else:
                items.append((name, size, float(mtime)))
        return items
