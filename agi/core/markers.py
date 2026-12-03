# -*- coding: utf-8 -*-
"""Выученные маркеры вопроса: слова, растущие из самой речи (этап 66, R4 — шаг 4).

Словарь маркеров (roleparse.MARKERS) врождённый — как окончания
morph.ENDINGS. Цель требует роста без правки кода: понимание должно
учиться само. Этап 66 смотрит на почти понятые вопросы: «опиши москва
плиз» — субъект один, все слова вокруг, кроме «плиз», — маркеры;
единственное незнакомое слово и есть кандидат в маркеры (его находит
roleparse.near_miss, вызов — roles.reply). Слово, встреченное
в таких вопросах достаточно раз (MARKER_EVIDENCE) с достаточным
разбросом субъектов (MARKER_SUBJECTS), само становится маркером —
дальше «москва плиз что» и «назови столицу плиз» понимаются как
вопросы, порядок слов по-прежнему свободен.

Формат файла data/markers.json — список записей-кандидатов:

    [["плиз", 2, "москва", "париж"]]

Первое поле — слово (нормализуется, как ключи фактов), второе —
сколько почти понятых вопросов его заметило, дальше — субъекты
этих вопросов (разные — улика, что слово украшает вопросы вообще,
а не одну фразу: повтор одной фразы — не доказательство, счётчик
повторов живёт у слепых зон). Маркер — кандидат, набравший порог
по обоим числам: запись остаётся со своими уликами («почему»
для будущего показа), отдельного флага нет — данные и есть
доказательство.

Правила честности:

- маркер появляется только из почти понятых вопросов — самих вопросов
  никто не спрашивает, они звучат в живой речи;
- повтор одного субъекта не наращивает улику (множество субъектов
  в записи — без дубликатов);
- потолок MAX_MARKERS: словарь не растёт бесконечно — уходят самые
  старые записи (как у контрпримеров и поднятых кандидатов);
- битый файл молча отбрасывается: потеря выученных маркеров не роняет
  программу — худшее, что случится, слова снова накопят улики.

Кирпичик повторяет устройство контрпримеров (core/counterexamples.py):
тихие ошибки, ОЗУ без пути — для проверок. Модуль маленький
и самостоятельный: знает только system/files и text — ни про память,
ни про консоль.
"""
from __future__ import annotations

import json
from typing import FrozenSet, List, Optional, Set, Tuple

from ..system import files
from ..system.files import PathLike
from . import text

# Сколько почти понятых вопросов нужно слову, чтобы стать маркером:
# одно попадание — случайность, три — закономерность (как порог
# вписывания выводов AUTO_COMMIT_PEERS этапа 49).
MARKER_EVIDENCE = 3

# Сколько разных субъектов должно быть вокруг слова: повтор одной
# фразы («опиши москва плиз» трижды) — не улика, слово может быть
# частью смысла; разные субъекты — слово украшает вопросы само.
MARKER_SUBJECTS = 2

# Сколько кандидатов помнить: словарь не растёт бесконечно — уходят
# самые старые записи (как у контрпримеров и поднятых кандидатов).
MAX_MARKERS = 100


class Markers:
    """Выученные маркеры вопроса: слова, окружающие знакомые субъекты."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — словарь только в ОЗУ (так работают проверки);
        иначе — долговременный: грузится при старте, сохраняется
        при каждой новой улике.
        """
        self._path = path
        self._items: List[Tuple[str, int, List[str]]] = []
        if self._path is not None:
            self._items = self._parse(files.read_text(self._path))

    def note(self, word: str, subject: str) -> bool:
        """Улика для слова: почти понятый вопрос с субъектом (этап 66).

        Возвращает True, если именно этот вопрос сделал слово маркером
        (улики перешли порог MARKER_EVIDENCE вопросов и MARKER_SUBJECTS
        разных субъектов). Повтор субъекта не дублируется; слово
        нормализуется; пустое слово или субъект честно не считаются
        (False). Новая улика — сохранение.
        """
        key = text.normalize(word)
        one = text.normalize(subject)
        if not key or not one:
            return False
        kept = [item for item in self._items if item[0] != key]
        _word, count, subjects = next(
            (item for item in self._items if item[0] == key),
            (key, 0, []))
        count += 1
        if one not in subjects:
            subjects = subjects + [one]
        kept.append((key, count, subjects))
        kept.sort(key=lambda item: item[0])  # порядок устойчив — алфавит
        del kept[:-MAX_MARKERS]
        self._items = kept
        self._save()
        return self.is_learned(key)

    def words(self) -> FrozenSet[str]:
        """Выученные маркеры множеством — для проверок «маркер ли слово»."""
        return frozenset(
            word for word, count, subjects in self._items
            if self._ripe(count, subjects))

    def is_learned(self, word: str) -> bool:
        """Правда ли, что слово — выученный маркер (улики перешли порог)."""
        return text.normalize(word) in self.words()

    def count(self) -> int:
        """Сколько маркеров выучено (для «статуса»)."""
        return len(self.words())

    def items(self) -> List[Tuple[str, int, List[str]]]:
        """Все кандидаты списком (слово, вопросов, субъекты), по алфавиту."""
        return list(self._items)

    @staticmethod
    def _ripe(count: int, subjects: List[str]) -> bool:
        """Перешли ли улики порог: вопросов и разных субъектов достаточно."""
        return count >= MARKER_EVIDENCE and len(subjects) >= MARKER_SUBJECTS

    def _save(self) -> None:
        """Сохраняет кандидатов в файл, если словарь долговременный.

        Запись плоская: [слово, вопросов, субъект, субъект, …] — файл
        читается глазами и правится руками. Неудачное сохранение не
        роняет программу: список остаётся в ОЗУ.
        """
        if self._path is not None:
            files.write_text(
                self._path,
                json.dumps([[word, count] + subjects
                            for word, count, subjects in self._items],
                           ensure_ascii=False, indent=2))

    @staticmethod
    def _parse(raw: Optional[str]) -> List[Tuple[str, int, List[str]]]:
        """Текст файла -> кандидаты: только [слово, число, субъекты].

        Чужой формат (числа, словари, не-список, битый JSON, отрицательный
        счёт) молча отбрасывается — потеря выученных маркеров не роняет
        программу. Субъекты нормализуются и чистятся от дубликатов.
        """
        if raw is None:
            return []
        try:
            data = json.loads(raw)
        except ValueError:  # битый JSON
            return []
        if not isinstance(data, list):
            return []
        items: List[Tuple[str, int, List[str]]] = []
        for record in data:
            if (not isinstance(record, list) or len(record) < 2
                    or not isinstance(record[0], str)
                    or not isinstance(record[1], int)):
                continue
            word = text.normalize(record[0])
            count = record[1]
            if not word or count < 0:
                continue
            subjects: List[str] = []
            for one in record[2:]:
                if isinstance(one, str):
                    key = text.normalize(one)
                    if key and key not in subjects:
                        subjects.append(key)
            items.append((word, count, subjects))
        items.sort(key=lambda item: item[0])
        return items
