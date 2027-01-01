# -*- coding: utf-8 -*-
"""Ночная школа: опыт без человека — учитель отвечает на самовопросы, ученик слышит пары (этап 491).

ДИАГНОЗ ПО КОДУ (сессия 281, продолжение этапа 490): ученик в цикле
(Поток) дословно держит лишь ПОВТОРЁННЫЕ обороты — первый живой вопрос
«что такое киты?» после услышанного «киты это звери» он не повторяет:
пары «вопрос → ответ» в его опыте не было. Двигатель простаивает между
репликами, хотя у программы уже есть умение (рукописной ум отвечает из
памяти) и есть знания (факты памяти).

ЛЕКАРСТВО — ШКОЛА: программа сама ставит вопросы по СВОИМ знаниям
(«что такое X?» по каждому факту памяти), рукописной ум отвечает тем же
путём, что живой реплике (mind.think_with_source — текст ответа тот же,
что услышит человек), и пара «вопрос → ответ» пишется ТОЛЬКО в Поток
(Stream.school: без замера и без эпизодов). Ученик слышит урок ДО
первого живого вопроса и отвечает с первого раза. Эхо исключено: в
память ядра, журнал и нить разговора школьные пары не попадают; ответ
«не знаю» и «услышал» уроком не считаются.

Кирпичики (вход → выход → функция):
- questions(state) → [фраза] — самовопросы: «что такое X?» по каждому
  определению памяти (свои знания — свой учебник; без словаря тем);
- lesson(state, pairs) → int — один урок: до pairs пар в Поток за
  потолок времени SECONDS; возвращает число вошедших пар.

Модуль знает мышление (учитель), память (источник вопросов) и Поток
(через state.stream); ни про консоль, ни про печать он не знает.
"""
from __future__ import annotations

import random
import time
from typing import List

from . import answerkind, grounding, mind, stated

PAIRS = 200        # потолок школьных пар за один урок (доли секунды на среднем ПК)
SECONDS = 1.5      # потолок времени одного урока
SEED = 20261230    # зерно выбора пар, когда фактов больше потолка


def questions(state) -> List[str]:
    """Самовопросы из собственных знаний: «что такое X?» по каждому определению памяти.

    Ключ факта — целое высказывание («киты это звери»); предмет X и
    определение разбираются тем же кирпичиком, каким живая речь
    (stated.statement). Не определение («пчёлы делают мёд») — не вопрос.
    Один предмет — один вопрос, порядок алфавитный (память отдаёт ключи
    по алфавиту).
    """
    asked: List[str] = []
    for key, _value in state.memory.items():
        parts = stated.statement(key)
        if parts is not None and parts[0] not in asked:
            asked.append(parts[0])
    return ["что такое {}?".format(word) for word in asked]


def lesson(state, pairs: int = PAIRS) -> int:
    """Один урок школы: до pairs пар «самовопрос → ответ учителя» в Поток.

    Фактов больше потолка — берётся случайная выборка (зерно меняется с
    опытом: за несколько стартов школа проходит все). Ответ учителя
    «не знаю» или «услышал» уроком не считается. Авария модели останавливает
    урок, не роняя программу. -> сколько пар вошло.
    """
    asked = questions(state)
    if len(asked) > pairs:
        random.Random(SEED + state.stream.tokens).shuffle(asked)
        asked = asked[:pairs]
    began = time.monotonic()
    done = 0
    for question in asked:
        if time.monotonic() - began > SECONDS:
            break
        answer, reason, _confidence = mind.think_with_source(question, state)
        if mind.no_answer(reason) or answerkind.heard_only(reason):
            continue
        try:
            state.stream.school(question, answer, ground=grounding.facts(question, state))   # этап 550: с фактами о предмете
            _mind_school(question, answer, state)   # этап 553: та же пара — Башне ума
        except (MemoryError, OverflowError, ValueError, FloatingPointError):
            break
        done += 1
    return done


def _mind_school(question: str, answer: str, state) -> None:
    """Школьная пара — и Башне ума (этап 553): весь опыт кормит одну модель; состояние без ума пропускает."""
    mind = getattr(state, "mind", None)
    if mind is not None:
        mind.lesson(question, answer, grounding.fact_text(question, state))
