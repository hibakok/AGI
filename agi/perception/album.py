# -*- coding: utf-8 -*-
"""Альбом увиденного: признаки картинок между встречами — этап 74, R7.

Память ветви зрения: «имя файла -> как выглядит картинка» (признаки
features.py + честные числа просмотра). Положил пользователь картинку
в папку опыта — признаки запомнились НАВСЕГДА: следующая встреча
узнаёт её по имени (без перечитывания файла), классификация новинок
сравнивает с прежними, «что ты видел» перечисляет по альбому.

Формат data/album.json — список записей (новые в конец):

    ["кот1.ppm", 16, 16, 256, 256, [0.0, …, 1.0]]
     имя         ш  в   все  видел  41 признак

Этап 76 (признаки формы): запись несёт один плоский вектор — 16
признаков цвета + 25 признаков формы (полный размер features.SIZE +
features.SHAPE_SIZE). СТАРАЯ запись этапов 74–75 с 16 числами
читается честно: цвет виден, формы нет — классификация сравнивает
такую картинку по одному цвету (features.distance без формы);
перечитается файл из папки — запись перепишется полными признаками
(потолок альбома и список прочитанных совместно это гарантируют:
MAX_ALBUM > MAX_FEED, альбом не уносит непрочитанное).

Правила честности (прецеденты — Feed и Meets):

- потолок MAX_ALBUM: альбом не растёт бесконечно, уходят самые
  старые записи (средний ПК); забытая картинка перечитается из
  папки опыта один раз — и честно вернётся;
- битый файл молча отбрасывается: потеря альбома — худшее, что
  случится, все картинки перечитаются при следующем старте;
- запись валидируется при чтении (имя, числа, признаки) —
  чужой файл не роняет программу и не попадает в альбом.

Хранение своё, а не из core/storage.py: ветвь восприятия ниже ядра
(импорты только вниз, методика раздел 3) — у неё свои маленькие
кирпичики сохранения (json через system.files.write_text, как Feed
через core/storage). ОЗУ без пути — так работают проверки.
"""
from __future__ import annotations

import json
from typing import Dict, List, Optional, Tuple

from ..system import files
from .features import SIZE, SHAPE_SIZE  # размеры векторов — правило одно

# Полный размер записи признаков: цвет + форма (этап 76). Запись
# короче (старый формат этапов 74–75) — цвет без формы, валидна.
FULL_SIZE = SIZE + SHAPE_SIZE

# Сколько картинок помнить: уходят самые старые (прецедент —
# Feed.MAX_FEED; чуть шире его: список прочитанных не должен
# переживать альбом).
MAX_ALBUM = 250

# Как выглядит запись альбома: (имя, ширина, высота, всего, видел).
Record = Tuple[str, int, int, int, int]


class Album:
    """Альбом увиденных картинок: имя -> (числа, признаки)."""

    def __init__(self, path=None):
        """path=None — альбом только в ОЗУ (так работают проверки);
        иначе — долговременный: грузится при старте, сохраняется
        при каждой записи.
        """
        self._path = path
        self._items: Dict[str, Tuple[Record, List[float]]] = {}
        if self._path is not None:
            self._items = self._parse(self._load())

    def _load(self) -> List[list]:
        """Читает файл альбома: записи или пустой список (битый — тоже)."""
        raw = files.read_text(self._path)
        if raw is None:
            return []
        try:
            records = json.loads(raw)
        except ValueError:
            return []
        return records if isinstance(records, list) else []

    def _save(self) -> None:
        """Сохраняет альбом, если он долговременный (неудача тихая)."""
        if self._path is None:
            return
        records = [list(record) + [vector]
                   for record, vector in self._items.values()]
        if not files.write_text(self._path, json.dumps(
                records, ensure_ascii=False)):
            pass  # не сохранилось — альбом остался в ОЗУ, программа жива

    @staticmethod
    def _parse(records: List[list]) -> Dict[str, Tuple[Record, List[float]]]:
        """Записи из файла -> альбом: мусор отбрасывается молча."""
        items: Dict[str, Tuple[Record, List[float]]] = {}
        for record in records:
            if not isinstance(record, list) or len(record) != 6:
                continue
            name, width, height, total, sampled, vector = record
            if not isinstance(name, str) or not name:
                continue
            numbers = (width, height, total, sampled)
            if any(isinstance(n, bool) or not isinstance(n, int) or n < 0
                   for n in numbers):
                continue
            # Этап 76: полный вектор — цвет + форма (FULL_SIZE); старая
            # запись этапов 74–75 — 16 признаков цвета без формы,
            # валидна (эволюция формата, не слом: классификация честно
            # сравнит такую картинку по одному цвету).
            if not isinstance(vector, list):
                continue
            if len(vector) not in (FULL_SIZE, SIZE):
                continue
            if not all(isinstance(v, (int, float)) and 0.0 <= v <= 1.0
                       for v in vector):
                continue
            items[name] = ((name, width, height, total, sampled),
                           [float(v) for v in vector])
        return items

    def note(self, name: str, record: Record, vector: List[float]) -> None:
        """Запоминает картинку: имя, числа просмотра и признаки.

        Вектор — полный (цвет + форма, FULL_SIZE): imagefeed собирает
        его features.of_record. Повторное имя переписывается (картинку
        правили поверх — перечитали, прежние признаки устарели). Потолок
        MAX_ALBUM уносит самую старую запись (порядок словаря — порядок
        записи).
        """
        self._items.pop(name, None)
        self._items[name] = (record, list(vector))
        while len(self._items) > MAX_ALBUM:
            oldest = next(iter(self._items))
            del self._items[oldest]
        self._save()

    def has(self, name: str) -> bool:
        """Правда ли, что картинку уже видел (по имени файла)."""
        return name in self._items

    def record(self, name: str) -> Optional[Record]:
        """Числа просмотра картинки: (имя, ш, в, всего, видел) / None."""
        found = self._items.get(name)
        return found[0] if found is not None else None

    def features(self, name: str) -> Optional[List[float]]:
        """Полные признаки увиденной картинки / None (не видел).

        Плоский вектор: [цвет (16) … форма (25)]; СТАРАЯ запись без
        формы — только 16 чисел цвета (честная эволюция формата).
        """
        found = self._items.get(name)
        return found[1] if found is not None else None

    def names(self) -> List[str]:
        """Имена увиденных картинок в порядке просмотра."""
        return list(self._items)

    def count(self) -> int:
        """Сколько картинок в альбоме (для «статуса»)."""
        return len(self._items)
