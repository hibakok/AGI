# -*- coding: utf-8 -*-
"""Поток опыта — единая предсказывающая модель: пакеты кирпичиков.

Единственный обучаемый субстрат, который видит ВЕСЬ опыт системы
одной валютой токенов и учится предсказывать следующий токен. Слои
вниз: config (размеры) -> tokens (словарь) -> linalg (математика) ->
grads (параметры, Адам) -> block (слой) -> model (сеть) -> train
(обучение) -> store (хранение) -> stream (фасад). Импортирует только
agi.system по смыслу (не знает ни core, ни console). Архитектура и
планы — docs/Поток.md.
"""
from .config import DEFAULT, TINY, Config
from .stream import Stream, profile, turns_of

__all__ = ["Config", "DEFAULT", "TINY", "Stream", "profile", "turns_of"]
