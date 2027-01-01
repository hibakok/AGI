# -*- coding: utf-8 -*-
"""Просчёт вперёд по выученной модели мира и арбитраж с прямым прогнозом (этап 541).

Модель мира ума — его собственный счёт потока (associate.py): после предметов
«состояние + ход» бывает следующее состояние (ход сделан, мир ответил) или
исход. Просчёт читает ТОЧНЫЙ ряд самого длинного известного контекста
(associate.exact) с его уверенностью r: ценность хода = r · (немедленный исход
+ сумма по самым вероятным следующим состояниям «вероятность × лучший там
ход»), а массу, не объяснённую моделью, ценит прямой прогноз исхода (фразы
«состояние + оцениваемый ход + исход партии»). Так нет ложных продолжений из
младших уровней счёта, а длинные миры не теряют сигнал, пока модель не видит
так далеко.

Арбитраж: прямой прогноз и просчёт — два взгляда; после каждой партии
состязание — чей прогноз ближе к настоящему исходу, тот побеждает (ничья —
обоим); доли побед (сглаженные одной победой на взгляд) — веса в смеси.
Непосещённый переход не выдумывается: такой ход ценит прямой прогноз. (Перенос
по похожести кодов состояний — states.code — пробован на этапе 542 и убран:
выбора хода не менял, урок в CHANGELOG 0.527.0.)
Никаких знаний о мире: только предметы потока, их счёт и арифметика ожиданий.

Кирпичики: Foreseer.quality(dist) -> доля побед в распределении исходов (нет
исходов — None); Foreseer.direct(state, action) -> прогноз исхода без просчёта;
Foreseer.value(state, action, vocabulary, depth) -> ценность хода; Foreseer.
best(state, vocabulary, depth) -> ценность лучшего хода в состоянии;
Foreseer.assess(state_text, action, vocabulary) -> (прямой, просчёт, смесь);
Foreseer.judge(result) — состязание по итогам партии и сброс кэша;
Foreseer.share() -> веса.
"""
from __future__ import annotations

from typing import Callable, Dict, List, Optional, Sequence, Tuple

from .states import is_state, state_item, state_items, state_text

WIN = "o:+"
DRAW = "o:="
LOSS = "o:-"
VALUE = "v:"       # метка хода во фразе оценки исхода (в потоке переходов ход — «a:»)
DEPTH = 2          # на сколько своих ходов вперёд ум просчитывает
BREADTH = 2        # сколько самых вероятных продолжений состояния он прослеживает
TRUTH = {"+": 1.0, "=": 0.5, "-": 0.0}


class Foreseer:
    """Просчёт по счёту потока и состязание «прямой прогноз против просчёта»."""

    def __init__(self, mind, legal: Callable[[str, Sequence[str]], Tuple[str, ...]]) -> None:
        self.mind = mind
        self.legal = legal          # ходы, которые мир примет воображённому состоянию
        self.wins = [1, 1]          # по одной победе заранее — сглаживание
        self.contests = 0
        self.tried: List[Tuple[float, float]] = []   # прогнозы (прямой, просчёт) выбранных ходов партии
        self.planned = 0            # сколько раз просчёт был ближе к исходу (для мер)
        self.cache: Dict[Tuple[int, int], float] = {}
        self.outcomes = (mind.lex.id(WIN), mind.lex.id(DRAW), mind.lex.id(LOSS))   # номера исходов в словаре ума

    def quality(self, dist: Dict[int, float]) -> Optional[float]:
        """Доля побед среди исходов распределения (ничья — половина); исходов нет — None."""
        return self._quality(self.outcomes, dist)

    def _quality(self, outcomes: Sequence[int], dist: Dict[int, float]) -> Optional[float]:
        win, draw, loss = (dist.get(item, 0.0) for item in outcomes)
        whole = win + draw + loss
        return (win + 0.5 * draw) / whole if whole > 1e-9 else None

    @property
    def base(self) -> float:
        """Базовая доля побед — из счёта исходов без предыстории (нет исходов — половина)."""
        q = self.quality(self.mind._unigrams())
        return 0.5 if q is None else q

    def _dist(self, state: int, action: str, mark: str) -> Dict[int, float]:
        """Что бывает после «состояние + ход» (mark — метка хода: «a:» переход, «v:» оценка)."""
        return self.mind.assoc.scores([state, self.mind.lex.id(mark + action)])

    def direct(self, state: int, action: str) -> float:
        """Прогноз исхода без просчёта: исход после «предметы состояния + оцениваемый ход»
        (грубый контекст — переносит опыт на похожие состояния)."""
        history = [self.mind.lex.id(item) for item, _ in state_items(state_text(self.mind.lex.name(state)))]
        q = self.quality(self.mind.assoc.scores(history + [self.mind.lex.id(VALUE + action)]))
        return self.base if q is None else q

    def value(self, state: int, action: str, vocabulary: Sequence[str], depth: int) -> float:
        """Ценность хода: часть будущего объясняет модель переходов (немедленный исход +
        лучшие продолжения состояний), остальную массу ценит прямой прогноз исхода."""
        row, r = self.mind.assoc.exact([state, self.mind.lex.id("a:" + action)])
        if row is None:
            return self.direct(state, action)          # непосещённый переход — ценит прямой прогноз
        win, draw, loss = (row.get(item, 0.0) for item in self.outcomes)
        known = win + draw + loss
        total = r * (win + 0.5 * draw)
        if depth > 0:
            futures = sorted(((item, p) for item, p in row.items() if is_state(self.mind.lex.name(item))),
                             key=lambda kv: -kv[1])[:BREADTH]
            for item, p in futures:
                total += r * p * self.best(item, vocabulary, depth - 1)
            known += sum(p for _, p in futures)
        return total + (1.0 - r * known) * self.direct(state, action)

    def best(self, state: int, vocabulary: Sequence[str], depth: int) -> float:
        """Ценность состояния — лучший ход в нём (воображённое состояние: ходы читаются по его доске)."""
        key = (state, depth)
        if key not in self.cache:
            options = self.legal(state_text(self.mind.lex.name(state)), vocabulary)
            self.cache[key] = max((self.value(state, a, vocabulary, depth) for a in options), default=self.base)
        return self.cache[key]

    def assess(self, state_text: str, action: str, vocabulary: Sequence[str]) -> Tuple[float, float, float]:
        """Цена хода: (прямой прогноз, просчёт, смесь по весам состязания)."""
        state = self.mind.lex.id(state_item(state_text)[0])
        direct = self.direct(state, action)
        plan = self.value(state, action, vocabulary, DEPTH)
        share = self.share()
        return direct, plan, share[0] * direct + share[1] * plan

    def share(self) -> Tuple[float, float]:
        """Веса взглядов в смеси, сумма 1."""
        whole = sum(self.wins)
        return tuple(won / whole for won in self.wins)   # type: ignore[return-value]

    def judge(self, result: str) -> None:
        """Состязание по итогам партии: чей прогноз выбранных ходов ближе к исходу."""
        truth = TRUTH[result]
        for direct, plan in self.tried:
            gap_direct, gap_plan = abs(direct - truth), abs(plan - truth)
            if gap_direct < gap_plan:
                self.wins[0] += 1
            elif gap_plan < gap_direct:
                self.wins[1] += 1
                self.planned += 1
            else:
                self.wins[0] += 1
                self.wins[1] += 1
        self.contests += len(self.tried)
        self.tried = []
        self.cache = {}
