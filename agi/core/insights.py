# -*- coding: utf-8 -*-
"""Память о поднятых кандидатах-фактах: баннер не повторяет себя (этап 43).

Этап 41 научил Агни самому замечать закономерности в накопленных
фактах и поднимать кандидата-факта в баннере при старте. Но пока
пользователь не выучил слово, одна и та же закономерность звучала бы
в каждой встрече — баннер шумел бы вчерашней новостью. Этот модуль —
память о предложенном: слово, уже поднятое кандидатом, пропускается
при выборе следующего (параметр skip у analogy.candidate), и в баннере
звучит только новая закономерность; когда все уже звучали — баннер
честно молчит. Гипотеза по слову при вопросе пользователя (этапы 33–35,
«что такое берлин») не тронута: анти-повтор касается только баннера.

Формат файла data/insights.json — список нормализованных слов:

    ["берлин", "марс"]

Правила честности:

- слово запоминается ровно тогда, когда баннер его показал
  (main.run: сначала выбрали кандидата, потом показали и запомнили);
- повтор уже поднятого слова — не новость: note возвращает False,
  баннер молчит;
- потолок MAX_INSIGHTS: память о предложенном не растёт бесконечно —
  уходят самые старые слова (как записи встреч в core/meets.py);
- битый файл молча отбрасывается: потеря памяти о предложенном не
  роняет программу — худшее, что случится, баннер однажды повторится.

Кирпичик повторяет устройство слепых зон (core/gaps.py) и встреч
(core/meets.py): тихие ошибки, ОЗУ без пути — для проверок. Модуль
маленький и самостоятельный: знает только system/files — ни про
память фактов, ни про консоль.
"""
from __future__ import annotations

import json
from typing import List, Optional, Set

from ..system import files
from ..system.files import PathLike
from . import text

# Сколько поднятых кандидатов помнить: новые закономерности появляются
# редко (нужно два соседа одного признака), а память не должна расти
# бесконечно — уходят самые старые слова.
MAX_INSIGHTS = 100


class Insights:
    """Слова, уже поднятые кандидатом-фактом в баннере (анти-повтор)."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — память только в ОЗУ (так работают проверки);
        иначе — долговременная: грузится при старте, сохраняется
        при каждом новом слове.
        """
        self._path = path
        self._items: List[str] = []
        if self._path is not None:
            self._items = self._parse(files.read_text(self._path))

    def note(self, word: str) -> bool:
        """Запоминает поднятое слово: True — новое (первый раз поднято).

        Слово нормализуется (как ключи фактов). Повтор — не новость:
        слово уже звучало, False и баннер не повторяет себя. Пустое
        слово честно не запоминается (False). Новое слово — сохранение
        и True.
        """
        key = text.normalize(word)
        if not key or key in self._items:
            return False
        self._items.append(key)
        del self._items[:-MAX_INSIGHTS]
        self._save()
        return True

    def known(self, word: str) -> bool:
        """Правда ли, что слово уже поднималось (нормализуется)."""
        return text.normalize(word) in self._items

    def words(self) -> Set[str]:
        """Все поднятые слова множеством — готовый skip для выбора."""
        return set(self._items)

    def count(self) -> int:
        """Сколько поднятых слов помнится."""
        return len(self._items)

    def _save(self) -> None:
        """Сохраняет поднятые слова в файл, если память долговременная.

        Неудачное сохранение не роняет программу: список остаётся в ОЗУ.
        """
        if self._path is not None:
            files.write_text(
                self._path,
                json.dumps(self._items, ensure_ascii=False, indent=2))

    @staticmethod
    def _parse(raw: Optional[str]) -> List[str]:
        """Текст файла -> поднятые слова: только строки из списка JSON.

        Чужой формат (числа, словари, не-список, битый JSON) молча
        отбрасывается — потеря памяти о предложенном не роняет программу.
        """
        if raw is None:
            return []
        try:
            data = json.loads(raw)
        except ValueError:  # битый JSON
            return []
        if not isinstance(data, list):
            return []
        words: List[str] = []
        for word in data:
            if isinstance(word, str) and word.strip() and word not in words:
                words.append(word)
        return words
