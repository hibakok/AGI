# -*- coding: utf-8 -*-
"""Проверки этапа 272: «они»-класс — разрешение местоимения классом.

Этап родила живая проба ДО кода (tools/probe272_before.py — честный
остаток № 1 ревизии 71 «Критического разбора»: «они» после «кит это
зверь» не разрешалось вовсе — множественного предмета в нити нет,
фраза «они живут в океане» жила фантомным кандидатом «они живут
в океане» и при нахождении пары писала бы факт с субъектом «они» —
мусор в память; требование 2/3 цели: живая речь учит класс
множественным местоимением без всяких команд). Здесь проверяется
ПОВЕДЕНИЕ ПОСЛЕ правки (живые сценарии — AppState, настоящие обороты
реплики через checklib.repl_learn; тот же путь, что у пользователя).

Что проверяется (все — на живом обороте):

1. РАЗРЕШЕНИЕ КЛАССОМ: «кит это зверь» → «они живут в океане» —
   «они» понимается классом «зверь» (фраза живёт кандидатом
   «зверь живут в океане», нить видит «зверь», фантома «они» нет);
2. ПАРА ЖИВА: «кроты живут в норах» после урока «они» — связь
   «живут в» рождается, ОБА факта пишутся настоящими предметами,
   фантомного факта «они живут в океане» нет;
3. ПОРЯДОК ЧЕСТНОСТИ: множественный предмет нити главнее класса
   («киты это звери. акула это рыба. они дышат» — «они» это
   «киты», не класс «зверь» акул);
4. КЛАСС — ТОЛЬКО ОДНО СЛОВО: «кит это млекопитающее животное» —
   многословное значение классом не зовётся, «они» честно молчит;
5. КЛАСС — НЕ ВОПРОС: «кит это кто» — маркер вопроса классом
   не бывает, «они» молчит;
6. НЕТ КЛАССА — МОЛЧАНИЕ: предмет нити без определения («акула
   дышит жабрами» → «они живут в океане») — прежнее честное
   молчание, фантом не рождается;
7. МОRFOЛОГИЯ МЯГКОГО ЗНАКА: «зверь»/«звери»/«зверем» — одна
   корзина «звер» (беглое чередование основы); «весь»/«вес» —
   ЧУЖИЕ (основа после отреза короче порога); «конь»/«кони» —
   честная граница (основа «кон» — 3 буквы, не сводится);
8. КЛАССИКА НЕ ТРОНУТА: единственная анафора 258 и множественная
   268 живы (их проверки — свои файлы; здесь — живой контроль
   обоих путей одной репликой).

Запуск: python tools/stage272_check.py (или из selfcheck).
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


def check_class_resolution() -> None:
    """1-2: «они» разрешается классом; пара пишет настоящие предметы."""
    state = _fresh()
    _say("кит это зверь", state)
    lesson = _say("они живут в океане", state)
    # фраза после разрешения — кандидат о КЛАССЕ, не о «они»;
    # ЭТАП 273 (намеренная смена контракта, прецедент 263→264):
    # класс предметом НИТИ не живёт — предмет разговора остался «кит»
    # (кто представил класс; «а он …» находит кита), а урок о классе
    # живёт кандидатом «зверь живут в океане» как раньше. Фантома
    # «они» в нити нет по-прежнему.
    expect("272-класс: нить без фантома «они», предмет — кит",
           "они" not in state.thread._items
           and state.thread.last() == "кит",
           repr(state.thread._items))
    expect("272-класс: фантомного факта «они» нет",
           state.memory.get_fact("они живут в океане") is None)
    expect("272-класс: кандидат урока — о классе",
           "зверь живут в океане" in state.relations.candidates(),
           str(state.relations.candidates())[:90])
    # пара: вторая фраза рождает связь, оба факта — настоящие предметы
    pair = _say("кроты живут в норах", state)
    expect("272-класс: пара рождает связь «живут в»",
           ("живут", "в") in state.relations.list_relations()
           and "связь" in pair.lower(),
           pair[:90])
    expect("272-класс: факт урока о классе, не о «они»",
           state.memory.get_fact("зверь живут в океане") == "океане"
           and state.memory.get_fact("они живут в океане") is None,
           str(state.memory.items())[:120])


def check_plural_first() -> None:
    """3: множественный предмет нити главнее класса."""
    state = _fresh()
    _say("киты это звери", state)
    _say("акула это рыба", state)
    reply = _say("они дышат жабрами", state)
    # «они» = «киты» (последний множественный), не «рыба» (класс
    # последнего единственного) — порядок честности этапа
    expect("272-порядок: множественный главнее класса",
           state.thread.last() == "киты"
           and "рыб" not in reply.lower(),
           repr(state.thread._items))


def check_class_boundaries() -> None:
    """4-6: класс — одно слово, не маркер; нет класса — молчание."""
    from agi.core import anaphora

    state = _fresh()
    _say("кит это млекопитающее животное", state)
    _say("они живут в океане", state)
    expect("272-граница: многословный класс молчит",
           "млекопитающее живут в океане"
           not in state.relations.candidates()
           and state.thread.last() != "млекопитающее животное",
           repr(state.thread._items))

    question_state = _fresh()
    question_state.thread.note("кит")
    question_state.memory.set_fact("кит это кто", "кто", "из разговора")
    resolved = anaphora.resolve("они живут в океане", question_state)
    expect("272-граница: маркер вопроса классом не бывает",
           resolved is None)

    solo_state = _fresh()
    _say("акула дышит жабрами", solo_state)
    solo = _say("они живут в океане", solo_state)
    expect("272-граница: нет класса — честное молчание",
           "ранней стадии" in solo
           and solo_state.memory.get_fact("они живут в океане") is None
           and solo_state.thread.last() != "они",
           repr(solo_state.thread._items))


def check_soft_morphology() -> None:
    """7: мягкий знак — беглое чередование основы в корзине."""
    from agi.core import morph

    expect("272-морфология: «зверь»/«звери» — одна корзина «звер»",
           morph.brief_basket("зверь") == "звер"
           and morph.brief_basket("звери") == "звер"
           and morph.brief_basket("зверем") == "звер")
    expect("272-морфология: «гость»/«гости» — одна корзина «гост»",
           morph.brief_basket("гость") == "гост"
           and morph.brief_basket("гости") == "гост")
    expect("272-морфология: «весь»/«вес» — чужие (мера 267 жива)",
           morph.brief_basket("весь") != morph.brief_basket("вес"))
    expect("272-морфология: «конь»/«кони» — честная граница",
           morph.brief_basket("конь") != morph.brief_basket("кони"))
    expect("272-морфология: без «ь» корзины прежние",
           morph.brief_basket("кит") == "кит"
           and morph.brief_basket("оса") == "~ос")


def check_classics_alive() -> None:
    """8: единственная и множественная анафора живут."""
    state = _fresh()
    _say("акула дышит жабрами", state)
    _say("кит это зверь", state)
    lesson = _say("он дышит лёгкими", state)
    answer = _say("он дышит чем", state)
    expect("272-классика 258: «он» — знание о ките",
           "лёгкими" in answer and "связь" in lesson.lower(),
           answer[:80])

    plural_state = _fresh()
    _say("киты это звери", plural_state)
    _say("они живут в океане", plural_state)
    _say("дельфины живут в море", plural_state)
    plural_answer = _say("они живут где", plural_state)
    expect("272-классика 268: «они» множественным — знание",
           "море" in plural_answer
           and plural_state.thread.last() == "дельфины",
           plural_answer[:80])


def run_all() -> None:
    """Все проверки этапа 272 (вызывается selfcheck через stages)."""
    check_class_resolution()
    check_plural_first()
    check_class_boundaries()
    check_soft_morphology()
    check_classics_alive()


if __name__ == "__main__":
    run_all()
