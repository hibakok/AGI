# -*- coding: utf-8 -*-
"""Состязание взглядов и смесь их прогнозов.

В уме три взгляда на «что дальше»: счёт (associate.py), векторы (embed.py) и
глубина (deep.py — Башня). Какой из них лучше, ум узнаёт из опыта, а не из
правила. На потоке каждые CONTEST_EVERY слов устраивается состязание: каждый
взгляд называет свой лучший продолжатель; взгляд побеждает, если назвал
настоящий. Доля побед (сглаженная одной победой на взгляд) задаёт вес взгляда
в смеси. Счёт силён на виденном точно, векторы — на похожих формах, глубина —
на смысле фразы: пропорция вырастает из самого опыта.

Кирпичики: Mixer(views=3).judge(truth, *bests) — одно состязание (best — номер
лучшей догадки взгляда или None); Mixer.share() -> веса взглядов (сумма 1);
blend(forecasts, shares, top) -> [(номер, вероятность)] — смесь любого числа
прогнозов; merge(forecast_a, forecast_b, share, top) — смесь двух прогнозов
(обёртка blend для двух взглядов: ей пользуются замер 531 и его проверка).
"""
from __future__ import annotations

from typing import Sequence, Tuple


class Mixer:
    """Счёт побед взглядов и смесь их прогнозов."""

    def __init__(self, views: int = 3) -> None:
        self.wins = [1] * views     # по одной победе заранее — сглаживание
        self.contests = 0
        self.hits = [0] * views    # верные догадки без сглаживания (для мер)

    def judge(self, truth: int, *bests) -> None:
        """Состязание: чей лучший продолжатель оказался настоящим (не назвал — не победил)."""
        for view, best in enumerate(bests[:len(self.wins)]):
            won = best == truth
            self.wins[view] += won
            self.hits[view] += won
        self.contests += 1

    def share(self) -> Tuple[float, ...]:
        """Веса взглядов в смеси, сумма 1."""
        whole = sum(self.wins)
        return tuple(won / whole for won in self.wins)


def blend(forecasts: Sequence[Sequence[Tuple[int, float]]], shares: Sequence[float],
          top: int = 10) -> list:
    """Смесь любого числа прогнозов: прогноз пустого взгляда не участвует, его вес
    делится между остальными; каждый прогноз нормируется, вес взгляда умножается
    на его вероятность предмета."""
    live = [(forecast, share) for forecast, share in zip(forecasts, shares) if forecast]
    if not live:
        return []
    whole = sum(share for _, share in live) or 1.0
    mixed = {}
    for forecast, share in live:
        size = sum(p for _, p in forecast) or 1.0
        for item, p in forecast:
            mixed[item] = mixed.get(item, 0.0) + share / whole * p / size
    return sorted(mixed.items(), key=lambda kv: -kv[1])[:top]


def merge(forecast_a: Sequence[Tuple[int, float]], forecast_b: Sequence[Tuple[int, float]],
          share: Sequence[float], top: int = 10) -> list:
    """Смесь двух прогнозов по весам двух взглядов."""
    return blend([forecast_a, forecast_b], tuple(share[:2]), top)
