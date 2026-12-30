# -*- coding: utf-8 -*-
"""Взгляд СВЯЗКИ: слово фразы тянет за собой слово ответа с любого расстояния (этап 492).

ДИАГНОЗ ПО ЗАМЕРУ (сессия 282, сессия 281 открыла рану): взгляд повтора
(этап 491) приносит в ответ слова самого вопроса (предмет), но связку
«ворона → птица» не несёт: счёт n-грамм не дотягивается до предмета,
признаки весов и коры смотрят на последние токены, точный узел счёта при
первом показе не заводится. Ученик называет чужое определение.

ЛЕКАРСТВО — взгляд связки над памятью связей (associations.py): в
порождении слова текущей фразы (включая слово-предмет, даже скопированное
в ответ) тянут свои слова-ответы; вероятность слова получает примесь
p + вентиль · (доля · масса + (1 − доля) · сосредоточенность) · (1 − p).
Доля учится в школе на СВЯЗАННЫХ словах ответа по потерям против счёта
(тем же правилом, что доли весов и повтора); сосредоточенность даёт
голос с первого показа — до того, как доля выучена. Вентиль «когда
связывать» учится в школе по парам последних слов (после «— «» ответ
бывал связанным — после «это —» не бывало). Связи растут из ЛЮБОЙ пары
(живой оборот и школа), доля и вентиль — только из школьных пар (живая
смесь без школы побитово прежняя, как у взгляда повтора).

Кирпичики (вход → выход → функция):
- _assoc_turn(ids, school) → None — пара оборота: связи всегда, доля с вентилем — в школе;
- _assoc_share(keys, agent_ids, lead) → None — доля и вентиль по одной школьной паре: мера на каждом слове ответа, как в порождении (до учёта связей пары);
- _assoc_amount(sym, base, focus) → 0..1 — сила связки слова;
- _assoc_spread(ctx) → (масса, сосредоточенность) / None — распределение для порождения;
- _assoc_gate(ctx) → 0..1 — вентиль «когда связывать»;
- _assoc_mix(prob, sym, spread, ctx) → float — примесь связки к вероятности слова;
- _assoc_json / _assoc_load(data) → запись и чтение склада;
- _assoc_line() → str — часть строки «статус».
"""
from __future__ import annotations

from math import exp, log
from typing import Dict, List, Optional, Tuple

from .associations import Associations, Spread
from .tokens import END_ID, PAD_ID, USER_ID, AGENT_ID, FILE_ID, EVENT_ID, BEGIN_ID

SKIP = (PAD_ID, USER_ID, AGENT_ID, FILE_ID, EVENT_ID, BEGIN_ID)   # служебные номера — не слова фразы
NEUTRAL = 0.5     # вентиль пары слов, которую школа не видела


class AssocMix:
    """Примесь фасада Stream: взгляд связки, его доля и вентиль."""

    def _assoc_init(self) -> None:
        self.assoc = Associations()
        self.ashare = 0.0        # доля взгляда в смеси (учится в школе)
        self.assocgate: Dict[Tuple[int, int], float] = {}   # вентиль «когда связывать»

    def _assoc_turn(self, ids: List[int], school: bool) -> None:
        """Пара оборота: связи из слов фразы и слов ответа; в школе — сначала доля и вентиль."""
        cut = ids.index(END_ID)          # фраза — до первого конца, ответ — после знака Агни
        user, agent = ids[1:cut], ids[cut + 2:-1]
        keys = [one for one in user if one not in SKIP]
        if school:
            self._assoc_share(keys, agent, ids[:cut + 2][-self.config.order:])
        answer = [one for one in agent if one not in SKIP]
        self.assoc.learn(keys + answer, far_from=len(keys))   # и внутри ответа («столица» — с «россии»)

    def _assoc_share(self, keys: List[int], agent_ids: List[int], lead: List[int]) -> None:
        """Доля и вентиль по одной школьной паре — как в порождении: на каждом слове ответа
        связка (по словам фразы и сказанному ДО него) против счёта; мера — до учёта связей пары."""
        so_far = [USER_ID] + list(keys) + [AGENT_ID]   # контекст порождения: фраза, знак Агни, сказанное
        ctx = list(lead)
        hashes = self.counter.hashes(lead)
        view_losses: List[float] = []
        count_losses: List[float] = []
        for sym in agent_ids:
            spread = self.assoc.spread(so_far)
            heard = spread is not None and spread[0].get(sym, 0.0) > 0.0
            if heard and sym not in SKIP:
                view_losses.append(-log(self._assoc_amount(sym, spread[0], spread[1])))
                count_losses.append(-log(self.counter.probs(hashes, [sym])[0]))
            key = (ctx[-2], ctx[-1])   # вентиль по месту: после каких двух слов ответ бывал связанным
            self.assocgate[key] = 0.8 * self.assocgate.get(key, NEUTRAL) + 0.2 * heard
            so_far.append(sym)
            ctx.append(sym)
            hashes = self.counter.extend(hashes, sym)
        if view_losses:
            view_loss = sum(view_losses) / len(view_losses)
            count_loss = sum(count_losses) / len(count_losses)
            weight = 1.0 / (1.0 + exp(min(50.0, view_loss - count_loss)))
            self.ashare = weight if self.ashare == 0.0 else 0.9 * self.ashare + 0.1 * weight

    def _assoc_amount(self, sym: int, base: Dict[int, float], focus: Dict[int, float]) -> float:
        """Сила связки слова: выученная доля × масса + (1 − доля) × сосредоточенность."""
        mass = base.get(sym, 0.0)
        if mass <= 0.0:
            return 0.0
        return self.ashare * mass + (1.0 - self.ashare) * focus.get(sym, 0.0)

    def _assoc_spread(self, ctx: List[int]) -> Optional[Spread]:   # ctx — вопрос и порождённое
        """Распределение связки по словам фразы и уже порождённым (None — связей с голосом нет)."""
        return self.assoc.spread(ctx)   # маркеры и служебные номера разбирает сама память

    def _assoc_gate(self, ctx: List[int]) -> float:
        """Вентиль «когда связывать»: после двух последних слов ответ бывал связанным?"""
        if len(ctx) < 2:
            return NEUTRAL
        return self.assocgate.get((ctx[-2], ctx[-1]), NEUTRAL)

    def _assoc_mix(self, prob: float, sym: int, spread: Spread, ctx: List[int]) -> float:
        """Примесь связки к вероятности слова (смесь линейная, как у повтора)."""
        amount = self._assoc_amount(sym, spread[0], spread[1])
        if amount <= 0.0:
            return prob   # у слова своей связки нет — взгляд не трогает
        return prob + amount * self._assoc_gate(ctx) * (1.0 - prob)

    def _assoc_json(self) -> dict:
        """Часть файла данных: память связей, доля, вентиль."""
        return {"assoc": self.assoc.to_json(), "ashare": self.ashare,
                "assocgate": {"{},{}".format(*k): v for k, v in self.assocgate.items()}}

    def _assoc_load(self, data: dict) -> None:
        """Прочитать память связей, долю и вентиль из файла данных (нет — пустые)."""
        self.assoc = Associations.from_json(data.get("assoc", {}))
        self.ashare = float(data.get("ashare", 0.0))
        self.assocgate = {tuple(int(x) for x in k.split(",")): float(v)
                          for k, v in data.get("assocgate", {}).items()}

    def _assoc_line(self) -> str:
        """Часть строки «статуса» о взгляде связки (пусто, пока связей нет)."""
        if not len(self.assoc):
            return ""
        return ", связки {} (доля {:.0%})".format(len(self.assoc), self.ashare)
