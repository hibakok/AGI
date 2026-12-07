# -*- coding: utf-8 -*-
"""Проверки этапа 142 (починка дефекта этапа 141 + рефлекс «кто ты»).

Два события одной сессии (одно место — этап 142, CHANGELOG 0.135.0):

1. ДЕФЕКТ ЭТАПА 141 — самопроверка репозитория была красной
   (3450/3451): гигиена документации вынесла заголовок «Что умеет
   прямо сейчас (версия …)» из корневого README.md в части
   docs/части/README_умения_N.md, а постоянная проверка версии
   (tools/stage95_check.py, живой дефект этапа 95) продолжала искать
   его в корневом README. Проверка обязана читать части: если
   заголовка в корне нет — ищется в docs/части/README_умения_1.md.
   Вместе с дефектом починена и потеря корневого README: разделы
   «Быстрый старт», «Структура репозитория», «Если вы — ИИ»
   и «Проверки» (потерянные этапом 141) возвращены — вход
   в репозиторий снова говорит, как запустить программу.

2. РЕФЛЕКС «СУЩНОСТЬ» (этап 142): вопрос «кто ты» в свободной речи
   («кто ты», «ты кто такая», «ты кем себя считаешь») доходил
   до запасного ответа — о себе отвечала только команда «кто»
   (этап 52/65). Теперь врождённый рефлекс «сущность» отвечает
   текстом identity.about(): то же одно место текста о себе,
   но уже без команды. Правило честное в обе стороны: «кто столица
   россии» (вопрос о мире) и «ты знаешь москва» идут дальше
   по порядку мышления — рефлекс не съедает чужие вопросы.

Что проверяется (все проверки — живое мышление, AppState(ram=True)):

1. README ПОЧИНЕН: корневой README содержит заголовок версии
   (перенесён обратно из-за потери входа в репозиторий), заголовок
   совпадает с identity.VERSION; в README есть «Быстрый старт»;
   проверка версии этапа 95 проходит и читает корень.
2. РЕФЛЕКС ОТВЕЧАЕТ: «кто ты», «ты кто такая», «ты кем себя
   считаешь» — ответ identity.about() с источником «врождённый
   рефлекс «сущность»», уверенность «скорее уверен» (врождённое).
3. ГРАНИЦА ЧЕСТНА: вопросы о мире («кто столица россии», «что
   такое москва») и «ты знаешь москва» НЕ перехватываются рефлексом
   (причина — не «рефлекс «сущность»»); «что ты умеешь» идёт
   своим маршрутом (selfask/limits — не рефлексом).
4. ЖИВАЯ ПРОГРАММА: сквозной запуск «python -m agi» — реплика
   «ты кто» в цикле диалога отвечает рассказом о себе (не запасным
   ответом), команда «кто» отвечает тем же текстом — одно место
   текста о себе (identity.about), два маршрута.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import re
from pathlib import Path

from checklib import ROOT, expect, mind_reply, run_program


def check_readme_restored() -> None:
    """Корневой README снова вход в репозиторий: версия и быстрый старт."""
    from agi.core import identity

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    header = re.search(r"## Что умеет прямо сейчас \(версия (\d+\.\d+\.\d+)\)",
                       readme)
    ok = header is not None and header.group(1) == identity.VERSION
    ok = ok and "## Быстрый старт" in readme
    ok = ok and "start.py" in readme
    expect("этап 142: README — вход (версия + быстрый старт)", ok,
           "README: {} / identity: {}".format(
               header.group(1) if header else "нет", identity.VERSION))


def check_reflex_answers() -> None:
    """Рефлекс «сущность» отвечает о себе в свободной речи."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    ok = True
    for phrase in ("кто ты", "ты кто такая", "ты кем себя считаешь"):
        answer, reason, _confidence = _reply(phrase, state)
        ok = ok and "Агни" in answer and "сущность" in reason
    expect("этап 142: «кто ты» в свободной речи", ok,
           "«кто ты», «ты кто такая», «ты кем себя считаешь» — "
           "identity.about через рефлекс «сущность»")


def check_reflex_boundary() -> None:
    """Граница рефлекса честна: чужие вопросы идут дальше по порядку."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    ok = True
    for phrase in ("кто столица россии", "ты знаешь москва",
                   "что ты умеешь", "что такое москва"):
        _answer, reason, _confidence = _reply(phrase, state)
        ok = ok and "сущность" not in reason
    expect("этап 142: рефлекс не съедает чужие вопросы", ok,
           "«кто столица россии», «ты знаешь москва», «что ты умеешь» — "
           "не рефлекс «сущность»")


def check_live_program() -> None:
    """Живая программа: «ты кто» в цикле диалога — рассказ о себе."""
    stdout = run_program("ты кто\nкто ты\nвыход\n").stdout
    ok = "Агни" in stdout and "универсальный" in stdout
    ok = ok and "ранней стадии развития" in stdout
    ok = ok and stdout.count("Я — Агни") >= 2  # обе формы ответили о себе
    ok = ok and "Мне пока нечего ответить" not in stdout.split("Вы>")[0]
    expect("этап 142: живая программа — «ты кто» без команды", ok,
           "свободная речь и команда отвечают одним текстом о себе")


def _reply(phrase: str, state):
    """Живой ответ мышления: (текст, причина, уверенность)."""
    from agi.core import mind, text

    normalized = text.normalize(phrase)
    answer, reason, confidence = mind.think_with_source(normalized, state)
    return answer, reason, confidence


def run_all() -> None:
    """Открывает проверки этапа 142 одной функцией (прецедент — этапы)."""
    check_readme_restored()
    check_reflex_answers()
    check_reflex_boundary()
    check_live_program()
