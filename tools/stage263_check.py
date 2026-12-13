# -*- coding: utf-8 -*-
"""Проверки этапа 263: зона урока не рвёт группу-предмет.

Этап родила живая проба ДО кода (tools/probe263_before.py —
независимый анализ по коду и живому диалогу; продолжение нити
этапов 258–262): этап 262 защитил ПОВТОР СТРУКТУРЫ полом известной
группы, но путь УРОКА ЗОНЫ рождает связь НАПРЯМУМ (zonelesson.heard
зовёт relations.learn, минуя защищённый relationwitness.match) —
голова урока режется по последнему слову, и для группы-предмета
связью становилось СУЩЕСТВИТЕЛЬНОЕ её имени. Три стороны разрыва,
все измерены пробой ДО правок: (1) свойственный вопрос («красное
море какое?» → урок «красное море тёплое») рождал мусорную связь
«море» с субъектом «красное»; (2) НАСТОЯЩЕЕ МНЕНИЕ терялось —
ворота зоны отдавали оценочный урок («красивое») мусорной связи
раньше мнения; (3) ИЗВЕСТНАЯ группа («красное море какого цвета?»
при определении) всё равно рвалась.

Здесь проверяется ПОВЕДЕНИЕ ПОСЛЕ правки (живые обороты реплики
через checklib.repl_learn — тот же путь, что у пользователя).

Что проверяется (все — на живом обороте, если не сказано иное):

1. СВОЙСТВЕННЫЙ ВОПРОС НЕ РОЖДАЕТ МУСОРА: «красное море какое?»
   → урок «красное море тёплое» — связи нет, урок живёт
   кандидатом.
2. МНЕНИЕ НА СВОЙСТВЕННОМ ВОПРОСЕ ЖИВЁТ: «красное море какое?»
   → урок «красное море красивое» — дорога мнения (не мусорная
   связь), предмет честный — «красное море».
3. ИЗВЕСТНАЯ ГРУППА У ЗОНЫ ЗАЩИЩЕНА: определение + «красное море
   какого цвета?» → урок «красное море синее» — связи нет,
   кандидат жив, факт мусорным путём не пишется.
4. КОНТРОЛЬ: классическая арка зоны (этап 237) — «акула дышит
   чем?» → урок → связь «дышит», знание, повтор вопросом.
5. КОНТРОЛЬ: вопросное слово в середине (этап 244) — связь
   «дышит» рождается, «органом» в знание не попадает.
6. КОНТРОЛЬ: форма НЕ последним словом — «москва в какой стране»
   → урок «москва в россии» — связь «в» рождается прежней дорогой
   (уточняющая форма — вопрос об отношении, не о свойстве).
7. КИРПИЧИКИ ЧИСТЫ: property_ask — предикат (последнее слово
   формы — да; косвенные формы и не-формы — нет; пустая фраза —
   нет; ничего не пишет); пол группы у головы урока — тот же
   предикат group_head этапа 262 (проверён своей проверкой).

Запуск: python tools/stage263_check.py (или из selfcheck).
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


def check_property_zone_clean() -> None:
    """1-2: свойственный вопрос — ни мусора, ни потерянного мнения."""
    state = _fresh()
    _say("красное море какое?", state)
    lesson = _say("красное море тёплое", state)
    expect("263-свойство: мусорная связь «море» не рождается",
           ("море",) not in state.relations.list_relations())
    expect("263-свойство: урок живёт кандидатом",
           "красное море тёплое" in state.relations.candidates())
    expect("263-свойство: факт мусорным путём не пишется",
           state.memory.get_fact("красное море тёплое") is None
           and state.memory.get_fact("красное тёплое") is None)
    # Оценочный урок на свойственном вопросе — дорога МНЕНИЯ,
    # не мусорной связи: ворота зоны больше не перехватывают.
    view = _fresh()
    _say("красное море какое?", view)
    reply = _say("красное море красивое", view)
    expect("263-свойство: мнение живёт (не мусорная связь)",
           "мнение" in reply.lower()
           and "красное море — красивое" in reply
           and ("море",) not in view.relations.list_relations())
    expect("263-свойство: факт мнением не пишется",
           view.memory.get_fact("красное море красивое") is None)


def check_known_group_zone() -> None:
    """3: известная группа у зоны защищена полом головы урока."""
    state = _fresh()
    _say("красное море это море", state)
    _say("красное море какого цвета?", state)
    lesson = _say("красное море синее", state)
    expect("263-группа у зоны: мусорная связь «море» не рождается",
           ("море",) not in state.relations.list_relations())
    expect("263-группа у зоны: урок живёт кандидатом",
           "красное море синее" in state.relations.candidates())
    expect("263-группа у зоны: факт мусорным путём не пишется",
           state.memory.get_fact("красное море синее") is None)


def check_classic_arcs_intact() -> None:
    """4-6: контроли — классические арки зоны прежние."""
    classic = _fresh()
    _say("акула дышит чем?", classic)
    _say("акула дышит жабрами", classic)
    expect("263-контроль 237: связь «дышит» рождается уроком зоны",
           ("дышит",) in classic.relations.list_relations()
           and classic.memory.get_fact("акула дышит жабрами") == "жабрами")
    again = _say("акула дышит чем?", classic)
    expect("263-контроль 237: повтор вопроса — знанием",
           "жабрами" in again)
    middle = _fresh()
    _say("кит дышит каким органом", middle)
    _say("кит дышит лёгкими", middle)
    expect("263-контроль 244: слово в середине — связь рождается",
           ("дышит",) in middle.relations.list_relations()
           and middle.memory.get_fact("кит дышит лёгкими") == "лёгкими")
    country = _fresh()
    _say("москва в какой стране", country)
    _say("москва в россии", country)
    expect("263-контроль: уточняющая форма — прежняя дорога",
           ("в",) in country.relations.list_relations()
           and country.memory.get_fact("москва в россии") == "россии")


def check_bricks_pure() -> None:
    """7: property_ask — предикат; чистота вызова."""
    from agi.core import questionspot

    expect("263-property_ask: слово формы последним — свойство",
           questionspot.property_ask(["красное", "море", "какое"]))
    expect("263-property_ask: форма в начале — уточнение, не свойство",
           not questionspot.property_ask(["какое", "красное", "море"]))
    expect("263-property_ask: косвенная форма с существительным — нет",
           not questionspot.property_ask(
               ["красное", "море", "какого", "цвета"]))
    expect("263-property_ask: «каким органом» — нет",
           not questionspot.property_ask(
               ["кит", "дышит", "каким", "органом"]))
    expect("263-property_ask: «в какой стране» — нет",
           not questionspot.property_ask(
               ["москва", "в", "какой", "стране"]))
    expect("263-property_ask: не форма — нет; пустая фраза — нет",
           not questionspot.property_ask(["акула", "дышит", "чем"])
           and not questionspot.property_ask([]))
    state = _fresh()
    before_facts = sorted(state.memory.items())
    before_candidates = list(state.relations.candidates())
    questionspot.property_ask(["красное", "море", "какое"])
    expect("263-property_ask: предикат ничего не пишет",
           sorted(state.memory.items()) == before_facts
           and list(state.relations.candidates()) == before_candidates)


def run_all() -> None:
    """Все проверки этапа 263 (живые обороты, ОЗУ-состояние)."""
    check_property_zone_clean()
    check_known_group_zone()
    check_classic_arcs_intact()
    check_bricks_pure()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    if FAIL:
        raise SystemExit(1)
    print("stage263_check: все проверки пройдены")
