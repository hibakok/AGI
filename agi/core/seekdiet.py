# -*- coding: utf-8 -*-
"""ДИЕТА УМА: какой источник опыта кормит следующим (этап 561).

Зачем: прежде добыча шла двумя кусками — Википедия почти всегда и каждая восьмая порция код;
новорождённый сперва читал почти миллион токенов заметок о самом репозитории. Уму нужны
разные пищи — проза энциклопедии, истории, живые вопросы и ответы, код, знание о себе —
и в задуманных долях, а не «что успело добыться». Диета не знает ни сети, ни диска:
только имена источников, их доли и вопрос «доступен ли сейчас».

Кирпичик: Diet(доли).next(доступен) -> имя источника или None (доступных нет).
Правило круга — плавное взвешенное чередование: на каждом обращении каждый доступный
источник получает свой вес, говорит тот, у кого больше, и с него списывается весь круг.
Доля соблюдается точно на длинном отрезке и чередуется ровно, а не кучками. Недоступный
источник (офлайн, квота, потолок, исчерпан) пропускается без счёта; когда вернётся —
входит сразу, но наверстывать пропущенное не будет.
"""
from __future__ import annotations

from typing import Callable, Dict, Optional

DIET = {"сеть": 38.0, "книга": 28.0, "вопросы": 19.0, "код": 10.0, "себя": 5.0}
"""Доли по умолчанию (сумма 100): «сеть» — Википедия, «книга» — Project Gutenberg,
«вопросы» — Stack Exchange, «код» — стандартная библиотека Python, «себя» — документация
репозитория."""


class Diet:
    """Смесь источников: имена, доли и круг очерёдности."""

    def __init__(self, shares: Dict[str, float] = None) -> None:
        self.shares = {name: float(weight) for name, weight in (shares or DIET).items() if weight > 0}
        if not self.shares:
            raise ValueError("диета без источников")
        self.total = sum(self.shares.values())
        self.credit = {name: 0.0 for name in self.shares}   # сколько круга источник уже «накопил»
        self.served = {name: 0 for name in self.shares}     # сколько раз кормил

    def next(self, alive: Callable[[str], bool]) -> Optional[str]:
        """Имя следующего доступного источника; alive(имя) -> доступен ли сейчас; None — доступных нет."""
        live = [name for name in self.shares if alive(name)]
        if not live:
            return None
        total = sum(self.shares[name] for name in live)   # круг — только из доступных: пропорции между ними держатся
        for name in live:
            self.credit[name] = min(self.credit[name] + self.shares[name], total)
        best = max(live, key=lambda name: self.credit[name])
        self.credit[best] -= total
        self.served[best] += 1
        return best

    def share(self, name: str) -> float:
        """Доля источника в диете (0 — источника нет)."""
        return self.shares.get(name, 0.0) / self.total
