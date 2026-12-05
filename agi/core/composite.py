# -*- coding: utf-8 -*-
"""Разбор составных вопросов: деление фразы по союзу «и» (этапы 9+22).

Вынесено из core/mind.py по прецеденту reflexes/facts/wordfacts (этап
42 — гигиена лимита строк): разбор фразы — чистый кирпичик, ему не
нужны ни мышление, ни состояние, только текст и вопросные обороты.

«что такое москва и что такое париж» -> две части, каждая получает
свой ответ. Части чистятся от повторов вопросных оборотов («что такое
москва и что такое париж» -> части «что такое москва» и «что такое
париж»). Без «и» — список из самой фразы.

Этап 22: союз «и» внутри фильтра вопроса о темах — не разделитель
частей («о чём мы говорили больше всего про кофе и зонт» — фильтр
из альтернатив, темы разбирают фразу целиком; см. topics._filter
_groups) — такой вопрос не делится вовсе.

Модуль маленький и самостоятельный: знает только текст (text),
вопросные обороты (facts.QUESTION_PREFIXES) и вопросы о темах
(topics.topics_word) — ни про консоль, ни про хранение.
"""
from __future__ import annotations

from typing import List

from . import facts, text, topics


def split(phrase: str) -> List[str]:
    """Делит составной вопрос по союзу «и»: «а и б» -> [«а», «б»].

    Кирпичик этапа 9 docs/ROADMAP.md: фразы с несколькими ключами
    («что такое москва и что такое париж») получают один ответ на каждую
    часть. Части чистятся от повторов вопросных оборотов («что такое
    москва и что такое париж» -> части «что такое москва» и «что такое
    париж»). Без «и» — список из самой фразы (один элемент).

    Этап 22: союз «и» внутри фильтра вопроса о темах — не разделитель
    частей («о чём мы говорили больше всего про кофе и зонт» — фильтр
    из альтернатив, темы разбирают фразу целиком; см. topics._filter
    _groups) — такой вопрос не делится вовсе.
    """
    normalized = text.normalize(phrase)
    if " и " not in normalized:
        return [phrase.strip()] if phrase.strip() else []
    needle = topics.topics_word(phrase)
    if needle is not None and " и " in needle:
        # Вопрос о темах, и «и» сидит в его фильтре: делим не здесь —
        # фильтр разбирает альтернативы сам (этап 22).
        return [phrase.strip()] if phrase.strip() else []
    head, _, rest = normalized.partition(" и ")
    parts = [head.strip()]
    while True:
        piece, separator, rest = rest.partition(" и ")
        parts.append(piece.strip())
        if not separator:
            break
    # Части без вопросных оборотов в середине: «москва и что такое париж»
    # -> обе части получают оборот первой, если он у неё есть.
    first_prefix = ""
    for prefix in facts.QUESTION_PREFIXES:
        if head.startswith(prefix + " "):
            first_prefix = prefix + " "
            break
    cleaned: List[str] = []
    for part in parts:
        if not part:
            continue
        if first_prefix and not part.startswith(first_prefix):
            # Переносим оборот первой части на остальные, если у части
            # нет своего («что такое москва и париж» -> обе с оборотом).
            own = any(part.startswith(other + " ")
                     for other in facts.QUESTION_PREFIXES)
            if not own:
                part = first_prefix + part
        cleaned.append(part)
    return cleaned


def answers_for(parts: List[str], state: "object") -> List[str]:
    """Ответы на каждую часть составного вопроса (пустых частей нет).

    Вынесено из mind.py гигиеной лимита строк (этап 122, прецедент —
    split здесь же): часть, на которую не нашлось ответа, честно
    говорит об этом — соседние части не мешают друг другу. Вызывает
    мышление целиком (think_with_source) через поздний импорт —
    цикла импортов нет.
    """
    from . import mind

    replies: List[str] = []
    for part in parts:
        reply, reason, _ = mind.think_with_source(part, state)
        if reason.startswith("ничего не подошло"):
            replies.append("Про «{}» мне пока нечего сказать.".format(part))
        else:
            replies.append(reply)
    return replies
