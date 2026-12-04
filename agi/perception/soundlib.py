# -*- coding: utf-8 -*-
"""Аудиотека: память услышанных звуков между встречами — этап 87, R8.

Память ветви для звуковых потоков (прецеденты — альбом и видеотека):
«имя звука → что услышали», data/sound.json, переживает перезапуск —
следующая встреча помнит звук по имени (без перечитывания семплов),
вопросы о событиях звука (этап 88, soundmind) отвечают по аудиотеке
с источником «из звука».

Формат data/sound.json — список записей (новые в конец):

    ["запись.wav", 4000, 4000, 40, [0.8, …], [0, 20], [35]]
     имя           мс     мс    окон  громкость отрезки паузы

Правила честности (прецеденты — VideoLib и Album):

- потолок MAX_SOUNDS: аудиотека не растёт бесконечно, уходят самые
  старые записи (средний ПК; забытое перечитается из папки опыта
  один раз — отрезки честно вернутся);
- битый файл молча отбрасывается: потеря аудиотеки — худшее, что
  случится, все звуки перечитаются при следующем старте;
- запись валидируется при чтении (имя, числа, громкости, отрезки,
  паузы) — чужой файл не роняет программу и не попадает в аудиотеку;
- числа согласованы: громкостей ровно столько, сколько окон; отрезки
  и паузы — номера окон (первый отрезок — всегда окно 0), по
  возрастанию — записи с выдуманными числами не попадают.

Хранение своё, как у альбома и видеотеки: ветвь восприятия ниже ядра
(импорты только вниз) — свои маленькие кирпичики сохранения (json
через system.files.write_text). ОЗУ без пути — так работают проверки.
"""
from __future__ import annotations

import json
from typing import Dict, List, Optional, Tuple

from ..system import files

# Сколько звуков помнить: уходят самые старые (прецедент — VideoLib.
# MAX_FILMS; звук лёгче видео — записей чуть больше).
MAX_SOUNDS = 100

# Как выглядит запись аудиотеки: имя, всего мс, услышано мс, окон.
Record = Tuple[str, int, int, int]


class SoundLib:
    """Аудиотека услышанных звуков: имя -> (числа, громкости, отрезки,
    паузы)."""

    def __init__(self, path=None):
        """path=None — аудиотека только в ОЗУ (так работают проверки);
        иначе — долговременная: грузится при старте, сохраняется при
        каждой записи.
        """
        self._path = path
        self._items: Dict[str, Tuple[Record, List[float], List[int], List[int]]] = {}
        if self._path is not None:
            self._items = self._parse(self._load())

    def _load(self) -> List[list]:
        """Читает файл аудиотеки: записи или пустой список (битый — тоже)."""
        raw = files.read_text(self._path)
        if raw is None:
            return []
        try:
            records = json.loads(raw)
        except ValueError:
            return []
        return records if isinstance(records, list) else []

    def _save(self) -> None:
        """Сохраняет аудиотеку, если она долговременная (неудача тихая)."""
        if self._path is None:
            return
        records = [list(record) + [levels, segments, pauses]
                   for record, levels, segments, pauses in self._items.values()]
        if not files.write_text(self._path, json.dumps(
                records, ensure_ascii=False)):
            pass  # не сохранилось — аудиотека осталась в ОЗУ, программа жива

    @staticmethod
    def _numbers(record: list) -> Optional[Record]:
        """Числовая часть записи: (имя, всего мс, услышано мс, окон) / None.

        Мусор отбрасывается молча: имя — непустая строка, числа — целые
        ≥ 0, услышано не больше целого (total_ms ≥ heard_ms ≥ 0), окон
        не меньше одного (пустой звук не слушается — decode его не даёт).
        """
        if len(record) != 4:
            return None
        name, total_ms, heard_ms, windows = record
        if not isinstance(name, str) or not name:
            return None
        if any(isinstance(n, bool) or not isinstance(n, int)
               for n in (total_ms, heard_ms, windows)):
            return None
        if total_ms < 0 or not 0 <= heard_ms <= total_ms or windows < 1:
            return None
        return name, total_ms, heard_ms, windows

    def _parse(self, records: List[list]) -> Dict[str, Tuple[Record, List[float], List[int], List[int]]]:
        """Записи из файла -> аудиотека: мусор отбрасывается молча."""
        items: Dict[str, Tuple[Record, List[float], List[int], List[int]]] = {}
        for record in records:
            if not isinstance(record, list) or len(record) != 7:
                continue
            numbers = self._numbers(record[:4])
            if numbers is None:
                continue
            levels, segments, pauses = record[4], record[5], record[6]
            if not isinstance(levels, list) or not isinstance(segments, list) \
                    or not isinstance(pauses, list):
                continue
            if len(levels) != numbers[3]:
                continue  # громкостей столько, сколько окон
            if not all(isinstance(v, (int, float)) and 0.0 <= v <= 1.0
                       for v in levels):
                continue  # громкость окна — доля 0…1
            clean_levels = [float(v) for v in levels]
            clean: List[List[int]] = []
            for marks in (segments, pauses):
                one = [m for m in marks]
                if any(isinstance(m, bool) or not isinstance(m, int)
                       or m < 0 or m >= numbers[3] for m in one):
                    break  # отрезок/пауза — номер окна
                if one != sorted(set(one)):
                    break  # по возрастанию, без повторов
                clean.append(one)
            else:
                if not segments or segments[0] != 0:
                    continue  # первый отрезок — окно 0
                items[numbers[0]] = (numbers, clean_levels, clean[0], clean[1])
                continue
            continue  # мусорные отрезки/паузы — запись не валидна
        return items

    def note(self, name: str, record: Record, levels: List[float],
             segments: List[int], pauses: List[int]) -> None:
        """Запоминает звук: имя, честные числа, громкости, отрезки, паузы.

        Повторное имя переписывается (файл правили поверх —
        перечитали, прежние отрезки устарели). Потолок MAX_SOUNDS
        уносит самую старую запись (порядок словаря — порядок записи).
        """
        self._items.pop(name, None)
        self._items[name] = (record, list(levels), list(segments),
                             list(pauses))
        while len(self._items) > MAX_SOUNDS:
            oldest = next(iter(self._items))
            del self._items[oldest]
        self._save()

    def has(self, name: str) -> bool:
        """Правда ли, что звук уже слышал (по имени файла)."""
        return name in self._items

    def record(self, name: str) -> Optional[Record]:
        """Числа прослушивания звука: (имя, всего мс, мс, окон) / None."""
        found = self._items.get(name)
        return found[0] if found is not None else None

    def levels(self, name: str) -> Optional[List[float]]:
        """Громкости окон звука (0…1 каждое) / None (не слышал)."""
        found = self._items.get(name)
        return found[1] if found is not None else None

    def segments(self, name: str) -> Optional[List[int]]:
        """Отрезки звука: номера окон, где менялся уровень (первый —
        всегда 0) / None."""
        found = self._items.get(name)
        return found[2] if found is not None else None

    def pauses(self, name: str) -> Optional[List[int]]:
        """Паузы звука: номера тихих окон (громче — пауза кончилась) /
        None."""
        found = self._items.get(name)
        return found[3] if found is not None else None

    def names(self) -> List[str]:
        """Имена услышанных звуков в порядке прослушивания."""
        return list(self._items)

    def count(self) -> int:
        """Сколько звуков в аудиотеке (для «статуса» и проверок)."""
        return len(self._items)
