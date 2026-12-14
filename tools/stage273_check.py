# -*- coding: utf-8 -*-
"""Проверки этапа 273: нить после «они»-класса — предмет разговора.

Этап родила живая проба ДО кода (tools/probe273_before.py — сто
тринадцатая сессия, независимый анализ по коду и живому диалогу):
«они»-КЛАСС («кит это зверь. они живут в океане», этап 272) писал
класс «зверь» ПОСЛЕДНИМ предметом нити — и живая речь, вернувшись
к единственному собеседнику («а он дышит чем» — так спрашивают
про кита; уроки «он …» — про кита тоже), теряла предмет: «он»
разрешался КЛАССОМ (знание «кит дышит лёгкими» не находилось
вовсе, урок писался фактом «зверь дышит лёгкими»). Прямое попрание
требований 2/3 цели: живая речь учит местоимением ОН после урока
множественным — программа обязана слышать.

Закрыто этапом 273 (0.264.0): resolve возвращает ПРИЗНАК КЛАССА
(четвёртый элемент — «они» родился КЛАССОМ из факта, не предметом
нити), note по признаку класс в нить НЕ ПИШЕТ — предметом разговора
остаётся тот, кто представил класс («кит»); урок о классе живёт
кандидатом о классе (фраза уже разрешена), повторные «они» честно
разрешаются классом снова (разрешение — чистый предикат над памятью).

Что проверяется (все — на живом обороте repl_learn):

1. ВОПРОС: «кит дышит лёгкими» → «кит это зверь» → «они живут
   в океане» → «он дышит чем» — знание о КИТЕ найдено;
2. УРОК: «они»-класс → «он дышит лёгкими» — факт пишется о КИТЕ
   («зверь дышит лёгкими» в памяти нет);
3. ПРИЗНАК КЛАССА: resolve «они»-классом возвращает True,
   множественным предметом — False, единичные — False;
4. КОНТРАКТ 272 ЖИВ: кандидат урока — о классе, фантома «они»
   нет, факт пары — о классе (нить при этом держит кита);
5. КЛАССИКА 258/268 ЖИВА: единичные местоимения пишутся предметом,
   множественные — множественным предметом;
6. НОВОЕ ПОДЛЕЖАЩЕЕ: «кит дышит воздухом» после «они»-класса
   перезаписывает нить честно.

Запуск: python tools/stage273_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живая реплика: ответ текстом (плоские строки для поиска)."""
    return flat(repl_learn(phrase, state)[0])


def check_question_returns() -> None:
    """1: вопрос «он …» после «они»-класса — знание о КИТЕ."""
    state = _fresh()
    _say("акула дышит жабрами", state)
    _say("кит дышит лёгкими", state)
    _say("кит это зверь", state)
    _say("они живут в океане", state)     # «они» = зверь (класс)
    answer = _say("он дышит чем", state)
    expect("273-вопрос: «он» после «они»-класса — знание о ките",
           "кит» — дышит" in answer and "лёгкими" in answer,
           answer[:90])


def check_lesson_returns() -> None:
    """2: урок «он …» после «они»-класса — факт о КИТЕ."""
    state = _fresh()
    _say("акула дышит жабрами", state)
    _say("кит это зверь", state)
    _say("они живут в океане", state)     # «они» = зверь (класс)
    _say("он дышит лёгкими", state)       # урок местоимением ОН
    expect("273-урок: факт о ките, не о классе",
           state.memory.get_fact("кит дышит лёгкими") == "лёгкими"
           and state.memory.get_fact("зверь дышит лёгкими") is None,
           str(list(state.memory.items()))[:110])
    answer = _say("он дышит чем", state)
    expect("273-урок: вопрос находит знание о ките",
           "кит» — дышит" in answer, answer[:80])


def check_class_flag() -> None:
    """3: признак класса в resolve — класс True, предмет False."""
    from agi.core import anaphora

    state = _fresh()
    _say("кит это зверь", state)           # нить: кит
    klass = anaphora.resolve("они живут в океане", state)
    expect("273-признак: «они»-класс помечен классом",
           klass is not None and klass[3] is True
           and klass[2] == "зверь")

    plural = _fresh()
    _say("киты это звери", state=plural)  # нить: киты
    resolved = anaphora.resolve("они дышат жабрами", plural)
    expect("273-признак: «они» множественным — не класс",
           resolved is not None and resolved[3] is False
           and resolved[2] == "киты")

    singular = _fresh()
    _say("кит это зверь", state=singular)
    resolved = anaphora.resolve("он дышит лёгкими", singular)
    expect("273-признак: единственное местоимение — не класс",
           resolved is not None and resolved[3] is False
           and resolved[2] == "кит")


def check_272_contract_alive() -> None:
    """4: контракт этапа 272 жив — урок о классе, нить о ките."""
    state = _fresh()
    _say("кит это зверь", state)
    _say("они живут в океане", state)
    expect("273-контракт 272: кандидат урока — о классе",
           "зверь живут в океане" in state.relations.candidates(),
           str(state.relations.candidates())[:90])
    expect("273-контракт 272: нить держит кита, фантома нет",
           "они" not in state.thread._items
           and state.thread.last() == "кит",
           repr(state.thread._items))
    _say("кроты живут в норах", state)
    expect("273-контракт 272: факт пары — о классе",
           state.memory.get_fact("зверь живут в океане") == "океане"
           and state.memory.get_fact("они живут в океане") is None,
           str(list(state.memory.items()))[:110])


def check_classics_alive() -> None:
    """5: классика 258/268 — местоимения пишутся предметами."""
    state = _fresh()
    _say("акула дышит жабрами", state)
    _say("кит это зверь", state)
    lesson = _say("он дышит лёгкими", state)
    answer = _say("он дышит чем", state)
    expect("273-классика 258: «он» — знание о ките",
           "лёгкими" in answer and "связь" in lesson.lower(),
           answer[:80])

    plural_state = _fresh()
    _say("киты это звери", plural_state)
    _say("они живут в океане", plural_state)
    _say("дельфины живут в море", plural_state)
    plural_answer = _say("они живут где", plural_state)
    expect("273-классика 268: «они» множественным — знание",
           "море" in plural_answer
           and plural_state.thread.last() == "дельфины",
           plural_answer[:80])


def check_new_subject() -> None:
    """6: новое подлежащее после «они»-класса перезаписывает нить."""
    state = _fresh()
    _say("акула дышит жабрами", state)
    _say("кит это зверь", state)
    _say("они живут в океане", state)     # «они» = зверь (класс)
    _say("кит дышит воздухом", state)      # новое подлежащее кит
    answer = _say("он дышит чем", state)
    expect("273-новое подлежащее: нить перезаписана китом",
           "воздухом" in answer and "кит» — дышит" in answer,
           answer[:90])


def run_all() -> None:
    """Все проверки этапа 273 (вызывается selfcheck через stages)."""
    check_question_returns()
    check_lesson_returns()
    check_class_flag()
    check_272_contract_alive()
    check_classics_alive()
    check_new_subject()


if __name__ == "__main__":
    run_all()
