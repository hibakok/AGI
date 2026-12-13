# -*- coding: utf-8 -*-
"""Проверки этапа 252: отрицание у связей-действий.

Этап родила ревизия 52 «Критического разбора» (живая проба ДО кода —
tools/probe252_before.py); здесь проверяется ПОВЕДЕНИЕ ПОСЛЕ правки
(живые сценарии — AppState, настоящие обороты реплики).

Разрывы пробы (все закрыты этим этапом):

1. ЗАПИСЬ — МУСОР. «пингвин не ест рыбу» при выученной связи
   писала ПОЗИТИВНЫЙ факт с ФАНТОМНЫМ субъектом «пингвин не».
2. ПОПРАВКА — ТУПИК. «кит ест рыбу» + «кит не ест рыбу» не
   слышалась вовсе — неверный факт-связь жил вечно.
3. УРОК-ОТРИЦАНИЕ НЕ ЗАКРЫВАЛ ЗОНУ. Вопрос зоны + урок-отрицание
   падал в запасной отказ, контур обучения рвался.

Проверки ниже (живой диалог, repl_learn):

Этап 252 — запись отрицания:

1. ГЛАВНЫЙ РАЗРЫВ: «пингвин не ест рыбу» пишется ключом «X не R Y»
   видом «отрицание»; фантомный субъект не рождается;
2. ПОПРАВКА: позитивный факт убирается, отрицание пишется;
   счётчик «споры решены» растёт; летопись помнит поправку;
3. ПОВТОР отрицания — не спор с собой, вид не перезаписывается;
4. ВОПРОС ПОСЛЕ УРОКА-ОТРИЦАНИЯ отвечает знанием с полярностью «не»;
   зона закрыта (контур обучения цел);
5. СВОДКА о слове видит отрицательные факты («НЕ ест»);
6. ГРАФ ВЫВОДА не строит рёбер из отрицаний/фантомов;
7. ПОВТОР СТРУКТУРЫ с «не» не учит связь (segment честно молчит);
8. РЕГРЕССИЯ: позитивный путь связей прежний (запись, выучивание
   повтором, вопросы по связям, споры связей); «?»-ворота и уроки
   зон прежние; тройки этапа 251 прежние.

Запуск: python tools/stage252_check.py (или из selfcheck).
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


def _learn_eat(state) -> None:
    """Выучить связь «ест» повтором структуры (живой путь)."""
    _say("кот ест рыбу", state)
    _say("пёс ест мясо", state)


def check_write_denial() -> None:
    """Этап 252: отрицание пишется ключом «не», фантома нет."""
    from agi.core import factkind

    state = _fresh()
    _learn_eat(state)
    first = _say("пингвин не ест рыбу", state)
    expect("252: отрицание услышано",
           "НЕ ест" in first, first[:80])
    # Ключ — «X не R Y», вид «отрицание»; фантома «пингвин не» нет:
    negative = state.memory.get_fact("пингвин не ест рыбу")
    expect("252: ключ отрицания «X не R Y»",
           negative is not None, str(state.memory.items()))
    kind = state.memory.kind("пингвин не ест рыбу")
    expect("252: вид знания — «отрицание»",
           kind == factkind.DENIAL, str(kind))
    phantom = state.memory.get_fact("пингвин не")
    expect("252: фантомного субъекта нет",
           phantom is None, str(state.memory.items()))
    # Позитивная запись той же пары не родилась:
    positive = state.memory.get_fact("пингвин ест рыбу")
    expect("252: позитивного факта нет",
           positive is None, str(state.memory.items()))


def check_fix_by_denial() -> None:
    """Этап 252: поправка отрицанием убирает неверный факт-связь."""
    state = _fresh()
    _learn_eat(state)
    _say("кит ест рыбу", state)  # неверное знание записано
    fixed = _say("кит не ест рыбу", state)
    expect("252: поправка названа",
           "поправила" in fixed, fixed[:90])
    expect("252: неверный факт убран",
           state.memory.get_fact("кит ест рыбу") is None,
           str(state.memory.items()))
    expect("252: отрицание записано",
           state.memory.get_fact("кит не ест рыбу") is not None,
           str(state.memory.items()))
    counters = state.counters
    expect("252: счётчик «споры решены» вырос",
           counters.value("споры решены") >= 1,
           str(counters.value("споры решены")))
    bio_events = state.bio.events()
    expect("252: летопись помнит поправку",
           any("поправка речью" in one[1] for one in bio_events),
           "; ".join(str(one[1]) for one in bio_events[:3]))


def check_repeat_denial() -> None:
    """Этап 252: повтор отрицания — не спор, вид не перезаписывается."""
    from agi.core import factkind

    state = _fresh()
    _learn_eat(state)
    _say("пингвин не ест рыбу", state)
    again = _say("пингвин не ест рыбу", state)
    expect("252: повтор отрицания спокоен (факт, как повтор позитивной связи)",
           "помню" in again.lower(), again[:90])
    kind = state.memory.kind("пингвин не ест рыбу")
    expect("252: вид остался «отрицание»",
           kind == factkind.DENIAL, str(kind))
    # Спор с собой не родился (одна запись, не две):
    denial_keys = [one for one, _v in state.memory.items()
                   if " не ест " in one]
    expect("252: двойной записи нет",
           len(denial_keys) == 1, str(denial_keys))


def check_question_after_denial() -> None:
    """Этап 252: урок-отрицание закрывает зону; вопрос достаёт знание."""
    state = _fresh()
    asked = _say("пингвин ест что", state)
    expect("252: вопрос зоны живёт зоной",
           "нечего ответить" in asked, asked[:80])
    lesson = _say("пингвин не ест рыбу", state)
    expect("252: урок-отрицание услышан уроком",
           "НЕ ест" in lesson and "Урок" not in lesson[:1], lesson[:90])
    again = _say("пингвин ест что", state)
    expect("252: повтор вопроса — знанием с полярностью",
           "НЕ ест" in again and "пингвин" in again, again[:90])
    # Зона закрыта (контур обучения цел — главный разрыв №3):
    zones = [one for one, _c in state.gaps.items()
             if one == "пингвин ест что"]
    expect("252: зона закрыта уроком-отрицанием",
           not zones, str(state.gaps.items()))


def check_summary_denial() -> None:
    """Этап 252: сводка о слове видит отрицательные факты."""
    state = _fresh()
    _learn_eat(state)
    _say("пингвин не ест рыбу", state)
    summary = _say("что ты знаешь про пингвин", state)
    expect("252: сводка несёт отрицание",
           "НЕ ест" in summary, summary[:120])


def check_graph_denial() -> None:
    """Этап 252: граф вывода не строит рёбер из отрицаний."""
    from agi.core import graphedges

    state = _fresh()
    _learn_eat(state)
    _say("пингвин не ест рыбу", state)
    edges = graphedges.edges(state.memory, state.relations)
    phantoms = [e for e in edges if e.subject.endswith(" не")
                or e.subject == "не"]
    expect("252: фантомных рёбер нет", not phantoms, str(phantoms))
    denial_edges = [e for e in edges
                     if e.subject == "пингвин" or e.obj == "пингвин"]
    expect("252: позитивных рёбер про пингвина нет (отрицание — не путь)",
           not denial_edges, str(denial_edges))


def check_segment_ne() -> None:
    """Этап 252: повтор структуры с «не» не учит связь."""
    state = _fresh()
    _say("кот ест рыбу", state)
    # Контрольный позитивный повтор рождает связь «ест»:
    _say("пёс ест мясо", state)
    relations = state.relations.list_relations()
    expect("252-контроль: связь «ест» выучена",
           ("ест",) in relations, str(relations))
    state2 = _fresh()
    _say("кот ест рыбу", state2)
    _say("кот не ест мясо", state2)
    relations2 = state2.relations.list_relations()
    expect("252: «не»-повтор не рождает связь",
           ("ест",) not in relations2, str(relations2))
    expect("252: фантомного факта при «не»-повторе нет",
           state2.memory.get_fact("кот не ест мясо") is None
           and state2.memory.get_fact("кот ест мясо") is None,
           str(state2.memory.items()))


def check_regression_positive() -> None:
    """Этап 252: позитивный путь связей прежний."""
    state = _fresh()
    # Выучивание повтором:
    _learn_eat(state)
    relations = state.relations.list_relations()
    expect("252-регрессия: связь «ест» выучена повтором",
           ("ест",) in relations, str(relations))
    # Запись позитивного факта:
    wrote = _say("кит ест рыбу", state)
    expect("252-регрессия: позитивная запись жива",
           "Усышал и запомнил".replace("Усы", "Услы") in wrote or
           "Услышал и запомнил" in wrote, wrote[:80])
    expect("252-регрессия: позитивный ключ жив",
           state.memory.get_fact("кит ест рыбу") is not None,
           str(state.memory.items()))
    # Вопрос по связи (позитивный) прежний:
    answer = _say("кто ест рыбу", state)
    expect("252-регрессия: обратный вопрос по связи прежний",
           "кот" in answer or "из разговора" in answer, answer[:90])
    # Вопрос прямой:
    forward = _say("кот ест что", state)
    expect("252-регрессия: прямой вопрос по связи прежний",
           "рыбу" in forward, forward[:90])


def check_regression_triples() -> None:
    """Этап 252: тройки этапа 251 и «?»-ворота прежние."""
    state = _fresh()
    # Поправка тройки (этап 251) жива:
    _say("кит это рыба", state)
    fixed = _say("кит это не рыба", state)
    expect("252-регрессия: поправка тройки этапа 251 жива",
           "НЕ" in fixed and state.memory.get_fact("кит это рыба") is None,
           fixed[:90])
    # «?»-связь не пишет факт (этап 250):
    _learn_eat(state)
    asked = _say("лондон ест рыбу?", state)
    expect("252-регрессия: «?»-связь не пишет факт",
           state.memory.get_fact("лондон ест рыбу") is None,
           str(state.memory.items()))
    # Урок зоны (позитивный, этап 237) прежний:
    state2 = _fresh()
    _say("акула дышит чем", state2)
    lesson = _say("акула дышит жабрами", state2)
    expect("252-регрессия: позитивный урок зоны прежний",
           "Услышал и запомнил урок" in lesson, lesson[:90])


def run_all() -> None:
    """Все проверки этапа одной пачкой (звёт selfcheck)."""
    check_write_denial()
    check_fix_by_denial()
    check_repeat_denial()
    check_question_after_denial()
    check_summary_denial()
    check_graph_denial()
    check_segment_ne()
    check_regression_positive()
    check_regression_triples()
    print("stage252_check: все проверки пройдены")


if __name__ == "__main__":
    run_all()
