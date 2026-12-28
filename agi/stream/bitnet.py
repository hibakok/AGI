# -*- coding: utf-8 -*-
"""Сеть Потока-Б: вложение + позиция, двоичные слои, финальная норма, порождение.

Наследует вещественной сети (model.Net) прямой ход, оценки слов и
порождение — они работают с любыми блоками, у которых есть forward.
Разница — в строительном материале: слои BitBlock с двоичными матрицами
и счётчиками голосов вместо вещественных весов.

Кирпичики: BitNet (сборка), BitNet.mats (все двоичные матрицы сети),
BitNet.step (голоса -> шаг счётчиков всех матриц).
"""
from __future__ import annotations

from math import sqrt

from .bitblock import BitBlock
from .bitconfig import BitConfig
from .grads import Emb, Param
from .model import Net


class BitNet(Net):
    """Двоичная сеть: тот же ход, что у Net, но слои из знаков."""

    def __init__(self, config: BitConfig, vocab_size: int, rng) -> None:
        self.config = config
        self.d = config.d
        scale = 1.0 / sqrt(config.d)
        self.emb = Emb(vocab_size, config.d, scale, rng)
        self.bias = Emb(vocab_size, 1, 0.0, rng)
        self.pos = Param(config.window, config.d, scale, rng)
        self.blocks = [BitBlock(config.d, config.dff, config.heads, config.topk,
                                rng, config.lr_bit, config.wd)
                       for _ in range(config.layers)]
        self.gn = Param(1, config.d, 0.0, rng, fill=1.0)
        self.params = [self.pos, self.gn]
        for block in self.blocks:
            self.params.extend(block.params())

    def new_caches(self):
        """Пустой кэш K/V (три списка по головам) для каждого слоя."""
        return [block.new_cache() for block in self.blocks]

    def mats(self):
        """Все двоичные матрицы сети (по слоям)."""
        for block in self.blocks:
            for mat in block.mats:
                yield mat

    def vote(self) -> None:
        """Голоса градиента всех матриц по собранной партии."""
        for block in self.blocks:
            block.vote()

    def step(self) -> None:
        """Шаг счётчиков голосов всех матриц."""
        for mat in self.mats():
            mat.step()

    def bit_size(self) -> int:
        """Число двоичных весов сети."""
        return sum(m.n_in * m.n_out for m in self.mats())
