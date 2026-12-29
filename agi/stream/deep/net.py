# -*- coding: utf-8 -*-
"""Глубина: обучаемая двоичная сеть над потоком токенов — взгляд Потока.

Вход — коды span последних токенов (обучаемые биты, rows.py), сшитые в
байты входа; слой(и) двоичной матрицы (layer.py) дают скрытые биты h;
головка — двоичные строки кандидатов e_c: логит = β·согласие(h, e_c) +
априорная частота. Всё обучается переворотами битов по голосам градиента
(train.py); вещественных матриц нет, поэтому сеть в сотни раз быстрее
нейронной лаборатории чистого Python при многократно большей ширине.

Кирпичики: DeepNet.input_bytes (контекст -> байты входа), DeepNet.forward
(байты входа -> широкие и упакованные скрытые биты), DeepNet.scores (биты,
кандидаты -> логиты), DeepNet.sample (словарь, цель -> соперники и частоты),
DeepNet.view (контекст -> вероятности кандидатов и «остального»),
DeepNet.losses (контекст, токены -> потеря каждого, без учёбы),
DeepNet.learn (контекст, окно -> шаг обучения), DeepNet.rebuild_all.
"""
from __future__ import annotations

import random
from math import exp, log
from typing import List, Tuple

from ..tokens import Vocab
from ..train import sample_negatives
from ..weights import View
from .bits import popcount
from .config import DeepConfig
from .layer import BitLayer
from .rows import BitRows

SEED = 20261229
BIAS = b"\xff"          # группа смещения: восемь входов всегда «+»
HELD_NEGATIVES = 64     # соперников при замере потери


class DeepNet:
    """Двоичная сеть: входные коды, слой(ы), головка; замер, вид, учёба."""

    def __init__(self, config: DeepConfig, seed: int = SEED) -> None:
        self.config = config
        self.span = config.span
        self.n_e = config.bits
        self.width = config.width
        self.negatives = config.negatives
        self.rng = random.Random(seed)
        self.layers: List[BitLayer] = []
        n_in = config.span * config.bits + 8
        for _ in range(config.layers):
            self.layers.append(BitLayer(n_in, config.width, self.rng,
                                        config.radix, config.flip, config.hysteresis))
            n_in = config.width + 8
        self.codes = BitRows(config.bits, self.rng, config.flip, absolute=True,
                             hysteresis=config.hysteresis)
        self.head = BitRows(config.width, self.rng, config.flip, hysteresis=config.hysteresis)
        self.beta = 0.02         # усиление согласия в логите головки (учится точно)
        self.steps = 0
        self.flips = 0           # перевороты шагов (слои + коды + головка)

    def rebuild_all(self) -> None:
        """Пересобрать таблицы всех слоёв (после чтения с диска)."""
        for layer in self.layers:
            layer.rebuild()

    def context_tokens(self, lead: List[int], ids: List[int], t: int) -> List[int]:
        """span токенов перед позицией t (ближайший — первый); без истории — номер 0."""
        out = []
        for p in range(self.span):
            at = t - 1 - p
            out.append(ids[at] if at >= 0 else (lead[at] if at >= -len(lead) else 0))
        return out

    def input_bytes(self, lead: List[int], ids: List[int], t: int) -> bytes:
        """Байты входа: коды контекста по порядку + группа смещения."""
        parts = [self.codes.row_bytes(tok) for tok in self.context_tokens(lead, ids, t)]
        parts.append(BIAS)
        return b"".join(parts)

    def forward(self, xb: bytes) -> Tuple[bytes, int]:
        """Прямой ход: -> (широкие биты последнего слоя, упакованные биты)."""
        hb, hp = b"", 0
        for layer in self.layers:
            hb, hp = layer.forward(xb)
            xb = hp.to_bytes(layer.n_out // 8, "little")
        return hb, hp

    def scores(self, h: int, cands: List[int], vocab: Vocab) -> List[float]:
        """Логиты кандидатов: β·согласие скрытых битов со строкой + априорная частота."""
        beta = self.beta
        d = self.width
        return [beta * (d - 2 * popcount(h ^ self.head.row(c))) + vocab.log_prior(c)
                for c in cands]

    def sample(self, vocab: Vocab, target: int, count: int) -> Tuple[List[int], List[float]]:
        """Случайные соперники цели из распределения частот и их веса q."""
        return sample_negatives(vocab, self.rng, target, count)

    def view(self, ctx: List[int], vocab: Vocab, extra: int = 16) -> View:
        """Вероятности продолжений после контекста ctx (последний токен — в конце)."""
        _, h = self.forward(self._ctx_bytes(ctx))
        table = vocab.table()
        cands = list(dict.fromkeys(vocab.top(extra) + [table[self.rng.randrange(len(table))] for _ in range(extra)]))
        scores = self.scores(h, cands, vocab)
        rest = max(1e-9, 1.0 - sum(map(vocab.freq, cands)))
        z_other = log(rest)
        top = max(scores + [z_other])
        exps = [exp(score - top) for score in scores]
        other = exp(z_other - top)
        total = sum(exps) + other
        probs = dict(zip(cands, [e / total for e in exps]))
        return View(probs, other / total, rest, vocab)

    def losses(self, lead: List[int], ids: List[int], vocab: Vocab) -> List[float]:
        """Потеря каждого токена после lead без учёбы (−ln P с оценкой знаменателя)."""
        out = []
        for t in range(len(ids)):
            _, h = self.forward(self.input_bytes(lead, ids, t))
            negs, qs = self.sample(vocab, ids[t], HELD_NEGATIVES)
            sc = self.scores(h, [ids[t]] + negs, vocab)
            rest = sum(exp(min(50.0, s - sc[0])) / q for s, q in zip(sc[1:], qs))
            out.append(log(1.0 + rest / HELD_NEGATIVES))
        return out

    def learn(self, lead: List[int], ids: List[int], vocab: Vocab) -> float:
        """Шаг обучения окном: -> средняя потеря окна (train.step)."""
        from .train import step   # локально: train импортирует этот модуль
        return step(self, lead, ids, vocab)

    def _ctx_bytes(self, ctx: List[int]) -> bytes:
        """Байты входа по последним span токенам контекста."""
        parts = [self.codes.row_bytes(tok) for tok in reversed(ctx[-self.span:])]
        parts.append(BIAS)
        return b"".join(parts)
