# -*- coding: utf-8 -*-
"""Собственные цели Агни: пробел со спросом становится целью (этап 98, R11 — шаг 1).

Ступень R11 «Цели и инициатива» (docs/Лестница AGI.md, этаж 3
«Автономия»): собственные цели — не только список пользователя.
Система сама ставит цель закрыть пробел, напоминает о ней и сама
закрывает после научения. Первый шаг: цель из карты незнания —
самый ценный пробел со спросом не меньше GOAL_DEMAND (сценарий R11:
«пользователь дважды не получил ответ о теме») становится ЦЕЛЬЮ:
не показом на одну встречу (анти-повтор ценного пробела, этап 94),
а обязательством до закрытия — цель переживает встречи, баннер
напоминает о ней, точный вопрос по делу (unknownvalue.question — тот
же кирпичик) зовёт узнать; наученное закрывает цель событием
(«Моя цель выполнена: «X» — спасибо!»).

Правила честности:

- цель ставится только из настоящих данных: слово спрашивали
  (спрос слепых зон ≥ GOAL_DEMAND), а ответа нет (unknownvalue.best —
  мера ценности этапа 94; контрпримеры и поднятые уважаются);
- одна цель за раз: точность важнее охвата (прецедент — один вопрос
  по одному слову у ценного пробела); открытая цель не меняется
  на «более ценную» — цель это обязательство, а не показ;
- закрытие — событие, а не молчание: слово цели получило факт
  (сказанное определение — close_gained в диалоге; файл опыта —
  гигиена при старте) — цель закрывается с благодарностью;
- потолок MAX_GOALS: открытых целей мало по устройству (одна за
  встречу), потолок защищает память от чужого файла;
- битый файл молча отбрасывается: потеря целей не роняет программу —
  худшее, что случится, цель будет поставлена заново из той же карты.

Формат файла data/owngoals.json — {слово: спрос}:

    {"коралл": 2}

Кирпичик повторяет устройство слепых зон (core/gaps.py) и памяти
о предложенном (core/insights.py): тихие ошибки, ОЗУ без пути —
для проверок. Модуль маленький и самостоятельный: знает систему
файлов и память фактов (word_fact) — ни про консоль, ни про хранение
путей.
"""
from __future__ import annotations

import json
from typing import Dict, List, Optional

from ..system import files
from ..system.files import PathLike

# Спрос (сколько слепых зон несут слово), при котором пробел становится
# целью: сценарий R11 — «пользователь дважды не получил ответ о теме».
GOAL_DEMAND = 2

# Потолок открытых целей: по устройству их одна за раз (точность важнее
# охвата), потолок защищает память от чужого файла.
MAX_GOALS = 10


class OwnGoals:
    """Собственные цели Агни: пробелы со спросом, обязательство до закрытия."""

    def __init__(self, path: Optional[PathLike] = None, meter=None):
        """path=None — цели только в ОЗУ (так работают проверки);
        иначе — долговременные: грузятся при старте, сохраняются
        при каждом событии. meter — журнал петель самоулучшения
        (этап 139, R20 — шаг 1): начало и замыкание петли цели
        пишутся в него; None — цели живут без меры (проверки
        маленьких состояний).
        """
        self._path = path
        self._meter = meter
        self._items: Dict[str, int] = {}
        if self._path is not None:
            self._items = self._parse(files.read_text(self._path))

    def set_goal(self, word: str, demand: int) -> bool:
        """Ставит цель на слово со спросом: True — новая цель.

        Слово нормализуется (как ключи фактов); пустое не ставится.
        Спрос честно хранится максимальным из известных (цель уже
        поставлена — спрос не прячется). Потолок MAX_GOALS: новых
        целей больше потолка не ставится (лишние молча уходят —
        по устройству их одна за встречу).
        """
        from . import text

        key = text.normalize(word)
        if not key or demand < GOAL_DEMAND:
            return False
        known = self._items.get(key, 0)
        if known >= demand:
            return False  # уже поставлена с не меньшим спросом
        if not known and len(self._items) >= MAX_GOALS:
            return False  # потолок: чужой файл не тратит память
        fresh = not known
        self._items[key] = demand
        self._save()
        # Этап 139 (ступень R20 — шаг 1: мера петли): начало петли
        # цели — момент постановки запоминается журналом петель
        # (возраст при закрытии честно переживает перезапуск).
        if fresh and self._meter is not None:
            self._meter.goal_opened(key)
        return True

    def has(self, word: str) -> bool:
        """Правда ли, что на слово поставлена цель (нормализуется)."""
        from . import text

        return text.normalize(word) in self._items

    def demand(self, word: str) -> int:
        """Спрос слова-цели (0 — цели нет)."""
        from . import text

        return self._items.get(text.normalize(word), 0)

    def words(self) -> List[str]:
        """Слова открытых целей по спросу (от спрашиваемых к редким,
        потом алфавит — устойчиво от запуска к запуску)."""
        return sorted(self._items,
                      key=lambda word: (-self._items[word], word))

    def count(self) -> int:
        """Сколько открытых целей."""
        return len(self._items)

    def close_learned(self, memory) -> List[str]:
        """Закрывает цели, чьи слова получили факты: [слова].

        Одно правило закрытия на все источники знания (прецедент —
        close_answered у слепых зон): слово цели с фактом
        (пара или тройка — triples.word_fact, единый взгляд) целью
        быть перестаёт — закрытое удаляется, возвращается список
        закрытых слов для честного события («Моя цель выполнена:
        «X» — спасибо!»). Пустой список — закрывать нечего.
        """
        from . import triples

        closed = [word for word in self._items
                  if triples.word_fact(memory, word) is not None]
        for word in closed:
            del self._items[word]
        if closed:
            self._save()
            # Этап 139 (ступень R20 — шаг 1: мера петли): замкнутый
            # оборот «цель → знание» пишется в журнал живых петель
            # (возраст — от постановки до закрытия, календарём,
            # честно через перезапуски; метки постановки нет — оборот
            # без возраста, а не с выдуманным).
            if self._meter is not None:
                self._meter.goals_closed(closed)
        return closed

    def line(self, state) -> str:
        """Строка баннера об открытой цели: напоминание + точный вопрос.

        «Моя цель — узнать, что такое «X» (спрашивали в N зонах).»
        + точный вопрос по делу (unknownvalue.question — тот же
        кирпичик, что у ценного пробела этапа 94: гипотеза соседей —
        подтверждение, её нет — прямой вопрос). Пустая строка —
        открытых целей нет: показ не шумит.
        """
        from . import unknownvalue

        if not self._items:
            return ""
        word = self.words()[0]
        demand = self._items[word]
        zones = "зоне" if demand == 1 else "зонах"
        head = ("Моя цель — узнать, что такое «{}» (спрашивали в {} "
                "{}).".format(word, demand, zones))
        return head + "\n" + unknownvalue.question(state, word)

    def set_from_map(self, state) -> Optional[str]:
        """Ставит цель из карты незнания: слово цели / None.

        Открытая цель не меняется (цель — обязательство, не показ);
        целей нет — самый ценный пробел (unknownvalue.best, мера
        этапа 94) со спросом не меньше GOAL_DEMAND становится целью
        (сценарий R11: «дважды не получили ответ»). None — цели нет
        и не поставлена (пробелов нет, спрос мал или всё поднято).
        """
        from . import unknownvalue

        if self._items:
            return None
        found = unknownvalue.best(state)
        if found is None:
            return None
        word, _value, demand, _connections = found
        if demand < GOAL_DEMAND:
            return None
        self.set_goal(word, demand)
        return word

    def _save(self) -> None:
        """Сохраняет цели в файл, если они долговременные.

        Неудачное сохранение не роняет программу: цели остаются
        в ОЗУ.
        """
        if self._path is not None:
            files.write_text(
                self._path,
                json.dumps(self._items, ensure_ascii=False, indent=2,
                           sort_keys=True))

    @staticmethod
    def _parse(raw: Optional[str]) -> Dict[str, int]:
        """Текст файла -> цели: только {слово: спрос ≥ GOAL_DEMAND}.

        Чужой формат (списки, не-числа, малый спрос, битый JSON)
        молча отбрасывается — потеря целей не роняет программу.
        """
        if raw is None:
            return {}
        try:
            data = json.loads(raw)
        except ValueError:  # битый JSON
            return {}
        if not isinstance(data, dict) or len(data) > MAX_GOALS:
            return {}
        items: Dict[str, int] = {}
        for word, demand in data.items():
            if (isinstance(word, str) and word
                    and isinstance(demand, int) and not isinstance(demand, bool)
                    and demand >= GOAL_DEMAND):
                items[word] = demand
        return items
