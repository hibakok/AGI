# -*- coding: utf-8 -*-
"""Память о контрпримерах: слова, чьи выводы отвергнуты (этап 50, ступень R1).

Этап 49 научил Агни вписывать собственные выводы — этап 50 учит их
терять: вывод обязан уметь быть отвергнутым. Пользователь учит слову
другому («запомни берлин = город на шпрее» поверх вывода «берлин =
столица») или говорит «неправда» — вывод откатывается, а слово
запоминается как контрпример: тот же признак больше не кандидат
для этого слова. Вывод не упрямится: не вписывается снова и не
показывается кандидатом (exclude у analogy.hypothesis / candidate).

Запись контрпримера хранит и признак отвергнутого вывода — этап 51
(учёба на поправках) по признаку посчитает, какой вид выводов ошибался,
и остудит его.

Формат файла data/counterexamples.json — список записей:

    [["берлин", "столица"]]

Первое поле — слово (нормализуется, как ключи фактов), второе —
признак отвергнутого вывода. Записи, а не словарь: порядок прихода
важен для потолка (уходят самые старые) и для будущей статистики
этапа 51.

Правила честности:

- контрпример пишется ровно тогда, когда вывод отвергнут (перезапись
  «запомни» другим значением или команда «неправда»);
- подтверждение вывода («запомни берлин = столица» поверх того же
  вывода) контрпримером НЕ становится — это подтверждение, знание
  становится фактом пользователя;
- потолок MAX_COUNTEREXAMPLES: память об отвергнутом не растёт
  бесконечно — уходят самые старые записи;
- битый файл молча отбрасывается: потеря памяти об отвергнутом не
  роняет программу — худшее, что случится, отвергнутый вывод однажды
  будет сделан снова и снова отвергнут.

Кирпичик повторяет устройство поднятых кандидатов (core/insights.py):
тихие ошибки, ОЗУ без пути — для проверок. Модуль маленький
и самостоятельный: знает только system/files и text — ни про память,
ни про консоль.
"""
from __future__ import annotations

import json
from typing import List, Optional, Set, Tuple

from ..system import files
from ..system.files import PathLike
from . import text

# Сколько контрпримеров помнить: отвергнутые выводы редки (нужен порог
# этапа 49), а память не должна расти бесконечно — уходят самые старые.
MAX_COUNTEREXAMPLES = 100


class Counterexamples:
    """Слова, чьи выводы отвергнуты: вывод не упрямится."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — память только в ОЗУ (так работают проверки);
        иначе — долговременная: грузится при старте, сохраняется
        при каждом новом контрпримере.
        """
        self._path = path
        self._items: List[Tuple[str, str]] = []
        if self._path is not None:
            self._items = self._parse(files.read_text(self._path))

    def note(self, word: str, feature: str) -> bool:
        """Запоминает контрпример: True — новый (вывод отвергнут).

        Слово нормализуется (как ключи фактов); признак — значение
        отвергнутого вывода (этап 51 посчитает по нему остывание вида
        выводов). Повтор слова не дублируется (обновляется признак —
        свежее отвержение важнее). Пустое слово честно не запоминается
        (False). Новая запись — сохранение и True.
        """
        key = text.normalize(word)
        if not key:
            return False
        feature_key = text.normalize(feature)
        # Повтор слова не дублируется — обновляется признак (свежее
        # отвержение важнее старого).
        kept = [item for item in self._items if item[0] != key]
        self._items = kept + [(key, feature_key)]
        del self._items[:-MAX_COUNTEREXAMPLES]
        self._save()
        return True

    def known(self, word: str) -> bool:
        """Правда ли, что слово — контрпример (вывод отвергнут)."""
        return text.normalize(word) in self.words()

    def words(self) -> Set[str]:
        """Все слова-контрпримеры множеством — готовый exclude."""
        return {word for word, _feature in self._items}

    def feature_count(self, feature: str) -> int:
        """Сколько отвергнутых выводов с этим признаком (этап 51).

        Статистика поправок: признак, чьи выводы отвергали чаще,
        остывает раньше (порог вписывания растёт) — фундамент ступени
        R10 (самоулучшение методов). Пока считает только этап 51.
        """
        feature_key = text.normalize(feature)
        return sum(1 for _word, one in self._items if one == feature_key)

    def items(self) -> List[Tuple[str, str]]:
        """Все контрпримеры списком (слово, признак), в порядке прихода."""
        return list(self._items)

    def count(self) -> int:
        """Сколько контрпримеров помнится."""
        return len(self._items)

    def _save(self) -> None:
        """Сохраняет контрпримеры в файл, если память долговременная.

        Неудачное сохранение не роняет программу: список остаётся в ОЗУ.
        """
        if self._path is not None:
            files.write_text(
                self._path,
                json.dumps([[word, feature] for word, feature in self._items],
                           ensure_ascii=False, indent=2))

    @staticmethod
    def _parse(raw: Optional[str]) -> List[Tuple[str, str]]:
        """Текст файла -> контрпримеры: только пары строк из списка JSON.

        Чужой формат (числа, словари, не-список, битый JSON) молча
        отбрасывается — потеря памяти об отвергнутом не роняет программу.
        """
        if raw is None:
            return []
        try:
            data = json.loads(raw)
        except ValueError:  # битый JSON
            return []
        if not isinstance(data, list):
            return []
        items: List[Tuple[str, str]] = []
        for record in data:
            if (isinstance(record, list) and len(record) == 2
                    and all(isinstance(part, str) for part in record)):
                word = text.normalize(record[0])
                if word:
                    items.append((word, text.normalize(record[1])))
        return items
