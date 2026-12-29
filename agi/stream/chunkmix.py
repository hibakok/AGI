# -*- coding: utf-8 -*-
"""Кусочный взгляд Потока: примесь фасада (гигиена потолка 500 строк, этап 485).

Второй взгляд — счёт по ЭЛЕМЕНТАМ потока (токены и кусочки-повторы,
chunks.py): новые токены входят в поток элементов, кусочный счётчик
считает их; порождение спрашивает кусочный взгляд о вероятности символа
через _chunk_peek и подтверждает выбор через _chunk_commit.

Кирпичики: ChunkMix._chunk (токены -> поток элементов и кусочный счёт),
ChunkMix._rebuild (история -> элементы заново), ChunkMix._chunk_start
(контекст -> кандидаты-элементы), ChunkMix._chunk_step (символ ->
вероятность и сдвиг состояния), ChunkMix._chunk_peek (символ ->
вероятность и масса без сдвига), ChunkMix._chunk_commit (выбор принят),
ChunkMix._chunk_loss (окно истории -> потеря взгляда).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from .counter import Counter
from math import log


def _log(prob: float) -> float:
    """Логарифм с полом: нулевая вероятность — не бесконечность, а честный штраф."""
    return log(max(prob, 1e-9))

HISTORY = 65536      # сколько последних токенов опыта помнит «сон»


class ChunkMix:
    """Примесь фасада: всё, что относится к кусочкам опыта."""

    def _chunk(self, ids: List[int]) -> None:
        """Второй взгляд: новые токены входят в поток элементов и кусочный счёт."""
        chunks = self.chunks
        tail = self.items[-2:]
        flat = [t for item in tail for t in chunks.expand(item)]
        fresh = chunks.encode(flat + ids)
        self.items = (self.items[:-len(tail)] + fresh)[-HISTORY:]
        chunks.learn_pairs(fresh)
        self.chunk_counter.learn(fresh)

    def _rebuild(self) -> None:
        """После рождения кусочков: история перекодируется, кусочный счёт — заново."""
        self.items = self.chunks.encode(self.history)[-HISTORY:]
        self.chunks.pairs = {}
        self.chunks.learn_pairs(self.items)      # пары нового потока — корм вложенных кусков
        self.chunk_counter = Counter(self.config.chunk_order, self.config.alpha)
        self.chunk_counter.learn(self.items)

    def _chunk_start(self, tokens: Optional[List[int]] = None) -> None:
        """Начать кусочный взгляд на границе элементов: контекст — последние элементы.

        tokens None — живой поток элементов (порождение после услышанного);
        иначе токены перекодируются (замер на окне истории).
        """
        items = (self.items if tokens is None else
                 self.chunks.encode(tokens[-256:]) if tokens else [])
        self._view_items = items[-self.config.chunk_order:]
        self._view_cands = self.chunk_counter.heads(
            self.chunk_counter.hashes(self._view_items), limit=64) if items else []
        self._view_prefix: Tuple[int, ...] = ()

    def _chunk_step(self, sym: int) -> float:
        """Вероятность токена sym по кусочному взгляду (0 — взгляд такого не предсказывал).

        На границе суммируются все элементы-кандидаты с таким первым токеном;
        внутри куска кандидаты фильтруются по уже сказанному префиксу.
        """
        prefix = self._view_prefix
        hits = [(item, prob) for item, prob in self._view_cands
                if self.chunks.expand(item)[len(prefix):len(prefix) + 1] == [sym]]
        total = sum(prob for _, prob in hits)
        if not hits:
            self._view_items = (self._view_items + [sym])[-self.config.chunk_order:]
            self._view_cands = self.chunk_counter.heads(
                self.chunk_counter.hashes(self._view_items), limit=64)
            self._view_prefix = ()
            return 0.0
        grown = prefix + (sym,)
        left = [(item, prob) for item, prob in hits if len(self.chunks.expand(item)) > len(grown)]
        if left:
            self._view_cands = left
            self._view_prefix = grown
        else:
            self._view_items = (self._view_items + [hits[0][0]])[-self.config.chunk_order:]
            self._view_cands = self.chunk_counter.heads(
                self.chunk_counter.hashes(self._view_items), limit=64)
            self._view_prefix = ()
        return total

    def _chunk_loss(self, start: int, window: List[int]) -> float:
        """Потеря кусочного взгляда на окне истории (контекст — токены перед окном)."""
        lead = self.history[max(0, start - 256):start]
        self._chunk_start(lead)
        out = 0.0
        for sym in window:
            out -= _log(self._chunk_step(sym))
            lead = (lead + [sym])[-256:]
        return out

