# -*- coding: utf-8 -*-
"""Строки состояния Потока: одна строка «статус» и части о взглядах.

Фасад Stream наследует эти методы (гигиена потолка 500 строк stream.py,
этап 481: строка состояния вынесена вместе с швом Глубины).

Кирпичики: ViewLines.status_line (состояние -> строка; части — в примесях взглядов), _weights_line
(часть о весах), _absorb_line (часть о предсказуемости речи), _feed_line (часть о живой подаче:
темп добычи и доля услышанного, выученная весами — этап 504); часть о повторе — copymix._copy_line (этап 491).
"""
from __future__ import annotations

from .chunkmix import ChunkMix
from .assocmix import AssocMix
from .attnmix import AttnMix
from .copymix import CopyMix
from .deepmix import DeepMix
from .epismix import EpisMix
from .motormix import MotorMix
from .neuromix import NeuroMix
from .rehearsemix import RehearseMix
from .sharemix import ShareMix
from .towermix import TowerMix


class ViewLines(ShareMix, ChunkMix, EpisMix, DeepMix, NeuroMix, RehearseMix, CopyMix, AssocMix, MotorMix, AttnMix, TowerMix):
    """Примесь фасада: строки состояния."""

    def status_line(self) -> str:
        """Одна строка состояния для «статус»."""
        loss = "—" if self.loss is None else "{:.2f}".format(self.loss)
        back = " (в паузах между репликами {})".format(
            self.background_steps) if self.background_steps else ""
        chunks = ", кусочки {} (покрытие {:.0%})".format(
            self.chunks.size(), self.chunks.covered(self.items)) if self.chunks.size() else ""
        return ("токенов услышано {}, слов в словаре {}, шагов {}{}, "
                "потеря {} (перплексия {:.0f}), узлы памяти {}{}{}{}{}{}{}{}{}{}{}".format(
                    self.tokens, self.vocab.words(), self.steps, back, loss,
                    pow(2.718281828, self.loss) if self.loss is not None else 0.0,
                    self.counter.nodes() + self.chunk_counter.nodes(), chunks,
                    self._weights_line(), self._deep_line(), self._neuro_line(),
                    self._motor_line(), self._attn_line(), self._tower_line(), self._feed_line(),
                    self._copy_line(), self._assoc_line()))

    def _feed_line(self) -> str:
        """Часть строки состояния о живой подаче (этап 504): темп добычи и доля услышанного, выученная весами."""
        if self.tokens == 0:
            return ""
        rate = "—" if self.feed_rate is None else "{:.0f} т/с".format(self.feed_rate)
        return ", подача {}, веса выучили {:.0%} услышанного".format(rate, self.wlearned / max(1, self.tokens))

    def _weights_line(self) -> str:
        """Часть строки состояния об обучаемом взглядe: клетки, потеря, доля, классы."""
        if self.weights.nodes() == 0:
            return ""
        loss = "—" if self.wloss is None else "{:.2f} (перплексия {:.0f})".format(self.wloss, pow(2.718281828, self.wloss))
        return ", веса: клеток {}, потеря весов {}, доля в смеси {:.0%}, классов {}, эпох сна {}".format(
            self.weights.nodes(), loss, self.wshare, self.classes.size(), self.wepochs) + self._absorb_line()

    def _absorb_line(self) -> str:
        """Часть строки состояния о предсказуемости речи ДО учёбы (счёт и веса)."""
        if self.absorb_c is None:
            return ""
        return ", речь предсказана заранее (p ≥ 0,55): счёт {:.0%}, веса {:.0%}".format(
            self.absorb_c, self.absorb_w or 0.0)
