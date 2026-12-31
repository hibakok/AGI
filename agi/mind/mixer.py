# -*- coding: utf-8 -*-
"""Состязание взглядов и смесь их прогнозов.

В уме два взгляда на «что дальше»: счёт (associate.py) и векторы (embed.py).
Какой из них лучше, ум узнаёт из опыта, а не из правила. На потоке каждые
CONTEST_EVERY слов устраивается состязание: каждый взгляд называет свой лучший
продолжатель; взгляд побеждает, если назвал настоящий. Доля побед (сглаженная
одной победой на взгляд) задаёт вес взгляда в смеси. Счёт силён на виденном
точно, векторы — на похожем: пропорция вырастает из самого опыта.

Кирпичики: Mixer.judge(truth, best_a, best_b) — одно состязание (best — номер
лучшей догадки взгляда или None); Mixer.share() -> (вес счёта, вес векторов);
merge(forecast_a, forecast_b, share, top) -> [(номер, вероятность)] — смесь
двух списков прогнозов.
"""
from __future__ import annotations

from typing import List, Sequence, Tuple


class Mixer:
    """Счёт побед взглядов и смесь их прогнозов."""

    def __init__(self) -> None:
        self.wins = [1, 1]     # по одной победе заранее — сглаживание
        self.contests = 0
        self.hits = [0, 0]    # верные догадки без сглаживания (для мер)

    def judge(self, truth: int, best_a, best_b) -> None:
        """Состязание: чей лучший продолжатель оказался настоящим."""
        won_a, won_b = best_a == truth, best_b == truth
        self.wins[0] += won_a
        self.wins[1] += won_b
        self.hits[0] += won_a
        self.hits[1] += won_b
        self.contests += 1

    def share(self) -> Tuple[float, float]:
        """Веса взглядов в смеси: (счёт, векторы), сумма 1."""
        whole = self.wins[0] + self.wins[1]
        return self.wins[0] / whole, self.wins[1] / whole


def _normal(forecast: Sequence[Tuple[int, float]]) -> dict:
    """Прогноз-список в словарь, сумма весов которого равна 1."""
    whole = sum(p for _, p in forecast) or 1.0
    return {i: p / whole for i, p in forecast}


def merge(forecast_a: Sequence[Tuple[int, float]], forecast_b: Sequence[Tuple[int, float]],
          share: Tuple[float, float], top: int = 10) -> List[Tuple[int, float]]:
    """Смесь двух прогнозов: вес взгляда умножается на его вероятность предмета."""
    if not forecast_a:
        return list(forecast_b[:top])
    if not forecast_b:
        return list(forecast_a[:top])
    a, b = _normal(forecast_a), _normal(forecast_b)
    mixed = {i: share[0] * p for i, p in a.items()}
    for i, p in b.items():
        mixed[i] = mixed.get(i, 0.0) + share[1] * p
    return sorted(mixed.items(), key=lambda kv: -kv[1])[:top]
