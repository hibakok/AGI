# -*- coding: utf-8 -*-
"""Счёт: интерполированная модель переменного порядка над номерами токенов.

Учение — СЧЁТ, а не умножение: узел «контекст -> счётчики продолжений»,
один проход по опыту, операции словаря (скорость C). Контекст порядка
ℓ — хэш последних ℓ токенов (61 бит); модель порядков 0..L.

Правило интерполяции (действующее, этап 503) — АБСОЛЮТНАЯ СКИДКА
КНЕЗЕРА–НЕЙ: в контексте c с n наблюдениями продолжение w получает
max(k_w − D)/n, где D — скидка уровня (из данных: D = n1 / (n1 + 2·n2) по
числу продолжений со счётом 1 и 2, границы 0,3–0,95, пересчёт ленивый);
вся снятая масса D·разных продолжений/n уходит оценке короткого порядка.
Уровень частот — по-прежнему Witten–Bell. Прежнее правило (Witten–Bell на всех
уровнях, этап 484) — флаг kn=False для отката и сравнения. Замер
(tools/yardstick.py, 3 начала × 2000 токенов, опыт 100 тыс.): перплексия
счёта 175 → 156 (−11 %); на случайных токенах счёт перестаёт проигрывать
равномерной частоте в 2 раза. Школа ученика (stage492) от правила не зависит:
12/12 дословно и уверенных при обоих правилах.
Ленивая глубина: узел порядка ℓ заводится только после того, как контекст
порядка ℓ-1 уже встречался. Онлайновая потеря: каждый токен предсказывается
ДО того, как сосчитан, — честная мера понимания свежего опыта.

Вход — номера токенов (и контекст); выход — потеря (сумма -ln P),
кандидаты продолжений, число узлов; функция — предсказывать следующий
токен и расти с опытом при ограниченной памяти (обрезка редких узлов).

Кирпичики: Counter.learn (номера -> потеря или None), Counter.loss
(контекст, номера -> сумма -ln P без учёта), Counter.heads (контекст ->
кандидаты с вероятностями), Counter.hashes (номера -> хэши контекстов),
Counter.probs (контекст, номера -> вероятности), Counter.extend
(хэши, токен -> новые хэши), Counter.nodes, Counter.prune
(бюджет -> число срезанных узлов), Counter.refit (скидки -> по всем узлам).
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

MASK = (1 << 61) - 1
MULT = 1000003
EMPTY: Dict[int, int] = {}
RARE = (1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987)
SURE = 0.55           # предсказанное ДО учёта с такой вероятностью — «уверенно» (поглощение)
D_LOW, D_HIGH = 0.3, 0.95   # границы скидки уровня


class Counter:
    """Модель переменного порядка: словари счётчиков по уровням."""

    def __init__(self, order: int = 6, alpha: float = 8.0, kn: bool = True) -> None:
        self.order = order
        self.alpha = alpha
        self.kn = kn          # True — скидка Кнезера–Ней (действующее); False — прежнее правило (Witten–Bell, откат)
        self.total: List[Dict[int, int]] = [dict() for _ in range(order + 1)]
        self.kids: List[Dict[int, Dict[int, int]]] = [dict() for _ in range(order + 1)]
        self.ctx: List[int] = [0] * (order + 1)   # живой контекст (хэши последних ℓ токенов)
        self._uni_at = 0        # total[0] на момент последней сортировки частот
        self._uni_top: List[Tuple[int, int]] = []
        self.sure = 0.0         # доля токенов последнего замера, предсказанных с p >= 0.55 ДО учёта
        self.singles = [0] * (order + 1)    # продолжения со счётом 1 (по уровням)
        self.doubles = [0] * (order + 1)   # продолжения со счётом 2
        self.discount = [0.5] * (order + 1)   # скидка D уровня (лениво — по singles/doubles)
        self._fit = True       # скидки соответствуют узлам

    # --- скидки ------------------------------------------------------------
    def _bump(self, level: int, old: int) -> None:
        """Учёт продолжения со старым счётом old (0, 1 или 2): редкие счётчики уровней."""
        if old == 0:
            self.singles[level] += 1
        elif old == 1:
            self.singles[level] -= 1
            self.doubles[level] += 1
        else:
            self.doubles[level] -= 1
        self._fit = False

    def refit(self) -> None:
        """Пересчитать редкие счётчики по ВСЕМ узлам (после чтения с диска, срезки)."""
        singles, doubles = self.singles, self.doubles
        for level in range(self.order + 1):
            one = two = 0
            for kid in self.kids[level].values():
                for value in kid.values():
                    if value == 1:
                        one += 1
                    elif value == 2:
                        two += 1
            singles[level], doubles[level] = one, two
        self._fit = False

    def _discounts(self) -> List[float]:
        """Скидки уровней: D = n1 / (n1 + 2·n2) в границах D_LOW..D_HIGH (нет данных — 0,5)."""
        if not self._fit:
            for level in range(self.order + 1):
                one, two = self.singles[level], self.doubles[level]
                fitted = one / (one + 2 * two) if one + 2 * two else 0.5
                self.discount[level] = min(D_HIGH, max(D_LOW, fitted))
            self._fit = True
        return self.discount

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

    def seen(self, ctx: List[int], sym: int) -> int:
        """Сколько раз sym шёл после контекста ctx — по самому глубокому УЗЕЛУ, какой есть; 0 — счёт его не встречал.

        Ленивая глубина: узел из нескольких токенов рождается лишь при повторении
        контекста, поэтому при однократных наблюдениях полная глубина пуста, а верен
        первый существующий узел. Однотокенный контекст различает записи с первой
        встречи — потому ключ записи ставят последним токеном ПЕРЕД словом исхода.
        Точная память без сглаживания: ею модель судит исход пары «фраза + ответ»
        (этап 514) — сглаженная вероятность при однократных наблюдениях прижимается
        к средней доле и пары не различает, а число встреч различает."""
        hashes = self.hashes(ctx)
        for level in range(min(self.order, len(ctx)), 0, -1):
            node = self.kids[level].get(hashes[level])
            if node is not None:
                return node.get(sym, 0)
        return 0

    def node_counts(self, ctx: List[int], depth: int) -> Optional[Dict[int, int]]:
        """Счётчики продолжений узла глубины depth (последние depth токенов ctx) или None — узла нет.

        Этап 516: судья исхода (core/outcomejudge.py) читает узел ТОЧНОЙ глубины —
        в нём вся история контекста, тогда как самый глубокий узел при ленивой
        глубине держит лишь наблюдения с своего рождения.
        """
        if depth < 1 or depth > min(self.order, len(ctx)):
            return None
        return self.kids[depth].get(self.hashes(ctx)[depth])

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
        kn = self.kn
        floor = self.floor()
        disc = self._discounts() if kn else None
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
                        if kn and level:
                            d = disc[level]
                            k = kid.get(s, 0)
                            if k > d:
                                p += rest * (k - d) / n
                            rest *= d * len(kid) / n
                        else:
                            lam = n / (n + trust(n, len(kid), alpha))   # этап 484: доверие по разнообразию
                            k = kid.get(s)
                            if k:
                                p += rest * lam * k / n
                            rest *= 1.0 - lam
                    k = kid.get(s, 0)
                    total[level][c] = n + 1
                    kid[s] = k + 1
                    if kn and k < 3:
                        self._bump(level, k)
                elif level and ctx[level - 1] not in total[level - 1]:
                    pass   # ленивая глубина: контекст-родитель ещё не встречался
                else:
                    total[level][c] = 1
                    kids[level][c] = {s: 1}
                    if kn:
                        self._bump(level, 0)
                if level < order:
                    ctx[level + 1] = (c * mult + s + 1) & mask
            if look:
                p += rest * floor
                loss -= math.log(p)
                sure += p >= SURE
        if measure:
            self.sure = sure / (len(ids) / every)
        return loss * every if measure else None

    def _scores(self, ctx: List[int], early: bool = False) -> Tuple[list, float]:
        """Разбор контекста: [(
        вес своего уровня: rest·λ для Witten–Bell / rest для скидки,
        число наблюдений n, продолжения, скидка d)], остаток на пол.
        Правило скидки действует на контекстных уровнях (1..L): свой счёт
        (k − d)/n, уход d·разных продолжений/n; уровень частот (0) всегда
        по Witten–Bell (без скидки — иначе редкие слова теряют массу).
        early — ранний выход при ничтожном остатке (heads; для прежнего правила
        loss/probs идут все уровни — побитово как этап 484)."""
        total, kids, alpha = self.total, self.kids, self.alpha
        kn = self.kn
        disc = self._discounts() if kn else None
        plans = []
        rest = 1.0
        for level in range(self.order, -1, -1):
            n = total[level].get(ctx[level], 0)
            if n:
                kid = kids[level][ctx[level]]
                if kn and level:
                    plans.append((rest, n, kid, disc[level]))
                    rest *= disc[level] * len(kid) / n
                else:
                    lam = n / (n + trust(n, len(kid), alpha))
                    plans.append((rest * lam, n, kid, 0.0))
                    rest *= 1.0 - lam
            if rest < 1e-6 and (early or kn):
                break
        return plans, rest

    def loss(self, ctx: List[int], ids: List[int]) -> float:
        """Сумма -ln P номеров после контекста ctx (без учёта в счётчики)."""
        floor = self.floor()
        here = list(ctx)
        out = 0.0
        for s in ids:
            plans, rest = self._scores(here)
            p = 0.0
            for weight, n, kid, d in plans:
                k = kid.get(s, 0)
                if k > d:
                    p += weight * (k - d) / n
            out -= math.log(p + rest * floor)
            for level in range(self.order, 0, -1):
                here[level] = (here[level - 1] * MULT + s + 1) & MASK
        return out

    def probs(self, ctx: List[int], ids: List[int]) -> List[float]:
        """Вероятности номеров после контекста ctx (по одному на токен, без учёта)."""
        floor = self.floor()
        here = list(ctx)
        out = []
        for s in ids:
            plans, rest = self._scores(here)
            p = 0.0
            for weight, n, kid, d in plans:
                k = kid.get(s, 0)
                if k > d:
                    p += weight * (k - d) / n
            out.append(p + rest * floor)
            for level in range(self.order, 0, -1):
                here[level] = (here[level - 1] * MULT + s + 1) & MASK
        return out

    # --- предсказание ------------------------------------------------------
    def heads(self, ctx: List[int], limit: int = 8) -> List[Tuple[int, float]]:
        """Кандидаты продолжения после контекста: [(номер, вероятность)] по убыванию."""
        plans, rest = self._scores(ctx, early=True)
        levels = [(weight / n, kid, d) for weight, n, kid, d in plans]   # деление — один раз
        cand = set()
        for _weight, kid, _d in levels[:-1]:   # уровень частот (последний) — не кандидат
            cand.update(kid)
        if rest > 1e-9:
            cand.update(self._unigram(limit * 4))
        floor = rest * self.floor()
        out = []
        for s in cand:
            p = floor
            for weight, kid, d in levels:
                k = kid.get(s, 0)
                if k > d:
                    p += weight * (k - d)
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
        слов) не срезается никогда. Редкие счётчики уровней после срезки
        пересчитываются по оставшимся узлам (refit).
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
        if cut:
            self.refit()
        return cut


def trust(n: int, kinds: int, alpha: float) -> float:
    """Слабость доверия контексту (Witten–Bell, этап 484): число РАЗНЫХ продолжений,
    каким бы частым ни был контекст, но не меньше alpha/8. Прежнее правило счёта
    (kn=False) и кандидат в смеси; правило Кнезера–Ней его не зовёт."""
    return max(kinds, alpha / 8)


def _second(item: Tuple[int, float]) -> float:
    """Второй элемент пары (ключ сортировки кандидатов и частот)."""
    return item[1]
