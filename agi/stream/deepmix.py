# -*- coding: utf-8 -*-
"""Шов Глубины в Потоке: живой замер, учёба во сне, доля в смеси, запись на диск.

Фасад Stream наследует эти методы. Состояние: deep (сеть), dloss (потеря
на живой речи), dretention (потеря сна), dshare (доля в смеси — учится по
потерям, как у весов: хуже счёта и весов — доля честно к нулю), dcursor и
depochs (свой курсор по истории: окно batch токенов за шаг сна).

Кирпичики: _deep_init, _deep_measure (оборот -> средняя потеря без учёбы),
_deep_sleep (окно истории -> шаг обучения), _learn_dshare, _deep_line
(строка «статуса»), _deep_save/_deep_load (файл stream.deep).
"""
from __future__ import annotations

from typing import List, Optional

from .deep import DeepNet, dstorage

NUMERIC = (FloatingPointError, OverflowError, ZeroDivisionError, ValueError)


class DeepMix:
    """Примесь фасада: всё, что соединяет Глубину с потоком опыта."""

    def _deep_init(self) -> None:
        """Создать сеть заданного размера и её счётчики."""
        self.deep = DeepNet(self.config.deep)
        self.dshare = 0.0
        self.dloss: Optional[float] = None
        self.dretention: Optional[float] = None
        self.dcursor = 0
        self.depochs = 0

    def _deep_measure(self, lead: List[int], ids: List[int]) -> Optional[float]:
        """Живой оборот: средняя потеря Глубины без учёбы (контекст — конец истории)."""
        if len(ids) < 3:
            return None
        try:
            mean = sum(self.deep.losses(lead, ids, self.vocab)) / len(ids)
        except NUMERIC:
            return None
        self.dloss = mean if self.dloss is None else 0.9 * self.dloss + 0.1 * mean
        return mean

    def _deep_sleep(self, loss_count: float, loss_weights: Optional[float]) -> None:
        """Шаг сна: окно истории от своего курсора -> обучение; доля в смеси по потерям."""
        need = self.deep.config.batch
        if len(self.history) < need:
            return
        start = self.dcursor
        if start + need > len(self.history):
            start = 0
            self.depochs += 1
        lead = self.history[max(0, start - self.deep.span + 1):start]
        try:
            loss = self.deep.learn(lead, self.history[start:start + need], self.vocab)
        except NUMERIC:
            return
        self.dcursor = start + need
        self.dretention = loss if self.dretention is None else 0.9 * self.dretention + 0.1 * loss
        other = loss_count if loss_weights is None else min(loss_count, loss_weights)
        self._learn_dshare(loss, other)
        self.dirty = True

    def _learn_dshare(self, dloss: float, other: float) -> None:
        """Доля Глубины в смеси: чья потеря меньше на одном материале."""
        weight = 1.0 / (1.0 + pow(2.718281828, min(50.0, dloss - other)))
        self.dshare = weight if self.dshare == 0.0 else 0.9 * self.dshare + 0.1 * weight

    def _deep_line(self) -> str:
        """Часть строки состояния о Глубине: шаги, потеря, доля, эпохи сна, перевороты."""
        deep = self.deep
        if deep.steps == 0 and self.dloss is None:
            return ", глубина: сеть ещё не училась"
        loss = self.dretention if self.dretention is not None else self.dloss
        return ", глубина: шагов {}, потеря {} (перплексия {:.0f}), доля в смеси {:.0%}, эпох сна {}, переворотов {}".format(
            deep.steps, "{:.2f}".format(loss), pow(2.718281828, loss),
            self.dshare, self.depochs, deep.flips)

    def _deep_save(self) -> None:
        """Записать сеть (авария диска не рвёт запись остального)."""
        try:
            dstorage.save(self.folder, self.deep)
        except OSError:
            pass

    def _deep_load(self) -> None:
        """Прочитать сеть; нет файла или другой размер — сеть остаётся новой."""
        dstorage.load(self.folder, self.deep)
