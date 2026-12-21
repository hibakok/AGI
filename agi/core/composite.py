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
вопросные обороты (facts.QUESTION_PREFIXES), вопросы о темах
(topics.topics_word) и глаголы просьб способностей (cantdo
.CANT_DOERS, этап 129: материал просьбы не рвётся по «и») — ни про
консоль, ни про хранение.
"""
from __future__ import annotations

from typing import List

from . import cantdo, facts, requestform, text, topics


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

    Этап 129 (живой дефект, найден смоук-тестом счёта): «и» в МАТЕРИАЛЕ
    просьбы способности — не разделитель частей. «посчитай буквы
    в слове кот и пёс» — одна просьба (материал — «кот и пёс»),
    а «считай римские числа и переведи из двоичной 101» — две просьбы:
    часть после «и» начинается своим глаголом. Дефис материала
    нормализация обращает в « и » («в слове м-и-р») — тем же правилом.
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
    # Просьба способности (этап 129): «и» разделяет её части, только
    # если каждая часть после «и» начинает СВОЮ мысль — свой глагол
    # просьбы или свой вопросный оборот; иначе «и» — часть материала,
    # и фраза не делится вовсе (деление рвало бы материал просьбы).
    # ЭТАП 351: голова просьбы узнаётся и ПОВЕЛИТЕЛЬНОЙ ФОРМОЙ
    # незнакомого глагола (requestform.request_head, тот же прецедент
    # этапа 310 у cantdo): «замени дом и кот на лес и пёс: …» — «и»
    # в СПИСКАХ пары замены — материал просьбы (synpipefit.
    # subject_pair), не разделитель частей: деление рвало бы списки
    # пары, и учёба умирала ДО синтеза (граница глубже ворот пары —
    # в самом делении фразы).
    tail = [part for part in parts[1:] if part]
    if (_request_head(head) or requestform.request_head(head)) \
            and any(not _own_start(part) for part in tail):
        return [phrase.strip()] if phrase.strip() else []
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


def _request_head(head: str) -> bool:
    """Начинается ли часть глаголом просьбы способности (CANT_DOERS).

    «посчитай буквы в слове кот и пёс» — начинается («посчитай»);
    «что такое москва и париж» — нет (вопрос, не просьба): правило
    материала действует только на просьбы.
    """
    return any(head.startswith(doer + " ")
               for doer in cantdo.CANT_DOERS)


def _own_start(part: str) -> bool:
    """Начинает ли часть СВОЮ мысль: свой глагол просьбы или свой
    вопросный оборот.

    «переведи из двоичной 101» и «что такое париж» — начинают;
    «пёс» и «р» — обрывки материала просьбы, не мысли.
    """
    if any(part.startswith(doer + " ")
           for doer in cantdo.CANT_DOERS):
        return True
    return any(part.startswith(prefix + " ")
               for prefix in facts.QUESTION_PREFIXES)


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
