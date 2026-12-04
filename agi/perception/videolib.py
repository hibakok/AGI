# -*- coding: utf-8 -*-
"""Видеотека: память увиденных видео между встречами — этап 85, R8.

Память ветви зрения для временных потоков (прецедент — альбом
album.py для одиночных картинок): «имя видео -> что увидели». Папку
кадров положили в папку опыта — сцены и признаки кадров запомнились
НАВСЕГДА: следующая встреча помнит видео по имени (без перечитывания
кадров), вопросы о событиях (следующие шаги R8) отвечаются по видеотеке
с источником «из видео».

Формат data/video.json — список записей (новые в конец):

    ["закат", 8, 8, 1, 0, [0, 4], [[0.0, …, 1.0], …]]
     имя    всего смотрел шаг битых сцены  признаки кадров

Правила честности (прецеденты — Album и Feed):

- потолок MAX_FILMS: видеотека не растёт бесконечно, уходят самые
  старые записи (средний ПК; забытое видео перечитается из папки
  опыта один раз — кадры честно вернутся);
- битый файл молча отбрасывается: потеря видеотеки — худшее, что
  случится, все видео перечитаются при следующем старте;
- запись валидируется при чтении (имя, числа, сцены, признаки) —
  чужой файл не роняет программу и не попадает в видеотеку;
- честная связь чисел: сцены — номера просмотренных кадров, поэтому
  каждая меньше watched и идёт по возрастанию; признаков ровно
  watched штук — сколько кадров видел, столько и помнит, ни одного
  выдуманного.

Хранение своё, как у альбома: ветвь восприятия ниже ядра (импорты
только вниз) — свои маленькие кирпичики сохранения (json через
system.files.write_text). ОЗУ без пути — так работают проверки.
"""
from __future__ import annotations

import json
from typing import Dict, List, Optional, Tuple

from ..system import files
from .features import SIZE, SHAPE_SIZE  # размеры вектора — правило одно

# Полный размер признаков кадра: цвет + форма (тот же состав, что
# у записи альбома — один вектор на один кадр).
FULL_SIZE = SIZE + SHAPE_SIZE

# Сколько видео помнить: уходят самые старые (прецедент — Album.
# MAX_ALBUM; видео тяжелей картинки — записей меньше, потолок тот же
# по памяти среднего ПК).
MAX_FILMS = 60

# Как выглядит запись видеотеки: имя, всего кадров, посмотрел,
# шаг, битые (честные числа просмотра).
Record = Tuple[str, int, int, int, int]


class VideoLib:
    """Видеотека увиденных видео: имя -> (числа, сцены, признаки)."""

    def __init__(self, path=None):
        """path=None — видеотека только в ОЗУ (так работают проверки);
        иначе — долговременная: грузится при старте, сохраняется при
        каждой записи.
        """
        self._path = path
        self._items: Dict[str, Tuple[Record, List[int], List[List[float]]]] = {}
        if self._path is not None:
            self._items = self._parse(self._load())

    def _load(self) -> List[list]:
        """Читает файл видеотеки: записи или пустой список (битый — тоже)."""
        raw = files.read_text(self._path)
        if raw is None:
            return []
        try:
            records = json.loads(raw)
        except ValueError:
            return []
        return records if isinstance(records, list) else []

    def _save(self) -> None:
        """Сохраняет видеотеку, если она долговременная (неудача тихая)."""
        if self._path is None:
            return
        records = [list(record) + [scenes, vectors]
                   for record, scenes, vectors in self._items.values()]
        if not files.write_text(self._path, json.dumps(
                records, ensure_ascii=False)):
            pass  # не сохранилось — видеотека осталась в ОЗУ, программа жива

    @staticmethod
    def _numbers(record: list) -> Optional[Record]:
        """Числовая часть записи: (имя, всего, посмотрел, шаг, битых) / None.

        Мусор отбрасывается молча: имя — непустая строка, числа —
        целые ≥ 0 (шаг ≥ 1: нулевой шаг не смотрит ничего), посмотрел
        не больше целого (total ≥ watched ≥ 0) — записи с выдуманными
        числами в видеотеку не попадают.
        """
        if len(record) != 5:
            return None
        name, total, watched, step, skipped = record
        if not isinstance(name, str) or not name:
            return None
        if any(isinstance(n, bool) or not isinstance(n, int)
               for n in (total, watched, step, skipped)):
            return None
        if total < 0 or not 0 <= watched <= total or step < 1 or skipped < 0:
            return None
        return name, total, watched, step, skipped

    def _parse(self, records: List[list]) -> Dict[str, Tuple[Record, List[int], List[List[float]]]]:
        """Записи из файла -> видеотека: мусор отбрасывается молча."""
        items: Dict[str, Tuple[Record, List[int], List[List[float]]]] = {}
        for record in records:
            if not isinstance(record, list) or len(record) != 7:
                continue
            numbers = self._numbers(record[:5])
            if numbers is None:
                continue
            scenes, vectors = record[5], record[6]
            if not isinstance(scenes, list) or not isinstance(vectors, list):
                continue
            if len(vectors) != numbers[2]:
                continue  # признаков столько, сколько кадров видел
            if any(isinstance(s, bool) or not isinstance(s, int)
                   or s < 0 or s >= numbers[2] for s in scenes):
                continue  # сцена — номер просмотренного кадра
            if scenes != sorted(scenes) or (scenes and scenes[0] != 0):
                continue  # сцены по возрастанию, первая — кадр 0
            if numbers[2] > 0 and not scenes:
                continue  # кадры смотрел — первая сцена обязана быть
            if numbers[2] == 0 and scenes:
                continue  # кадров не видел — сцен быть не может
            clean = self._vectors(vectors)
            if clean is None:
                continue  # признаки мусорные — запись не валидна
            items[numbers[0]] = (numbers, list(scenes), clean)
        return items

    @staticmethod
    def _vectors(vectors: List[list]) -> Optional[List[List[float]]]:
        """Признаки кадров записи: список векторов / None (мусор).

        Каждый вектор — ровно FULL_SIZE чисел от 0 до 1 (цвет + форма,
        тот же состав, что у альбома): один кадр — один вектор, сколько
        кадров видел, столько и помнит, ни одного выдуманного.
        """
        clean: List[List[float]] = []
        for vector in vectors:
            if not isinstance(vector, list) or len(vector) != FULL_SIZE:
                return None
            if not all(isinstance(v, (int, float)) and 0.0 <= v <= 1.0
                       for v in vector):
                return None
            clean.append([float(v) for v in vector])
        return clean

    def note(self, name: str, record: Record, scenes: List[int],
             vectors: List[List[float]]) -> None:
        """Запоминает видео: имя, честные числа, сцены, признаки кадров.

        Повторное имя переписывается (кадры правили поверх —
        перечитали, прежние сцены устарели). Потолок MAX_FILMS уносит
        самую старую запись (порядок словаря — порядок записи).
        """
        self._items.pop(name, None)
        self._items[name] = (record, list(scenes),
                             [list(one) for one in vectors])
        while len(self._items) > MAX_FILMS:
            oldest = next(iter(self._items))
            del self._items[oldest]
        self._save()

    def has(self, name: str) -> bool:
        """Правда ли, что видео уже видел (по имени папки)."""
        return name in self._items

    def record(self, name: str) -> Optional[Record]:
        """Числа просмотра видео: (имя, всего, посмотрел, шаг, битых) / None."""
        found = self._items.get(name)
        return found[0] if found is not None else None

    def scenes(self, name: str) -> Optional[List[int]]:
        """Сцены видео: номера просмотренных кадров, где менялась
        картинка (первый — всегда 0) / None (не видел)."""
        found = self._items.get(name)
        return found[1] if found is not None else None

    def vectors(self, name: str) -> Optional[List[List[float]]]:
        """Признаки просмотренных кадров видео (цвет + форма) / None."""
        found = self._items.get(name)
        return found[2] if found is not None else None

    def names(self) -> List[str]:
        """Имена увиденных видео в порядке просмотра."""
        return list(self._items)

    def count(self) -> int:
        """Сколько видео в видеотеке (для «статуса» и проверок)."""
        return len(self._items)
