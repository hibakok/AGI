# -*- coding: utf-8 -*-
"""Самопроверка Потока (команда «статус»): модель учится на опыте.

На малой модели повторённый оборот должен НАУЧИТЬСЯ: после многих
повторов вопрос предсказывает свой ответ с концом реплики. Проверка —
живой ученик, а не чтение констант.

Кирпичик: run_self_checks -> [Check] (тот же формат, что core/selfcheck.py).
"""
from __future__ import annotations

from collections import namedtuple

Check = namedtuple("Check", ["name", "ok", "detail"])

REPEATS = 50


def check_learning() -> Check:
    """Повторённая пара «два плюс два = четыре» предсказывается после учёбы."""
    from ..stream import Stream, TINY

    stream = Stream(TINY)
    for _ in range(REPEATS):
        stream.turn("два плюс два", "четыре")
    found = stream.forecast(stream.context("два плюс два"))
    if found is None:
        return Check("поток: обучение предсказывает ответ", False, "модель не обучена")
    ids, probs, ended = found
    words = [stream.vocab.word_of(one) for one in ids]
    ok = words == ["четыре"] and ended and probs[0] >= 0.4
    detail = "«два плюс два» -> «{}» (уверенность {:.0%})".format(
        " ".join(words), probs[0] if probs else 0.0)
    return Check("поток: обучение предсказывает ответ", ok, detail)


def run_self_checks() -> list:
    """Проверки Потока одной строкой для core/selfcheck.run_checks."""
    return [check_learning()]
