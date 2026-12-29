# -*- coding: utf-8 -*-
"""Кора: арифметика нейронного взгляда (вложения, скрытый слой, головка).

Вход — контекст (номера последних токенов, последний в конце) и номера
слов; выход — скрытое состояние, логиты, потеря и шаг весов. Функция —
обобщение по СМЫСЛУ: слово, похожее на другое по употреблению, получает
похожий вектор, и то, что выучено об одном, переносится на другое.

Устройство: вход x — векторы (вложения) последних span токенов подряд;
скрытое состояние h = tanh(W·x + b); логит слова c = вектор(c)·h +
априорная частота c. Входные и выходные векторы — одна таблица (привязка):
она обновляется точечно, только для слов окна (несколько десятков строк
на токен), поэтому большая таблица стоит дёшево. Потеря — сэмплированный
softmax (Bengio, Senécal, 2008): цель и k соперников из распределения
априорных частот; веса соперников 1/(k·q) дают несмещённую оценку
знаменателя настоящего softmax по всему словарю.

Кирпичики: dot (два вектора -> число), Neuro.row (номер -> вектор),
Neuro.hidden (контекст -> слова окна, вход x, скрытое состояние h),
Neuro.scores (слова, h, словарь -> логиты), Neuro.view (контекст, слова,
словарь -> вероятности слов и масса «остального»), Neuro.probs (контекст,
слова, словарь -> softmax по списку), Neuro.step (контекст, цель,
соперники -> потеря и, по флагу, шаг весов).
"""
from __future__ import annotations

import random
from math import exp, log, sqrt, tanh
from typing import Dict, List, Optional, Sequence

from ..weights import View

try:                       # Python 3.12+: произведение суммирует C
    from math import sumprod as dot
except ImportError:        # младшие версии: та же сумма через map (тоже C)
    from operator import mul

    def dot(a, b) -> float:
        """Скалярное произведение двух векторов."""
        return sum(map(mul, a, b))


class Neuro:
    """Вложения слов + один скрытый слой; шаг — простой градиентный спуск."""

    def __init__(self, d: int = 32, h: int = 32, span: int = 3, lr: float = 0.1,
                 seed: int = 7, adagrad: bool = False, dev_max: float = 0.0,
                 decay: float = 0.0, unit: float = 0.0) -> None:
        self.d, self.h, self.span, self.lr = d, h, span, lr
        self.adagrad = adagrad                   # AdaGrad на элемент (суммы квадратов градиента)
        self.dev_max = dev_max                   # потолок отклонения логита от частоты (0 — нет): соперников мало, и слово вне выборки иначе набирает логит безнаказанно
        self.decay = decay                       # затухание вектора при каждом обновлении (0 — нет)
        self.unit = unit                         # длина вектора слова после обновления (0 — не ограничивать): иначе длина растёт с числом встреч без предела
        self.rng = random.Random(seed)
        self.emb: Dict[int, List[float]] = {}     # номер слова -> вектор (лениво)
        self.gemb: Dict[int, List[float]] = {}    # номер слова -> сумма квадратов градиентов
        self.gmix = [[0.0] * (span * d) for _ in range(h)]
        self.gbias = [0.0] * h
        limit = 1.0 / (span * d) ** 0.5
        self.mix = [[self.rng.uniform(-limit, limit) for _ in range(span * d)]
                    for _ in range(h)]             # W: h строк по span·d
        self.bias = [0.0] * h
        self.steps = 0

    def row(self, word: int) -> List[float]:
        """Вектор слова (первая встреча — случайный малый)."""
        found = self.emb.get(word)
        if found is None:
            scale = 0.5 / self.d ** 0.5
            found = self.emb[word] = [self.rng.uniform(-scale, scale) for _ in range(self.d)]
            self.gemb[word] = [0.0] * self.d
        return found

    def _descend(self, row: List[float], grow: List[float], scale: float, vec) -> None:
        """Шаг спуска по строке: градиент = scale·vec.

        Без AdaGrad — row -= lr·градиент; с AdaGrad — каждый элемент делится
        на корень из своей суммы квадратов (редкое слово учится так же
        быстро, как частое — как клетки весов Потока).
        """
        lr, keep = self.lr, 1.0 - self.decay
        if not self.adagrad:
            row[:] = [a * keep - lr * scale * b for a, b in zip(row, vec)]
            if self.unit:
                norm = sqrt(sum(a * a for a in row))
                if norm > 1e-12:
                    row[:] = [a * self.unit / norm for a in row]
            return
        parts = [scale * b for b in vec]
        grow[:] = [g + p * p for g, p in zip(grow, parts)]
        row[:] = [a * keep - lr * p / sqrt(g + 1e-6) for a, p, g in zip(row, parts, grow)]

    def hidden(self, ctx: Sequence[int]):
        """Контекст -> (слова окна, вход x, скрытое состояние h)."""
        span = self.span
        words = ([0] * span + list(ctx))[-span:]   # младшие места — «пусто» (номер 0)
        x: List[float] = []
        for word in words:
            x += self.row(word)
        pre = [dot(row, x) + b for row, b in zip(self.mix, self.bias)]
        return words, x, [tanh(p) for p in pre]

    def _dev(self, row, hv) -> float:
        """Отклонение логита слова от частоты: вектор·h, ограниченное потолком dev_max."""
        value = dot(row, hv)
        limit = self.dev_max
        if limit and value > limit:
            return limit
        if limit and value < -limit:
            return -limit
        return value

    def scores(self, words, hv, vocab) -> List[float]:
        """Логиты слов: вектор·h + априорная частота; слово без вектора — одна частота."""
        emb, prior = self.emb, vocab.log_prior
        out = []
        for word in words:
            found = emb.get(word)
            out.append(prior(word) + (self._dev(found, hv) if found is not None else 0.0))
        return out

    def view(self, ctx: Sequence[int], words, vocab) -> View:
        """Вероятности слов после контекста: softmax по словам ∪ «остальное» (масса по частоте)."""
        _, _, hv = self.hidden(ctx)
        raw = self.scores(words, hv, vocab)
        rest = max(1e-9, 1.0 - sum(map(vocab.freq, words)))
        z_other = log(rest)          # слова вне списка — со своей частотой (отклонение 0)
        top = max(raw + [z_other])
        exps = [exp(s - top) for s in raw]
        other = exp(z_other - top)
        total = sum(exps) + other
        return View(dict(zip(words, [e / total for e in exps])), other / total, rest, vocab)

    def probs(self, ctx: Sequence[int], words, vocab) -> List[float]:
        """Мягкий максимум логитов по списку words (нормировка только по списку)."""
        _, _, hv = self.hidden(ctx)
        raw = self.scores(words, hv, vocab)
        top = max(raw)
        exps = [exp(s - top) for s in raw]
        total = sum(exps)
        return [e / total for e in exps]

    def step(self, ctx, target: int, negs, qs, vocab, learn: bool = True) -> float:
        """Один токен: потеря цели ДО обновления (сэмплированная), затем — по флагу — шаг весов."""
        words, x, hv = self.hidden(ctx)
        cands = [target] + negs
        rows = [self.row(c) for c in cands]
        raw = [self._dev(r, hv) + vocab.log_prior(c) for r, c in zip(rows, cands)]
        top = max(raw)
        count = len(negs)
        exps = [exp(s - top) for s in raw]
        total = exps[0]
        for e, q in zip(exps[1:], qs):
            total += e / (count * q) if q > 0.0 else 0.0
        if not learn:
            return log(total) - (raw[0] - top)
        grads = [exps[0] / total - 1.0]
        grads += [e / (count * q * total) if q > 0.0 else 0.0 for e, q in zip(exps[1:], qs)]
        hidden = [0.0] * self.h                   # dL/dh = Σ g_c · вектор(c)
        for g, r in zip(grads, rows):
            if g:
                hidden = [a + g * b for a, b in zip(hidden, r)]
        lr = self.lr
        for g, c in zip(grads, cands):            # векторы слов: только строки окна
            if g:
                self._descend(self.emb[c], self.gemb[c], g, hv)
        down = [a * (1.0 - b * b) for a, b in zip(hidden, hv)]   # сквозь tanh
        dx = [0.0] * len(x)                       # dL/dx = Wᵀ·dL/dpre (по старой W)
        for g, row in zip(down, self.mix):
            if g:
                dx = [a + g * b for a, b in zip(dx, row)]
        for g, row, grow in zip(down, self.mix, self.gmix):   # W: внешнее произведение dL/dpre × x
            if g:
                self._descend(row, grow, g, x)
        self._descend(self.bias, self.gbias, 1.0, down)
        d = self.d
        for at, word in enumerate(words):         # векторы слов контекста
            piece = dx[at * d:(at + 1) * d]
            self._descend(self.row(word), self.gemb[word], 1.0, piece)
        self.steps += 1
        return log(total) - (raw[0] - top)

    def step_cands(self, ctx, target: int, cands, rest: float, vocab, learn: bool = True) -> float:
        """Токен по НАСТОЯЩИМ кандидатам: softmax по cands ∪ «остальное» (масса rest по частоте).

        Сэмплированный softmax (step) видит 32 случайных соперника и награждает
        уверенность, которую полный словарь не поддерживает; здесь соперники —
        правдоподобные продолжения (их предлагают счёт и веса), а вся остальная
        масса — одно «остальное» с логитом ln(rest). Масса не может утечь к
        неоценённым словам. Цель вне кандидатов получает долю «остального».
        -> потеря цели ДО обновления; при learn — шаг весов.
        """
        words, x, hv = self.hidden(ctx)
        rows = [self.row(c) for c in cands]
        raw = [self._dev(r, hv) + vocab.log_prior(c) for r, c in zip(rows, cands)] + [log(rest)]
        top = max(raw)
        exps = [exp(s - top) for s in raw]
        total = sum(exps)
        at = cands.index(target) if target in cands else -1
        loss = log(total) - (raw[at] - top) if at >= 0 else (
            log(total) - (raw[-1] - top) - log(vocab.smooth(target) / rest))
        if not learn:
            return loss
        grads = [e / total for e in exps[:-1]]
        if at >= 0:
            grads[at] -= 1.0
        hidden = [0.0] * self.h
        for g, r in zip(grads, rows):
            if g:
                hidden = [a + g * b for a, b in zip(hidden, r)]
        for g, c in zip(grads, cands):
            if g:
                self._descend(self.emb[c], self.gemb[c], g, hv)
        down = [a * (1.0 - b * b) for a, b in zip(hidden, hv)]
        dx = [0.0] * len(x)
        for g, row in zip(down, self.mix):
            if g:
                dx = [a + g * b for a, b in zip(dx, row)]
        for g, row, grow in zip(down, self.mix, self.gmix):
            if g:
                self._descend(row, grow, g, x)
        self._descend(self.bias, self.gbias, 1.0, down)
        d = self.d
        for at_w, word in enumerate(words):
            self._descend(self.row(word), self.gemb[word], 1.0, dx[at_w * d:(at_w + 1) * d])
        self.steps += 1
        return loss
