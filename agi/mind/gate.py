# -*- coding: utf-8 -*-
"""ПАМЯТЬ-КОРА: выученный вентиль «нейронный прогноз / память» (этап 556).

Зачем: счёт (associate.py) помнит виденное точно, глубина (deep.py) переносит опыт
на новый контекст. Смесь взглядов (mixer.py) мешала их ОДНИМИ весами для всех
фраз — долей побед в состязании. Но какой взгляд прав, зависит от САМОЙ фразы:
после знакомых слов верен счёт, после незнакомого сочетания — глубина. Вентиль
решает это на скрытом состоянии коры: λ(h) = σ(v·h + b) — доля глубины в смеси
для контекста, который кора только что видела (h — её скрытое состояние последней
позиции). Это kNN-LM-вентиль (Khandelwal и др., 2020), только память — счёт ума.

Обучение — тем же потоком, без режима: на каждом состязании взглядов ум знает
настоящий продолжатель и обе его вероятности; потеря смеси −log(λ·p_глубина +
(1−λ)·p_счёт) дифференцируется по λ аналитически, градиент по v и b — шагом.

Кирпичики: Gate(d, lr); Gate.mix(h) -> λ; Gate.learn(h, p_deep, p_count) -> потеря;
Gate.share(h, shares) -> веса взглядов с долей глубины λ(h) (до GATE_MIN наблюдений
— прежние веса); Gate.to_list()/from_list() — хранение.
"""
from __future__ import annotations

import math
from typing import List, Sequence, Tuple

GATE_MIN = 50      # наблюдений до первого голоса вентиля (молодой — прежние веса)
FLOOR = 1e-9       # наименьшая вероятность в смеси (лог конечен)


class Gate:
    """Вентиль «глубина или счёт» по скрытому состоянию коры."""

    def __init__(self, d: int, lr: float = 0.05) -> None:
        self.d = int(d)
        self.lr = float(lr)
        self.v = [0.0] * self.d
        self.b = 0.0
        self.seen = 0                      # сколько наблюдений выучено
        self.deep_right = 0                # сколько раз глубина была вернее счёта (мера)

    def mix(self, h: Sequence[float]) -> float:
        """Доля глубины в смеси для скрытого состояния h: σ(v·h + b)."""
        z = self.b + sum(w * x for w, x in zip(self.v, h))
        if z > 30.0:
            return 1.0
        if z < -30.0:
            return 0.0
        return 1.0 / (1.0 + math.exp(-z))

    def learn(self, h: Sequence[float], p_deep: float, p_count: float) -> float:
        """Одно наблюдение: вероятности настоящего продолжателя у глубины и счёта.
        -> потеря смеси ДО шага. Градиент −log(λ·p_d + (1−λ)·p_c) по λ:
        −(p_d − p_c)/(λ·p_d + (1−λ)·p_c); по z — умножить на λ·(1−λ)."""
        lam = self.mix(h)
        whole = max(FLOOR, lam * p_deep + (1.0 - lam) * p_count)
        g = -(p_deep - p_count) / whole * lam * (1.0 - lam)
        for i in range(self.d):
            self.v[i] -= self.lr * g * h[i]
        self.b -= self.lr * g
        self.seen += 1
        self.deep_right += p_deep > p_count
        return -math.log(whole)

    def share(self, h: Sequence[float], shares: Sequence[float]) -> Tuple[float, ...]:
        """Веса взглядов для ответа: доля глубины (последний взгляд) — λ(h), остальные
        веса делят остаток пропорционально прежнему. Молодой вентиль (меньше GATE_MIN
        наблюдений) или пустое состояние — прежние веса."""
        if self.seen < GATE_MIN or not h or len(shares) < 2:
            return tuple(shares)
        lam = min(max(self.mix(h), 0.02), 0.98)
        rest = sum(shares[:-1])
        if rest <= 0.0:
            return tuple(shares)
        k = (1.0 - lam) / rest
        return tuple(s * k for s in shares[:-1]) + (lam,)

    def grown(self, d: int) -> "Gate":
        """Вентиль ВЫРОСШЕЙ коры ширины d (этап 566): скрытое состояние перенесённой коры — k копий
        прежнего, поэтому k копий весов, делённых на k, дают ту же долю σ(v·h + b), и выученное не
        теряется; ширина не кратна — новый вентиль."""
        k, rest = divmod(int(d), self.d)
        gate = Gate(d, self.lr)
        if self.d and not rest and k >= 1:
            gate.v = [w / k for _ in range(k) for w in self.v]   # скрытое состояние выросшей коры — k блоков копий
            gate.b, gate.seen, gate.deep_right = self.b, self.seen, self.deep_right
        return gate

    # ---- хранение ------------------------------------------------------------

    def to_list(self) -> list:
        """Вентиль как список чисел: [seen, b, v…]."""
        return [self.seen, self.b] + list(self.v)

    @classmethod
    def from_list(cls, data, d: int) -> "Gate":
        """Из списка записи; чужой формат или иная ширина — новый вентиль."""
        gate = cls(d)
        try:
            seen, bias = int(data[0]), float(data[1])
            weights = [float(x) for x in data[2:]]
            if len(weights) != d:
                return gate
            gate.seen, gate.b, gate.v = seen, bias, weights
        except (TypeError, ValueError, IndexError):
            return cls(d)
        return gate
