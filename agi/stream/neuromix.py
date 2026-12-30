# -*- coding: utf-8 -*-
"""Шов Коры в Поток: кандидаты, живой замер, учёба во сне, доля в смеси, запись на диск.

Фасад Stream наследует эти методы. Состояние: neuro (вложения признаков
и выходные векторы слов — Кора-2, этап 486), nloss (потеря на живой речи), nretention (потеря сна),
nshare (доля в смеси — учится по потерям: хуже счёта и весов — доля
честно к нулю), absorb_n (доля живой речи, предсказанной корой уверенно
ДО учёбы — мера поглощения ветвей), ncursor и nepochs (свой курсор по
истории: окно batch токенов за шаг сна; Коре, в отличие от весов,
повторение полезно, поэтому курсор ходит по истории кругами).

Соперники цели — НАСТОЯЩИЕ кандидаты продолжения (их предлагают счёт и
веса, плюс частые слова), а всё остальное — одно «остальное» с массой по
частоте (neuro/train.learn_cands): масса не может утечь к словам, которых
штраф не видел. Сэмплированная потеря (neuro/train.learn) расходится с
ростом опыта — она осталась лабораторией с честными числами.

Кирпичики: _neuro_init, _neuro_propose (контекст -> кандидаты),
_neuro_measure (оборот -> средняя потеря без учёбы по СВОИМ словам, доля целей в своём топе), _neuro_sleep (окно
истории -> замер до учёбы, шаг обучения), _neuro_note, _learn_nshare,
_neuro_line (строка «статуса»), _neuro_save/_neuro_load (файл stream.neuro).
"""
from __future__ import annotations

from typing import List, Optional

from .features import HEAD_SCAN, featurize
from .neuro import Neuro
from .neuro import store as nstorage
from .neuro.suggest import losses_own
from .neuro.train import learn_cands, losses_cands
from .weights import SURE_LOG

NUMERIC = (FloatingPointError, OverflowError, ZeroDivisionError, ValueError)
OWN_MEASURE = 16     # токенов живого оборота для замера своими словами (полный словарь на токен — миллисекунды)


class NeuroMix:
    """Примесь фасада: всё, что соединяет кору с потоком опыта."""

    def _neuro_init(self) -> None:
        """Создать кору заданного размера и её счётчики."""
        cfg = self.config.neuro
        self.neuro = Neuro(cfg.d, cfg.lr, cfg.dev_max, rows=cfg.rows, drop=cfg.drop, memory=cfg.memory, keep=cfg.keep)
        self.nstate = 0        # память состояния Коры на входе следующего окна истории (этап 493)
        self.nshare = 0.0
        self.nloss: Optional[float] = None
        self.nretention: Optional[float] = None
        self.absorb_n: Optional[float] = None   # доля живой речи, предсказанной корой уверенно ДО учёбы
        self.own_recall: Optional[float] = None  # доля целей живой речи в СВОЁМ топе Коры (этап 489)
        self.ncursor = 0
        self.nepochs = 0

    def _neuro_propose(self, ctx: List[int], target: int) -> List[int]:
        """Кандидаты продолжения: продолжения счёта, сильные клетки весов, частые слова."""
        ctx = ctx[-HEAD_SCAN:]
        heads = [sym for sym, _ in self.counter.heads(self.counter.hashes(ctx[-self.config.order:]), limit=16)]
        cands, _ = self.weights.candidates(featurize(ctx, self.vocab, self.classes), self.vocab)
        top = self.vocab.top(16)
        return _cap(heads + cands + top, self.config.neuro.cands, top[:8])


    def _neuro_measure(self, lead: List[int], ids: List[int]) -> Optional[float]:
        """Живой оборот: средняя потеря Коры без учёбы по СВОИМ кандидатам (этап 489: модель
        называет слова сама по всему словарю — мерка её собственного предложения, а не
        памяти счёта); заодно — доля целей, попавших в свой топ (own_recall)."""
        cfg = self.config.neuro
        ids = ids[:min(cfg.measure, OWN_MEASURE)]   # свой топ дороже чужого списка: оборот меряется по первым токенам
        if len(ids) < 3:
            return None
        hits: List[bool] = []
        try:
            each = losses_own(self.neuro, ids, self.vocab, lead, self.classes, cfg.cands, hits)
        except NUMERIC:
            return None
        mean = sum(each) / len(ids)
        sure = sum(one <= SURE_LOG for one in each) / len(each)   # p >= 0,55 ДО учёбы
        self.absorb_n = sure if self.absorb_n is None else 0.9 * self.absorb_n + 0.1 * sure
        recall = sum(hits) / len(hits)
        self.own_recall = recall if self.own_recall is None else 0.9 * self.own_recall + 0.1 * recall
        self.nloss = mean if self.nloss is None else 0.9 * self.nloss + 0.1 * mean
        return mean

    def _neuro_pass(self, run, window: List[int], lead: List[int], propose) -> list:
        """Прохождение окна ОТ ОДНОГО состояния памяти (nstate): замер ДО учёбы, сама учёба
        и замер ПОСЛЕ отправляются от одного состояния и потому сравнимы (этап 493)."""
        self.neuro.reset(self.nstate)
        return run(self.neuro, window, self.vocab, lead, propose, classes=self.classes, carry=True)

    def _neuro_sleep(self, loss_count: float, loss_weights: Optional[float]) -> None:
        """Шаг сна: с долей rehearse_share — РЕПЕТИЦИЯ (блок из резервуара: замер ДО учёбы,
        шаг обучения, приоритет блока — новая потеря); иначе окно истории от своего курсора
        (первый круг — замер ДО учёбы честный и запоминается блоку как входной приоритет).
        Память состояния (этап 493): соседние окна истории несут состояние через nstate;
        блок репетиции прогревает состояние на своей предыстории и возвращает состояние окна истории."""
        cfg = self.config.neuro
        need = cfg.batch
        carried = self.nstate
        block = self._rehearse_block()
        if block is not None:
            lead, window, slot = block
            propose = self._rehearse_propose
            try:
                self.neuro.warm(lead, self.vocab, self.classes)
                self.nstate = self.neuro.state
                probe = window[:cfg.measure]     # этап 502: замеры ДО и ПОСЛЕ — по measure токенам (проходы стоят 2/3 шага сна полной модели), учёба — по всему окну
                before = sum(self._neuro_pass(losses_cands, probe, lead, propose)) / len(probe)
                self._neuro_pass(learn_cands, window, lead, propose)
                after = sum(self._neuro_pass(losses_cands, probe, lead, propose)) / len(probe)
            except NUMERIC:
                self.nstate = carried
                return
            self.rehearse.note(slot, before, after, self.background_steps)
            self.nstate = carried
            self.dirty = True
            return
        if len(self.history) < need:
            return
        start = self.ncursor
        if start + need > len(self.history):
            start = 0
            self.nepochs += 1
            self.nstate = 0                 # новый круг по истории — память состояния начинается заново
        lead = self.history[max(0, start - self.neuro.span):start]
        window = self.history[start:start + need]
        try:
            if self.nepochs == 0:       # токены ещё не слышаны корой: потеря до учёбы — честная
                probe = window[:cfg.measure] # этап 502: замер удержания первого круга — по measure токенам
                self.nretention = self._neuro_note(self.nretention, sum(
                    self._neuro_pass(losses_cands, probe, lead, self._neuro_propose)) / len(probe))
            self._neuro_pass(learn_cands, window, lead, self._neuro_propose)
        except NUMERIC:
            self.nstate = carried
            return
        self.ncursor = start + need
        self.nstate = self.neuro.state    # следующее соседнее окно начнётся с этого состояния
        if self.nepochs == 0 and self.nretention is not None:
            other = loss_count if loss_weights is None else min(loss_count, loss_weights)
            self._learn_nshare(self.nretention, other)
        self.dirty = True

    @staticmethod
    def _neuro_note(old: Optional[float], fresh: float) -> float:
        """Скользящее среднее (0,9/0,1)."""
        return fresh if old is None else 0.9 * old + 0.1 * fresh

    def _learn_nshare(self, nloss: float, other: float) -> None:
        """Доля Коры в смеси: чья потеря меньше на одном материале."""
        weight = 1.0 / (1.0 + pow(2.718281828, min(50.0, nloss - other)))
        self.nshare = weight if self.nshare == 0.0 else 0.9 * self.nshare + 0.1 * weight

    def _neuro_line(self) -> str:
        """Часть строки состояния о Коре: шаги, потеря, доля, речь предсказана заранее, круги сна."""
        neuro = self.neuro
        if neuro.steps == 0 and self.nloss is None:
            return ", кора: ещё не училась"
        loss = self.nloss
        heard = "" if self.absorb_n is None else ", речь предсказана заранее {:.0%}".format(self.absorb_n)
        if self.own_recall is not None:
            heard += ", свои слова покрывают {:.0%}".format(self.own_recall)
        return ", кора: шагов {}, потеря {} (перплексия {:.0f}), доля в смеси {:.0%}, слов с вектором {}{}, кругов сна {}{}".format(
            neuro.steps, "—" if loss is None else "{:.2f}".format(loss),
            pow(2.718281828, loss) if loss is not None else 0.0,
            self.nshare, len(neuro.emb), heard, self.nepochs, self._rehearse_line())

    def _neuro_save(self) -> None:
        """Записать кору (авария диска не рвёт запись остального)."""
        try:
            nstorage.save(self.folder, self.neuro)
        except OSError:
            pass

    def _neuro_load(self) -> None:
        """Прочитать кору; нет файла или другой размер — кора остаётся новой."""
        nstorage.load(self.folder, self.neuro)


def _cap(order: List[int], limit: int, keep: List[int]) -> List[int]:
    """Кандидаты без повторов не длиннее limit; частые слова (keep) входят всегда."""
    uniq = list(dict.fromkeys(order))
    if len(uniq) <= limit:
        return uniq
    room = max(0, limit - len(keep))
    return list(dict.fromkeys(uniq[:room] + keep))
