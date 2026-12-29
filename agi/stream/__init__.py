# -*- coding: utf-8 -*-
"""Поток опыта — единая предсказывающая модель: пакеты кирпичиков.

Единственный обучаемый субстрат, который видит ВЕСЬ опыт системы
одной валютой токенов и учится предсказывать следующий токен. Живая
модель — взгляды: СЧЁТ (counter.py: точная память за один проход),
ВЕСА (features/classes/weights: обобщение, веса учатся ошибкой) и
ГЛУБИНА (deep/: обучаемая двоичная сеть, docs/Поток.md, раздел 6в);
слои вниз: config (размеры) -> tokens (словарь) -> counter/weights ->
cstore/wstore (хранение) -> stream (фасад). Нейронная лаборатория (linalg,
grads, block, model, train, store, bit*) остаётся для опытов и
проверок этапов 475–477, в живом потоке не работает. Импортирует только
agi.system по смыслу (не знает ни core, ни console). Архитектура и
планы — docs/Поток.md.
"""
from .config import DEFAULT, TINY, Config
from .counter import Counter
from .deep import DeepConfig, DeepNet
from .stream import Stream, profile, turns_of

__all__ = ["Config", "Counter", "DEFAULT", "DeepConfig", "DeepNet", "TINY",
           "Stream", "profile", "turns_of"]
