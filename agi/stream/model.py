# -*- coding: utf-8 -*-
"""Сеть Потока: вложение + позиция, слои, финальная норма, порождение.

Вход — номера токенов; выход — скрытые состояния (после финальной
нормы) и кэши слоёв, либо порождённые номера с их вероятностями.
Выходная головка привязана к вложению: логит слова — скалярное
произведение скрытого состояния со строкой вложения плюс смещение слова
(этап 477: без смещения частоты слов осваиваются медленно).

Кирпичики: Net.params (всё для оптимизатора), Net.run (номера ->
скрытые состояния, кэши, состояния слоёв), Net.logits (скрытое ->
оценки произносимых номеров), Net.generate (контекст -> номера,
вероятности).
"""
from __future__ import annotations

from math import sqrt
from operator import mul
from typing import List, Optional, Tuple

from .block import Block
from .config import Config
from .grads import Emb, Param
from .linalg import rmsnorm, softmax

Caches = list


class Net:
    """Сеть: сборка слоёв и три операции над ними."""

    def __init__(self, config: Config, vocab_size: int, rng) -> None:
        self.config = config
        self.d = config.d
        scale = 1.0 / sqrt(config.d)
        self.emb = Emb(vocab_size, config.d, scale, rng)
        self.bias = Emb(vocab_size, 1, 0.0, rng)     # смещение головки: нули
        self.pos = Param(config.window, config.d, scale, rng)
        self.blocks = [Block(config.d, config.dff, config.heads, rng)
                       for _ in range(config.layers)]
        self.gn = Param(1, config.d, 0.0, rng, fill=1.0)
        self.params: List[Param] = [self.pos, self.gn]
        for block in self.blocks:
            self.params.extend(block.params())

    def new_caches(self) -> List:
        """Пустые кэши K/V для каждого слоя."""
        return [([], []) for _ in self.blocks]

    def run(self, ids: List[int], caches: Optional[Caches] = None,
            pos0: int = 0, keep: bool = False):
        """Вперёд по номерам: (скрытые, кэши, сохранённые состояния слоёв).

        Позиции считаются от pos0 и обрезаются краем окна. keep=True
        сохраняет состояния слоёв для обратного прохода.
        """
        window = self.config.window
        caches = self.new_caches() if caches is None else caches
        saved = [[] for _ in self.blocks] if keep else None
        hidden = []
        pre = []
        emb_rows = self.emb.w
        pos_rows = self.pos.w
        pos = pos0
        for tok in ids:
            e = emb_rows[tok]
            p = pos_rows[pos if pos < window else window - 1]
            x = [a + b for a, b in zip(e, p)]
            for index, block in enumerate(self.blocks):
                x, state = block.forward(x, caches[index])
                if keep:
                    saved[index].append(state)
            pre.append(x)
            hidden.append(rmsnorm(x, self.gn.w[0]))
            pos += 1
        return hidden, caches, (saved, pre)

    def logits(self, h: List[float], limit: Optional[int] = None) -> List[float]:
        """Оценки слов: h·строка вложения + смещение, по всем номерам до limit."""
        rows = self.emb.w if limit is None else self.emb.w[:limit]
        bias = self.bias.w
        prior = getattr(self, "vocab_prior", None)   # Vocab: априорная частота
        return [sum(map(mul, row, h)) + bias[i][0]
                + (prior.log_prior(i) if prior is not None else 0.0)
                for i, row in enumerate(rows)]

    def generate(self, ctx: List[int], max_len: int, stop: int,
                 forbid, limit: int):
        """Жадное порождение: (номера, вероятности, был ли стоп-номер).

        ctx — контекст (обрезается до края окна так, чтобы хватило места
        порождению); forbid — номера, которые нельзя выбирать;
        limit — сколько первых номеров словаря вообще рассматривается.
        """
        room = max(1, self.config.window - max_len - 1)
        ctx = ctx[-room:] if len(ctx) > room else ctx
        hidden, caches, _ = self.run(ctx)
        h = hidden[-1]
        produced: List[int] = []
        probs: List[float] = []
        pos = len(ctx)
        for _ in range(max_len):
            scores = self.logits(h, limit)
            for index in forbid:
                if index < len(scores):
                    scores[index] = -1e30
            best = max(range(len(scores)), key=scores.__getitem__)
            probs.append(softmax(scores)[best])
            if best == stop:
                break
            produced.append(best)
            hidden, caches, _ = self.run([best], caches, pos0=pos)
            pos += 1
            h = hidden[-1]
        ended = bool(probs) and len(probs) <= max_len and (len(probs) < max_len or probs)
        return produced, probs, ended
