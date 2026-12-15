# -*- coding: utf-8 -*-
"""Прогноз и удивление нейро-основы (этап 170/182; вынесено из embed.py
гигиеной потолка этапа 281 — прецедент embedwords/embedstatus: показ
и меры прогноза — не ДАННЫЕ модели, а её кирпичики).

Кирпичики модуля (по методике: вход, выход, функция):

- foresee(model, context, limit) — прогноз следующих слов по контексту
  речи: [слово, …] ≤ limit. Кандидаты — слова, встречавшиеся после
  контекстных слов (индекс продолжений); каждый меряется скалярным
  произведением скрытого слоя с его выходным вектором. Итог — топ
  limit; при равенстве — алфавит (детерминизм). Пустой контекст
  или словарь — пустой список: честное молчание. limit=None — весь
  ранг (этап 280: модель себя фильтрует знаки конца ДО среза).
- note_surprise(model, guess, words) — копит удивление нейро-основы
  (этап 182): сюрприз честен в двух порогах — модель ПРОБОВАЛА
  предсказать и не угадала; удивляет слово ВНЕ прогноза. Попадание
  и молчание — не удивление. Число промахов слова — валюта
  любопытства (порог EMBED_CURIOUS_DEMAND — у модели).

Модель (embed.Embed) передаётся утённой типизацией (атрибуты _vocab,
_follows, _vec_out, _curiosity, _trainer, context, TOP, curiosity_cap).
Модуль не знает ни консоли, ни файлов.
"""
from __future__ import annotations

from typing import Dict, List, Optional


def foresee(model, context: List[str],
            limit: Optional[int] = None) -> List[str]:
    """Прогноз следующих слов по контексту речи: [слово, …] ≤ limit.

    Кандидаты — слова, встречавшиеся после контекстных слов (индекс
    продолжений); каждый меряется скалярным произведением скрытого
    слоя с его выходным вектором. Итог — топ limit (пустой limit —
    потолок TOP модели, прежние вызовы побитовы); при равенстве —
    алфавит (детерминизм). Пустой контекст или словарь — пустой
    список: честное молчание. Параметр limit (этап 275) — проходу
    порождения нужен весь ранг: повторы срезает сам (урок этапа
    190: потолок топ-3 душит проход). Этап 280: limit=None — весь
    ранг (модель себя фильтрует знаки конца ДО среза).
    """
    if limit is None:
        limit = model.TOP
    hidden = model._trainer.hidden(model, context)
    if hidden is None:
        return []
    votes: Dict[str, float] = {}
    for word in context[-model.context:]:
        for other in model._follows.get(word, {}):
            if other in votes:
                continue
            row = model._vec_out[model._vocab[other]]
            votes[other] = sum(one * two
                               for one, two in zip(hidden, row))
    ranked = sorted(votes.items(), key=lambda item: (-item[1], item[0]))
    return [word for word, _score in ranked[:limit]]
    votes: Dict[str, float] = {}
    for word in context[-model.context:]:
        for other in model._follows.get(word, {}):
            if other in votes:
                continue
            row = model._vec_out[model._vocab[other]]
            votes[other] = sum(one * two
                               for one, two in zip(hidden, row))
    ranked = sorted(votes.items(), key=lambda item: (-item[1], item[0]))
    return [word for word, _score in ranked[:limit]]


def note_surprise(model, guess: List[str], words: List[str]) -> None:
    """Копит удивление нейро-основы: слова непредсказанной реплики (182).

    Сюрприз честен в двух порогах, тех же, что у таблиц (этап 171):
    модель ПРОБОВАЛА предсказать и не угадала. Отличие голоса
    векторов: таблица считала удивлённым любое слово промаха,
    модель слышит СВОЮ ошибку точнее — удивляет слово ВНЕ
    прогноза (называл других, а пришло это). Попадание и молчание
    — не удивление. Число промахов слова — валюта любопытства
    (порог EMBED_CURIOUS_DEMAND отделяет интерес от шума).
    """
    for word in words:
        if word in guess:
            continue  # названное заранее — не сюрприз
        if word in model._curiosity:
            model._curiosity[word] += 1
        elif len(model._curiosity) < model.curiosity_cap:
            model._curiosity[word] = 1
