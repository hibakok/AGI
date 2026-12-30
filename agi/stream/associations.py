# -*- coding: utf-8 -*-
"""Память связей: слово тянет за собой слова, бывшие рядом, с любого расстояния (этап 492).

ДИАГНОЗ ПО ЗАМЕРУ (сессия 282; scripts/probe492_bind.py): после урока
школы на связующем слове ответа («…«ворона» — это — «?»») у счёта, весов,
глубины и коры вероятности всех кандидатов равны и ничтожны: предмет
стоит за пределами поля зрения взглядов, а точный узел счёта при первом
показе не заводится (ленивая глубина) и наполовину не доверяет себе
(Witten–Bell: один показ — лямбда 0,5). Программа слышала «ворона —
птица», но предсказать «птицу» после «вороны» не может: нет СВЯЗЫВАНИЯ с
одного показа.

ЛЕКАРСТВО — память связей (аналог быстрых весов и внимания в нейросетях).
В каждом обороте:
- ПОЗИЦИОННАЯ связь слова ОТВЕТА — с каждым из следующих SPAN слов НА
  ИХ РАССТОЯНИИ (строка «слово, d»): так повтор «ворона» в ответе — с
  «птица» через шесть слов, «столица» — с «россии» через одно;
  расстояние даёт порядок (в книге — все слова);
- связь ФРАЗЫ: каждое слово фразы — с каждым словом ответа без
  расстояния (строка «слово, 0»): так предмет вопроса досягает своего
  определения, даже если ответ его не повторяет. Слова фразы позиционных
  строк не имеют: у предмета вопроса и его повтора в ответе разное
  окружение (для повтора «ворона → точка через 8 слов» верно, для
  предмета вопроса на том же расстоянии — ложный друг; замер сессии 282).
Связь получает голос лишь ПОСЛЕ вычета ожидаемого: доля слова-ответа в
строке против его доли в СРЕДНЕЙ строке того же расстояния. Слово,
которое бывает после всех ключей одинаково («это», «вы», «сказали» —
шаблон любого ответа), получает ноль; слово, которое бывает только после
этого ключа, — почти весь голос. Голос ключа — его редкость: слово,
бывшее ключом так же часто, как самое частое (вопросное слово каждого
урока), молчит. Один показ даёт связку без порога встреч и без ключевых
слов. Неподкреплённая связь тает (DECAY на каждом новом показе строки) и
срезается ниже FLOOR при переполнении.

Кирпичики (вход → выход → функция):
- Associations.learn (слова оборота, где начинается ответ → число новых связей);
- Associations.spread (контекст с маркерами → (масса, сосредоточенность)
  по словам-связям или None, когда связей с голосом нет): масса слова —
  сильнейший голос ключа плюс половина согласия остальных (кап 1),
  сосредоточенность — сумма квадратов голосов (голос высок, когда
  немного ключей говорят в один голос, а не много ключей понемногу);
- Associations.__len__ (число связей); to_json/from_json (хранение).
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Tuple

from .tokens import PAD_ID, USER_ID, AGENT_ID, FILE_ID, EVENT_ID, BEGIN_ID, END_ID

BUDGET = 300000   # потолок связей в памяти (выше — режутся тающие)
SPAN = 8          # на сколько слов вперёд слово связывается со следующими
DECAY = 0.9       # вес прежних связей строки при каждом новом показе строки
FLOOR = 0.5       # легче этого веса связь срезается при переполнении
SKIP = (PAD_ID, USER_ID, AGENT_ID, FILE_ID, EVENT_ID, BEGIN_ID, END_ID)   # служебные номера — не слова

Unit = Tuple[int, int]                     # (слово, расстояние): строка связей
Spread = Tuple[Dict[int, float], Dict[int, float]]


class Associations:
    """Связи «(слово, расстояние) → {слово: вес}» и средняя строка каждого расстояния."""

    def __init__(self, budget: int = BUDGET) -> None:
        self.links: Dict[Unit, Dict[int, float]] = {}
        self.rates: Dict[Unit, float] = {}   # (слово, d) -> сумма долей по строкам расстояния d
        self.rows: Dict[int, int] = {}        # d -> число строк этого расстояния
        self.asked: Dict[int, int] = {}       # слово -> в скольких оборотах бывало ключом
        self.top = 0                          # самое большое asked (мерило редкости ключа)
        self.budget = budget

    def __len__(self) -> int:
        """Число живых связей."""
        return sum(len(row) for row in self.links.values())

    def learn(self, words: List[int], far_from: int = -1, span: int = SPAN) -> int:
        """Один оборот словами (без служебных номеров): позиционные связи (слово —
        с каждым из следующих span слов на их расстоянии); слова до far_from
        (фраза) — с каждым словом ответа без расстояния (0). -> число новых связей."""
        if far_from < 0:
            far_from = len(words)            # ответа нет (книга): только позиционные
        fresh: Dict[Unit, set] = {}
        for at, key in enumerate(words[far_from:], start=far_from):   # позиционные — слова ответа (в книге — все)
            for d in range(1, span + 1):
                j = at + d
                if j >= len(words):
                    break
                if words[j] != key:
                    fresh.setdefault((key, d), set()).add(words[j])
        answer = set(words[far_from:])
        for key in set(words[:far_from]):
            fresh.setdefault((key, 0), set()).update(answer)   # и свой повтор в ответе (сигнал копирования)
        if not fresh:
            return 0
        new = 0
        for key in set(words):
            self.asked[key] = self.asked.get(key, 0) + 1
        self.top = max(self.top, max(self.asked.values())) if self.asked else 0
        for unit, values in fresh.items():
            row = self.links.get(unit)
            if row is None:
                row = self.links[unit] = {}
                self.rows[unit[1]] = self.rows.get(unit[1], 0) + 1
            else:
                self._restate(row, unit[1], -1.0)
                for other in row:   # прежние связи строки тают
                    row[other] *= DECAY
            for one in values:
                if one not in row:
                    new += 1
                row[one] = row.get(one, 0.0) + 1.0
            self._restate(row, unit[1], 1.0)
        self._prune()
        return new

    def _restate(self, row: Dict[int, float], d: int, sign: float) -> None:
        """Снять (sign −1) или добавить (sign +1) доли строки в среднюю строку расстояния d."""
        rowsum = sum(row.values())
        if rowsum <= 0.0:
            return
        for value, count in row.items():
            unit = (value, d)
            self.rates[unit] = self.rates.get(unit, 0.0) + sign * count / rowsum

    def _prune(self) -> None:
        """Выше бюджета — срезать тающие связи и пересчитать средние строки."""
        if len(self) <= self.budget:
            return
        for unit, row in self.links.items():
            for value in [one for one, weight in row.items() if weight < FLOOR]:
                del row[value]
        self.links = {unit: row for unit, row in self.links.items() if row}
        rates: Dict[Unit, float] = {}
        rows: Dict[int, int] = {}
        for unit, row in self.links.items():
            rows[unit[1]] = rows.get(unit[1], 0) + 1
            self._restate_into(rates, row, unit[1])
        self.rates, self.rows = rates, rows

    @staticmethod
    def _restate_into(rates: Dict[Unit, float], row: Dict[int, float], d: int) -> None:
        """Добавить доли строки в заданный словарь (пересчёт с нуля)."""
        rowsum = sum(row.values())
        if rowsum > 0.0:
            for value, count in row.items():
                rates[(value, d)] = rates.get((value, d), 0.0) + count / rowsum

    def voice(self, key: int) -> float:
        """Голос ключа 0..1: редкость — 1 − asked / самое частое asked."""
        return max(0.0, 1.0 - self.asked.get(key, 0) / self.top) if self.top else 0.0

    def spread(self, ctx: List[int]) -> Optional[Spread]:
        """Распределение связки для контекста (фраза, знак Агни, порождённое): (масса,
        сосредоточенность) или None. Слова фразы — строка 0 и позиционная; порождённые —
        только позиционная (расстояние до следующего слова)."""
        words = [one for one in ctx if one != AGENT_ID and one not in SKIP]   # расстояния — только по словам
        agent_at = len(ctx) if AGENT_ID not in ctx else len([one for one in ctx[:ctx.index(AGENT_ID)]
                                                             if one not in SKIP])
        units = set()
        for at, key in enumerate(words):
            if at < agent_at:              # слово фразы: связь с любым словом ответа без расстояния
                units.add((key, 0))
            else:                         # порождённое слово: позиционные строки (и внутри ответа)
                d = len(words) - at       # расстояние до следующего слова
                if d <= SPAN:
                    units.add((key, d))
        base: Dict[int, float] = {}
        focus: Dict[int, float] = {}
        votes: Dict[int, List[float]] = {}
        for unit in units:
            row = self.links.get(unit)
            if not row:
                continue
            weight = self.voice(unit[0])
            d = unit[1]
            rows = self.rows.get(d, 0)
            if not weight or not rows:
                continue
            rowsum = sum(row.values())
            over: Dict[int, float] = {}
            total = 0.0
            for value, count in row.items():
                extra = count / rowsum - self.rates.get((value, d), 0.0) / rows
                if extra > 0.0:   # больше, чем в средней строке: своё слово ключа
                    over[value] = extra
                    total += extra
            if not total:
                continue   # у ключа своих слов нет (сплошной шаблон)
            for value, extra in over.items():
                purity = weight * extra / total   # голос ключа: его редкость × доля избытка
                votes.setdefault(value, []).append(purity)
        if not votes:
            return None
        for value, ones in votes.items():
            ones.sort(reverse=True)
            lead = ones[0] + 0.5 * sum(ones[1:])   # сильнейший голос целиком, согласие остальных — половиной
            base[value] = min(1.0, lead)
            focus[value] = min(1.0, sum(one * one for one in ones))   # сосредоточенность: сумма квадратов голосов
        return base, focus

    def to_json(self) -> dict:
        """Словарь для файла данных (ключи — строками, как требует json)."""
        return {"asked": {str(k): v for k, v in self.asked.items()},
                "links": {"{},{}".format(*unit): {str(value): weight for value, weight in row.items()}
                          for unit, row in self.links.items()}}

    @classmethod
    def from_json(cls, data: dict, budget: int = BUDGET) -> "Associations":
        """Память из словаря файла данных (пустой словарь — пустая память)."""
        memory = cls(budget)
        memory.asked = {int(k): int(v) for k, v in data.get("asked", {}).items()}
        memory.top = max(memory.asked.values()) if memory.asked else 0
        for unit, row in data.get("links", {}).items():
            key, d = unit.split(",")
            memory.links[(int(key), int(d))] = {int(value): float(weight) for value, weight in row.items()}
        for unit, row in memory.links.items():
            memory.rows[unit[1]] = memory.rows.get(unit[1], 0) + 1
            cls._restate_into(memory.rates, row, unit[1])
        return memory
