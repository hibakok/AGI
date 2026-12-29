# -*- coding: utf-8 -*-
"""Счёт: интерполированная модель переменного порядка над номерами токенов.

Учение — СЧЁТ, а не умножение: узел «контекст -> счётчики продолжений»,
один проход по опыту, операции словаря (скорость C). Контекст порядка
ℓ — хэш последних ℓ токенов (61 бит); модель порядков 0..L. Вероятность
токена — смесь оценок порядков: вес порядка n / (n + альфа) растёт с числом
встреч контекста; токен, не встреченный в контексте, уносит остаток веса
коротким порядкам. Ленивая глубина: узел порядка ℓ заводится только после
того, как контекст порядка ℓ-1 уже встречался (первая встреча детей не
плодит). Онлайновая потеря: каждый токен предсказывается ДО того, как
сосчитан, — это честная мера понимания свежего опыта.

Вход — номера токенов (и контекст); выход — потеря (сумма -ln P),
кандидаты продолжений, число узлов; функция — предсказывать следующий
токен и расти с опытом при ограниченной памяти (обрезка редких узлов).

Кирпичики: Counter.learn (номера -> потеря или None), Counter.loss
(контекст, номера -> сумма -ln P без учёта), Counter.heads (контекст ->
кандидаты с вероятностями), Counter.hashes (номера -> хэши контекстов), Counter.probs (контекст, номера -> вероятности),
Counter.extend (хэши, токен -> новые хэши), Counter.nodes, Counter.prune
(бюджет -> число срезанных узлов).
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

MASK = (1 << 61) - 1
MULT = 1000003
EMPTY: Dict[int, int] = {}
RARE = (1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987)
SURE = 0.55           # предсказанное ДО учёта с такой вероятностью — «уверенно» (поглощение речи)


class Counter:
    """Модель переменного порядка: словари счётчиков по уровням."""

    def __init__(self, order: int = 6, alpha: float = 8.0) -> None:
        self.order = order
        self.alpha = alpha
        self.total: List[Dict[int, int]] = [dict() for _ in range(order + 1)]
        self.kids: List[Dict[int, Dict[int, int]]] = [dict() for _ in range(order + 1)]
        self.ctx: List[int] = [0] * (order + 1)   # живой контекст (хэши последних ℓ токенов)
        self._uni_at = 0        # total[0] на момент последней сортировки частот
        self._uni_top: List[Tuple[int, int]] = []
        self.sure = 0.0         # доля токенов последнего замера, предсказанных с p >= 0.55 ДО учёта

    # --- контексты ---------------------------------------------------------
    def hashes(self, ids: List[int]) -> List[int]:
        """Хэши контекстов 0..L по последним ℓ ≤ L номерам списка."""
        order = self.order
        out = [0] * (order + 1)
        for s in ids[-order:]:
            for level in range(order, 0, -1):
                out[level] = (out[level - 1] * MULT + s + 1) & MASK
        return out

    def extend(self, ctx: List[int], sym: int) -> List[int]:
        """Новые хэши после токена sym (старый список не трогается)."""
        out = list(ctx)
        for level in range(self.order, 0, -1):
            out[level] = (out[level - 1] * MULT + sym + 1) & MASK
        return out

    def floor(self) -> float:
        """Вероятность никогда не встреченного номера (равномерный остаток)."""
        return 1.0 / (len(self.kids[0].get(0, EMPTY)) + 1.0)

    # --- учение ------------------------------------------------------------
    def learn(self, ids: List[int], measure: bool = False, every: int = 1) -> Optional[float]:
        """Сосчитать номера; measure — сумма -ln P каждого токена ДО учёта
        (every > 1 — замер каждого every-го токена: оценка та же, дешевле).

        Один проход по уровням на токен: на уровне контекст сначала
        предсказывает (число встреч ДО этого токена), потом принимается
        в счёт — поэтому замер почти не дороже учёта.
        """
        total, kids, ctx = self.total, self.kids, self.ctx
        order, mult, mask, alpha = self.order, MULT, MASK, self.alpha
        floor = self.floor()
        loss = 0.0
        seen = 0
        sure = 0
        for s in ids:
            seen += 1
            p = 0.0
            rest = 1.0
            look = measure and seen % every == 0
            for level in range(order, -1, -1):
                c = ctx[level]
                n = total[level].get(c)
                if n:
                    kid = kids[level][c]
                    if look:
                        lam = n / (n + trust(n, len(kid), alpha))   # этап 484: доверие по разнообразию
                        k = kid.get(s)
                        if k:
                            p += rest * lam * k / n
                        rest *= 1.0 - lam
                    total[level][c] = n + 1
                    kid[s] = kid.get(s, 0) + 1
                elif level and ctx[level - 1] not in total[level - 1]:
                    pass   # ленивая глубина: контекст-родитель ещё не встречался
                else:
                    total[level][c] = 1
                    kids[level][c] = {s: 1}
                if level < order:
                    ctx[level + 1] = (c * mult + s + 1) & mask
            if look:
                loss -= math.log(p + rest * floor)
                sure += (p + rest * floor) >= SURE
        if measure:
            self.sure = sure / (len(ids) / every)
        return loss * every if measure else None

    def loss(self, ctx: List[int], ids: List[int]) -> float:
        """Сумма -ln P номеров после контекста ctx (без учёта в счётчики)."""
        total, kids, order, alpha = self.total, self.kids, self.order, self.alpha
        floor = self.floor()
        here = list(ctx)
        out = 0.0
        for s in ids:
            p = 0.0
            rest = 1.0
            for level in range(order, -1, -1):
                n = total[level].get(here[level], 0)
                if n:
                    kid = kids[level][here[level]]
                    lam = n / (n + trust(n, len(kid), alpha))   # этап 484: доверие по разнообразию
                    k = kid.get(s, 0)
                    if k:
                        p += rest * lam * k / n
                    rest *= 1.0 - lam
            out -= math.log(p + rest * floor)
            for level in range(order, 0, -1):
                here[level] = (here[level - 1] * MULT + s + 1) & MASK
        return out

    def probs(self, ctx: List[int], ids: List[int]) -> List[float]:
        """Вероятности номеров после контекста ctx (по одному на токен, без учёта)."""
        total, kids, order, alpha = self.total, self.kids, self.order, self.alpha
        floor = self.floor()
        here = list(ctx)
        out = []
        for s in ids:
            p = 0.0
            rest = 1.0
            for level in range(order, -1, -1):
                n = total[level].get(here[level], 0)
                if n:
                    kid = kids[level][here[level]]
                    lam = n / (n + trust(n, len(kid), alpha))   # этап 484: доверие по разнообразию
                    k = kid.get(s, 0)
                    if k:
                        p += rest * lam * k / n
                    rest *= 1.0 - lam
            out.append(p + rest * floor)
            for level in range(order, 0, -1):
                here[level] = (here[level - 1] * MULT + s + 1) & MASK
        return out

    # --- предсказание ------------------------------------------------------
    def heads(self, ctx: List[int], limit: int = 8) -> List[Tuple[int, float]]:
        """Кандидаты продолжения после контекста: [(номер, вероятность)] по убыванию."""
        total, kids, order, alpha = self.total, self.kids, self.order, self.alpha
        plans = []
        rest = 1.0
        cand = set()
        for level in range(order, -1, -1):
            n = total[level].get(ctx[level], 0)
            if n:
                kid = kids[level][ctx[level]]
                lam = n / (n + trust(n, len(kid), alpha))
                plans.append((rest * lam / n, kid))
                rest *= 1.0 - lam
                if level:
                    cand.update(kid)
            if rest < 1e-6:
                break
        if rest > 1e-9:
            cand.update(self._unigram(limit * 4))
        floor = rest * self.floor()
        out = []
        for s in cand:
            p = floor
            for weight, kid in plans:
                c = kid.get(s)
                if c:
                    p += weight * c
            out.append((s, p))
        out.sort(key=_second, reverse=True)
        return out[:limit]

    def _unigram(self, need: int) -> List[int]:
        """Самые частые номера нулевого порядка (пересортировываются редко)."""
        grew = self.total[0].get(0, 0)
        if not self._uni_top or grew > self._uni_at * 1.25:
            self._uni_top = sorted(self.kids[0].get(0, EMPTY).items(),
                                   key=_second, reverse=True)[:max(need, 64)]
            self._uni_at = grew
        return [s for s, _ in self._uni_top[:need]]

    # --- память ------------------------------------------------------------
    def nodes(self) -> int:
        """Число узлов (контекстов со счётчиками) по всем порядкам."""
        return sum(len(one) for one in self.total)

    def prune(self, budget: int) -> int:
        """Срезать редкие узлы, пока память не уложится в бюджет. -> число срезанных.

        Порядок среза: сначала все однократные контексы высоких порядков,
        затем двукратные и т. д. (числа Фибоначчи). Нулевой порядок (частоты
        слов) не срезается никогда.
        """
        cut = 0
        for threshold in RARE:
            if self.nodes() <= budget:
                break
            for level in range(self.order, 0, -1):
                tot, kid = self.total[level], self.kids[level]
                for c in [c for c, n in tot.items() if n <= threshold]:
                    del tot[c]
                    kid.pop(c, None)
                    cut += 1
        return cut


def trust(n: int, kinds: int, alpha: float) -> float:
    """Слабость доверия контексту (Witten–Bell, этап 484): число РАЗНЫХ продолжений,
    каким бы частым ни был контекст, но не меньше alpha/8. Разнообразный контекст
    (много разных продолжений) доверяет себе меньше — иначе частый контекст забирает
    почти всю массу и слово, которого в нём не было, получает почти нуль."""
    return max(kinds, alpha / 8)


def _second(item: Tuple[int, float]) -> float:
    """Второй элемент пары (ключ сортировки кандидатов и частот)."""
    return item[1]
