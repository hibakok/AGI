# -*- coding: utf-8 -*-
"""Шов Мотора в Поток: живой замер, учёба во сне, доля в смеси, запись на диск (этап 494).

Фасад Stream наследует эти методы. Состояние: motor (Мотор-сеть — вложения
последних токенов, слой смешивания, выход на весь словарь; agi/stream/motor/),
mloss (потеря на живой речи по ПОЛНОМУ словарю), mretention (потеря сна до
учёбы), mshare (доля в смеси — учится по потерям: хуже счёта и весов — доля
честно к нулю), absorb_m (доля живой речи, предсказанной мотором уверенно),
mcursor и mepochs (свой курсор по истории: окно batch токенов за шаг сна;
первый круг — токены ещё не слышаны, замер до учёбы честный).

Кирпичики: _motor_init (сеть, частоты, стартовые смещения), _motor_counts /
_motor_priors (словарь -> частоты строк), _motor_rows (номера -> строки),
_motor_measure (оборот -> средняя потеря без учёбы), _motor_sleep (окно
истории -> замер до учёбы, шаг обучения), _learn_mshare, _motor_view
(контекст, кандидаты -> вероятности своих слов), _motor_line (строка
«статуса»), _motor_save/_motor_load (файл stream.motor), _motor_feed
(обновить таблицу соперников по выросшему словарю).
"""
from __future__ import annotations

import math
from array import array
from typing import Dict, List, Optional

from .motor.net import Motor
from .motor import store as mstorage
from .weights import SURE_LOG

NUMERIC = (FloatingPointError, OverflowError, ZeroDivisionError, ValueError)
MOTOR_MEASURE = 16    # токенов живого оборота для замера (полный словарь на токен — доли миллисекунды)


class MotorMix:
    """Примесь фасада: всё, что соединяет Мотор с потоком опыта."""

    def _motor_init(self) -> None:
        """Создать Мотор заданного размера; частоты — в таблицу соперников и стартовые смещения."""
        self.motor = Motor(self.config.vocab_max + 1, self.config.motor)
        self.mshare = 0.0
        self.mloss: Optional[float] = None
        self.mretention: Optional[float] = None
        self.absorb_m: Optional[float] = None
        self.mcursor = self.config.motor.ctx
        self.mepochs = 0
        self._motor_feed()
        self.motor.set_priors(self._motor_priors())

    def _motor_counts(self) -> List[int]:
        """Частоты строк: своё слово — своя строка, корзины — класс «редкое»."""
        rare = self.config.vocab_max
        counts = [0] * (rare + 1)
        for index, count in self.vocab.counts().items():
            counts[index if index < rare else rare] += count
        return counts

    def _motor_priors(self) -> List[float]:
        """Логарифмы частот — старт «угадыванием по частоте»."""
        counts = self._motor_counts()
        total = sum(counts) + 0.1 * len(counts)
        return [math.log((c + 0.1) / total) for c in counts]

    def _motor_feed(self) -> None:
        """Обновить таблицу соперников (словарь растёт — частоты меняются)."""
        try:
            self.motor.set_counts(self._motor_counts())
        except NUMERIC:
            pass

    def _motor_rows(self, ids: List[int]) -> array:
        """Номера токенов -> строки Мотора (корзина редких — одна строка)."""
        rare = self.config.vocab_max
        return array("q", [i if i < rare else rare for i in ids])

    def _motor_measure(self, lead: List[int], ids: List[int]) -> Optional[float]:
        """Живой оборот: средняя потеря Мотора по полному словарю ДО учёбы (первые токены оборота)."""
        ctx = self.config.motor.ctx
        seq = self._motor_rows((lead + ids[:MOTOR_MEASURE])[-(ctx + MOTOR_MEASURE):])
        if len(seq) <= ctx:
            return None
        each: List[float] = []
        try:
            for pos in range(ctx, len(seq)):
                each.append(self.motor.loss_full(seq[pos - ctx:pos], seq[pos]))
        except NUMERIC:
            return None
        mean = sum(each) / len(each)
        sure = sum(one <= SURE_LOG for one in each) / len(each)
        self.absorb_m = sure if self.absorb_m is None else 0.9 * self.absorb_m + 0.1 * sure
        self.mloss = mean if self.mloss is None else 0.9 * self.mloss + 0.1 * mean
        return mean

    def _motor_sleep(self, loss_count: float, loss_weights: Optional[float]) -> None:
        """Шаг сна: окно истории batch токенов от своего курсора; первый круг — замер до учёбы,
        затем учёба каждого токена; доля в смеси учится по замеру первого круга."""
        cfg = self.config.motor
        need, ctx = cfg.batch, cfg.ctx
        if len(self.history) < need + ctx:
            return
        start = self.mcursor
        if start + need > len(self.history):
            start, self.mepochs = ctx, self.mepochs + 1
        seq = self._motor_rows(self.history[start - ctx:start + need])
        try:
            if self.mepochs == 0:
                before = sum(self.motor.loss_full(seq[pos - ctx:pos], seq[pos]) for pos in range(ctx, len(seq))) / need
                self.mretention = self._ema(self.mretention, before)
            for pos in range(ctx, len(seq)):
                self.motor.step(seq[pos - ctx:pos], seq[pos])
        except NUMERIC:
            return
        self.mcursor = start + need
        if self.mepochs == 0 and self.mretention is not None:
            other = loss_count if loss_weights is None else min(loss_count, loss_weights)
            self._learn_mshare(self.mretention, other)
        self.dirty = True

    def _learn_mshare(self, mloss: float, other: float) -> None:
        """Доля Мотора в смеси: чья потеря меньше на одном материале."""
        weight = 1.0 / (1.0 + pow(2.718281828, min(50.0, mloss - other)))
        self.mshare = weight if self.mshare == 0.0 else 0.9 * self.mshare + 0.1 * weight

    def _motor_view(self, ctx: List[int], syms) -> Dict[int, float]:
        """Вероятности слов-кандидатов по полному словарю Мотора."""
        cfg = self.config.motor
        seq = self._motor_rows(ctx[-cfg.ctx:])
        if len(seq) < cfg.ctx:
            return {}
        try:
            each = self.motor.probs(seq, list(syms))
        except NUMERIC:
            return {}
        return dict(zip(syms, each))

    def _motor_line(self) -> str:
        """Часть строки состояния о Моторе: шаги, потеря, доля, речь предсказана заранее, круги сна."""
        motor = self.motor
        if motor.t == 0 and self.mloss is None:
            return ", мотор: ещё не учился ({})".format("эталон Python" if motor.errors else "машинный код")
        loss = self.mloss
        heard = "" if self.absorb_m is None else ", речь предсказана заранее {:.0%}".format(self.absorb_m)
        return ", мотор: шагов {}, потеря {} (перплексия {:.0f}), доля в смеси {:.0%}, кругов сна {}{}, {}".format(
            motor.t, "—" if loss is None else "{:.2f}".format(loss),
            pow(2.718281828, loss) if loss is not None else 0.0,
            self.mshare, self.mepochs, heard, "эталон Python" if motor.errors else "машинный код")

    def _motor_save(self) -> None:
        """Записать Мотор (авария диска не рвёт запись остального)."""
        try:
            if self.folder is not None:
                mstorage.save(str(self.folder / "stream.motor"), self.motor)
        except OSError:
            pass

    def _motor_load(self) -> None:
        """Прочитать Мотор; нет файла или другой размер — Мотор остаётся новым."""
        try:
            if self.folder is not None:
                loaded = mstorage.load(str(self.folder / "stream.motor"))
                if loaded is not None and loaded.rows == self.motor.rows and loaded.cfg == self.motor.cfg:
                    self.motor = loaded
                    self._motor_feed()
        except OSError:
            pass
