# -*- coding: utf-8 -*-
"""Доли взглядов в смеси Потока: кусочки и веса против счёта.

Смесь взглядов даёт одну вероятность; доля каждого взгляда учится во сне
по потерям на ОДНОМ и том же окне истории: чья потеря меньше — тот больше
в смеси (сигмоида разности потерь, среднее скользит). Так смесь не может
надолго стать хуже лучшего взгляда: худший честно отсыхает к нулю.

Кирпичики: ShareMix._learn_share (поток -> новая доля кусочков),
ShareMix._learn_wshare (поток, потеря весов, потеря счёта -> новая доля весов).
"""
from __future__ import annotations

from typing import List


class ShareMix:
    """Примесь к Stream: обучение долей смеси взглядов."""

    def _learn_share(self) -> None:
        """Выучить вес кусочного взгляда: чья потеря на последнем окне сна меньше."""
        if not self.chunks.size():
            self.share = 0.0
            return
        need = self.config.window
        if len(self.history) < need:
            return
        start = self.rng.randrange(len(self.history) - need)
        window = self.history[start:start + need]
        lead = self.history[max(0, start - self.config.order):start]
        token_loss = self.counter.loss(self.counter.hashes(lead), window) / need
        chunk_loss = self._chunk_loss(start, window) / need
        weight = 1.0 / (1.0 + pow(2.718281828, min(50.0, chunk_loss - token_loss)))
        self.share = weight if self.share == 0.0 else 0.9 * self.share + 0.1 * weight

    def _learn_wshare(self, wloss: float, loss: float) -> None:
        """Вес взгляда «веса» в смеси: чья потеря на окне сна меньше (среднее скользит)."""
        weight = 1.0 / (1.0 + pow(2.718281828, min(50.0, wloss - loss)))
        self.wshare = weight if self.wshare == 0.0 else 0.9 * self.wshare + 0.1 * weight
