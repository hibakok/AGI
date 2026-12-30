# -*- coding: utf-8 -*-
"""Кора — нейронный взгляд Потока: вложения признаков, тангенс, векторы слов (Кора-2, этап 486).

Единственный живой взгляд с РАСПРЕДЕЛЁННЫМИ представлениями: каждый признак
контекста (слово, пара, суффикс, класс…) получает обучаемый вектор, скрытое
состояние — тангенс их суммы, логит слова — произведение его вектора со
скрытым состоянием. Обучение — настоящими градиентами; арифметика —
упакованными большими целыми (pack.py), поэтому тысячи токенов в секунду.
Слои вниз: pack (упакованные векторы) -> net (арифметика модели) -> train
(проход по токенам). Архитектура и замеры — docs/части/Поток_2.md, раздел 6ж.
"""
from .net import Neuro
from .full import learn_full, losses_full
from .suggest import losses_own, suggest
from .train import learn, learn_cands, losses, losses_cands, quick_losses

__all__ = ["Neuro", "learn", "learn_cands", "losses", "losses_cands", "quick_losses", "losses_own", "losses_full", "suggest"]
