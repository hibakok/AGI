# -*- coding: utf-8 -*-
"""Веса: обучаемый взгляд Потока — лог-линейная модель над признаками контекста.

Счёт (counter.py) помнит точно, но не обобщает. Веса УЧАТСЯ ОШИБКОЙ
предсказания: вероятность токена — softmax по кандидатам и «остальному»;
логит кандидата — его априорная частота плюс сумма весов активных признаков
(features.py). На каждом токене модель сначала предсказывает, потом получает
правду и двигает веса тех клеток, что ошиблись (AdaGrad на клетку — редкие
признаки учатся так же быстро, как частые). Внутренний цикл — операции
словаря и множеств (скорость C), поэтому учится в сотни раз быстрее
нейронной лаборатории.

Кандидаты — сильные клетки (вес ≥ 0.1) каждого признака, не больше cands
по весу, плюс частые номера; вес клетки ограничен потолком (уверенность
конечна, как доверие n/(n+альфа) у счёта). «Остальное» — вся масса некандидатов по априорной частоте, с
обучаемым сдвигом: вероятность честно нормирована и для того, кого не было
среди кандидатов.

Кирпичики: Weights.learn (номера -> сумма -ln P, учение), Weights.loss
(номера -> сумма -ln P без учёта), Weights.losses (номера -> -ln P по-токенно), Weights.view (контекст -> вероятности
кандидатов и масса остального), Weights.p_of (номер -> вероятность из вида),
Weights.nodes, Weights.prune (бюджет -> число срезанных клеток).
"""
from __future__ import annotations

import heapq
from math import exp, log, sqrt
from typing import Dict, List, Optional, Sequence, Tuple

from .features import HEAD_SCAN, featurize

G_MIN = 0.05      # градиент меньше — клетку не трогаем
CREATE = 0.3      # только сильная неожиданность заводит новую клетку
UNIGRAMS = 8       # частые номера всегда среди кандидатов
STRONG = 0.1      # клетка с таким весом — кандидат (обобщение признака)
SURE_LOG = 0.598    # -ln 0.55: предсказанное до обновления вероятнее этого — «уверенно»
W_MAX = 3.0        # потолок веса клетки (этап 484: подобран честным замером продолжения,
NEG_MAX = 1.0      # scripts/bench_stream.py: 0,6 давало 300/315, 3,0 — 259/294); отсутствие
                  # примера — слабая улика, поэтому отрицательный потолок меньше
WEAK = (0.15, 0.3, 0.45, 0.6, 0.75, 1.0, 1.5, 2.0)   # лестница обрезки: слабые клетки, затем сильнее (до потолка 3,0)


class View:
    """Вероятности продолжений после контекста: кандидаты и масса «остального»."""

    def __init__(self, probs: Dict[int, float], rest: float, rest_q: float, vocab) -> None:
        self.probs = probs
        self.rest = rest          # масса некандидатов
        self.rest_q = rest_q      # их априорная масса
        self._vocab = vocab

    def p_of(self, sym: int) -> float:
        """Вероятность номера sym (некандидат получает долю массы остального)."""
        found = self.probs.get(sym)
        if found is not None:
            return found
        return self.rest * self._vocab.smooth(sym) / self.rest_q if self.rest_q > 0 else 0.0


def _second(item):
    """Второй элемент пары (ключ выбора лучших клеток)."""
    return item[1]


def _proposer(classes):
    """Кандидаты из классов смысла (Meaning.propose), если поставщик классов их умеет;
    иначе — ничего (прежние LSH-подписи, пустые классы)."""
    propose = getattr(classes, "propose", None)
    return propose if propose is not None else (lambda ctx: ())


class Weights:
    """Лог-линейная модель: признак -> {кандидат: вес}, AdaGrad на клетку."""

    def __init__(self, lr: float = 0.3, cands: int = 4) -> None:
        self.lr = lr
        self.cands = cands
        self.w: Dict[int, Dict[int, float]] = {}   # признак -> {номер: вес}
        self.g: Dict[int, Dict[int, float]] = {}   # признак -> {номер: сумма квадратов}
        self.hits: Dict[int, int] = {}              # признак -> обновлений с выбором лучших
        self._top: Dict[int, List[int]] = {}        # признак -> номера с наибольшим весом
        self.other = 0.0        # обучаемый сдвиг массы «остального»
        self.other_g = 0.0
        self.cells = 0
        self.steps = 0
        self.pruned = 0
        self.sure = 0.0        # доля токенов последней учёбы, предсказанных уверенно ДО обновления
        self._uni: List[int] = []
        self._uni_at = 0

    def nodes(self) -> int:
        """Число клеток (пара признак-номер с весом)."""
        return self.cells

    def stale(self) -> None:
        """Забыть клетки классов: классы пересчитаны, прежние номера — чужие."""
        for feat in [f for f in self.w if f < 0]:
            self.cells -= len(self.w.pop(feat))
            self.g.pop(feat, None)
        self._top, self.hits = {}, {}

    # --- кандидаты ---------------------------------------------------------
    def _refresh(self, feat: int, row: Dict[int, float]) -> None:
        """Лучшие кандидаты признака: все сильные клетки (не больше cands), по весу."""
        strong = [(c, v) for c, v in row.items() if v >= STRONG]
        self._top[feat] = [c for c, _ in heapq.nlargest(self.cands, strong, key=_second)]
        self.hits[feat] = 0

    def _unigrams(self, vocab) -> List[int]:
        if len(self._uni) < UNIGRAMS or vocab.total > self._uni_at * 1.3:
            self._uni = vocab.top(UNIGRAMS)
            self._uni_at = vocab.total
        return self._uni

    def candidates(self, feats: List[int], vocab, extra: Sequence[int] = ()) -> Tuple[List[int], set]:
        """Кандидаты продолжения по признакам (без цели); extra — кандидаты извне
        (классы смысла: слова классов, которые бывают после таких контекстов)."""
        out = set(self._unigrams(vocab))
        out.update(extra)
        top, hits, w = self._top, self.hits, self.w
        for feat in feats:
            row = w.get(feat)
            if row is None:
                continue
            if top.get(feat) is None or hits[feat] >= max(8, len(row) // 4):
                self._refresh(feat, row)
            out.update(top[feat])
        return list(out), out

    # --- вероятность -------------------------------------------------------
    def _probs(self, feats: List[int], clist: List[int], vocab) -> Tuple[List[float], float]:
        """softmax по кандидатам ∪ «остальное» -> (вероятности, масса остального)."""
        rows = [self.w[f] for f in feats if f in self.w]
        cset = set(clist)
        acc: Dict[int, float] = {}
        for row in rows:
            for c in cset.intersection(row):
                acc[c] = acc.get(c, 0.0) + row[c]
        prior = vocab.log_prior
        scores = [prior(c) + acc.get(c, 0.0) for c in clist]
        rest = 1.0 - sum(map(vocab.freq, clist))
        if rest < 1e-9:
            rest = 1e-9
        z_other = log(rest) + self.other
        top = max(scores + [z_other])
        exps = [exp(s - top) for s in scores]
        eo = exp(z_other - top)
        total = sum(exps) + eo
        return [e / total for e in exps], eo / total

    def _token(self, feats: List[int], target: int, vocab, learn: bool,
               extra: Sequence[int] = ()) -> float:
        """Один токен: вероятность ДО обновления (-ln P), затем шаг весов."""
        clist, cset = self.candidates(feats, vocab, extra)
        forced = target not in cset
        if forced:
            clist.append(target)
            rest_n = 1.0 - sum(map(vocab.freq, clist[:-1]))
        else:
            rest_n = 0.0
        probs, p_other = self._probs(feats, clist, vocab)
        if forced:
            loss = -log(p_other * vocab.smooth(target) / (rest_n if rest_n > 1e-9 else 1e-9) + 1e-12)
        else:
            loss = -log(probs[clist.index(target)] + 1e-12)
        if learn:
            self._update(feats, clist, probs, p_other, forced, target)
        return loss

    def _update(self, feats: List[int], clist: List[int], probs: List[float],
                p_other: float, forced: bool, target: int) -> None:
        """Шаг AdaGrad: клетки ошибившихся кандидатов; «остальное» — тоже кандидат."""
        lr = self.lr
        g_other = p_other - (1.0 if forced else 0.0)
        if abs(g_other) >= G_MIN:
            self.other_g += g_other * g_other
            self.other -= lr * g_other / sqrt(self.other_g + 1e-6)
        w, g = self.w, self.g
        for at, c in enumerate(clist):
            grad = probs[at] - (1.0 if c == target else 0.0)
            if -G_MIN < grad < G_MIN:
                continue
            strong = abs(grad) >= CREATE
            for feat in feats:
                row = w.get(feat)
                if row is None:
                    if not strong:
                        continue
                    row = w[feat] = {}
                    g[feat] = {}
                    self.cells += 1
                elif c not in row:
                    if not strong:
                        continue
                    self.cells += 1
                grow = g[feat]
                square = grow.get(c, 0.0) + grad * grad
                grow[c] = square
                value = row.get(c, 0.0) - lr * grad / sqrt(square + 1e-6)
                row[c] = W_MAX if value > W_MAX else -NEG_MAX if value < -NEG_MAX else value
                self.hits[feat] = self.hits.get(feat, 0) + 1

    # --- учёба и замер -----------------------------------------------------
    def learn(self, ids: Sequence[int], vocab, classes, lead: Sequence[int] = ()) -> float:
        """Учесть номера (каждый предсказан ДО обновления). -> сумма -ln P."""
        recent = list(lead)[-HEAD_SCAN:]
        propose = _proposer(classes)
        loss = 0.0
        sure = 0
        for s in ids:
            one = self._token(featurize(recent, vocab, classes), s, vocab, True, propose(recent))
            loss += one
            sure += one <= SURE_LOG          # p >= 0.55 ДО обновления — «уверенно»
            recent.append(s)
            if len(recent) > HEAD_SCAN:
                del recent[0]
        self.steps += 1
        self.sure = sure / len(ids)
        return loss

    def losses(self, ids: Sequence[int], vocab, classes, lead: Sequence[int] = ()) -> List[float]:
        """-ln P каждого номера после lead (без учёта) — по одному на токен."""
        recent = list(lead)[-HEAD_SCAN:]
        propose = _proposer(classes)
        out = []
        for s in ids:
            out.append(self._token(featurize(recent, vocab, classes), s, vocab, False, propose(recent)))
            recent.append(s)
            if len(recent) > HEAD_SCAN:
                del recent[0]
        return out

    def loss(self, ids: Sequence[int], vocab, classes, lead: Sequence[int] = ()) -> float:
        """Сумма -ln P номеров после lead (без учёта)."""
        return sum(self.losses(ids, vocab, classes, lead))

    def view(self, ctx: Sequence[int], vocab, classes, limit: int = 16) -> View:
        """Вероятности продолжений после контекста ctx (последний токен — в конце)."""
        feats = featurize(ctx[-HEAD_SCAN:], vocab, classes)
        clist, _ = self.candidates(feats, vocab, _proposer(classes)(ctx[-HEAD_SCAN:]))
        probs, p_other = self._probs(feats, clist, vocab)
        rest_q = max(1e-9, 1.0 - sum(map(vocab.freq, clist)))
        best = dict(zip(clist, probs))
        keep = set(sorted(best, key=best.get, reverse=True)[:limit])
        return View({c: best[c] for c in keep}, p_other, rest_q, vocab)

    # --- память ------------------------------------------------------------
    def prune(self, budget: int) -> int:
        """Срезать слабые клетки, пока память не уложится в бюджет. -> число срезанных."""
        cut = 0
        for floor in WEAK:
            if self.cells <= budget:
                break
            for feat in list(self.w):
                row, grow = self.w[feat], self.g[feat]
                for c in [c for c, v in row.items() if abs(v) <= floor]:
                    del row[c]
                    grow.pop(c, None)
                    cut += 1
                if not row:
                    del self.w[feat]
                    del self.g[feat]
            self._top, self.hits = {}, {}
        self.cells -= cut
        self.pruned += cut
        return cut
