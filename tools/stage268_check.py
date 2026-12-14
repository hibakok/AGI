# -*- coding: utf-8 -*-
"""Проверки этапа 268: множественная анафора «они».

Этап родила живая проба ДО кода (tools/probe268_before.py — разрыв:
«они» не разрешалось ВООБЩЕ, уроки о классе предметов умирали
запасным отказом и мнением с мусорным предметом, а фраза с «они»
грязнила нить фантомом «они»). Здесь проверяется ПОВЕДЕНИЕ ПОСЛЕ
правки (живые сценарии — AppState, настоящие обороты реплики через
checklib.repl_learn и repl.turn; тот же путь, что у пользователя).

Что проверяется (все — на живом обороте):

1. ПОЛНАЯ АРКА МНОЖЕСТВЕННОЙ РЕЧИ: «киты это звери» + «они живут
   в океане» + «дельфины живут в море» — связь «живут в» рождается,
   оба факта пишутся с НАСТОЯЩИМИ предметами, фантомного «они» нет;
2. ВОПРОС МЕСТОИМЕНИЕМ: «они живут где» — знанием; причина честно
   называет понимание («они» — это «дельфины»: предмет разговора —
   последний МНОЖЕСТВЕННЫЙ, как держит и разговор);
3. ВЗГЛЯД НАЗАД: «они» зовёт последний МНОЖЕСТВЕННЫЙ предмет нити,
   минуя единственные (кит… киты… акула — «они» это «киты»);
4. ФАНТОМ МЁРТВ: фраза с «они» не знакомит нить фантомом (предмет —
   «кит», не «они»; фактов о «они» нет);
5. МНЕНИЕ НЕ ГРЯЗНИТСЯ: «они дышат лёгкими» при множестве в нити —
   кандидат о настоящем предмете, НЕ мнение с мусорным «они дышат»;
6. ЧЕСТНОЕ МОЛЧАНИЕ: множественного в нити нет — фраза не меняется
   (запасной ответ, без факта, без падения) — прежнее поведение;
7. ЕДИНСТВЕННОЕ НЕ КРАДУТ: «она…» при старшем множественном в нити
   разрешается последним предметом (акула, не киты) — «они» не
   мешает единственному числу;
8. МОРФОЛОГИЯ ЧЕСТНА: plural_head — только окончания -ы/-и;
   двусмысленные -а/-я («пара», «море»/«моря») не угадываются вовсе;
9. НИТЬ ВИДИТ МНОЖЕСТВО: определение множеством знакомит предмет
   «киты»; разрешённая фраза держит предмет;
10. ПУТЬ КОНСОЛИ ЖИВ: тот же сценарий через repl.turn — те же факты
    и причина;
11. ПЕРЕЗАПУСК НАЧИНАЕТ НОВУЮ НИТЬ: и для множественного тоже;
12. ЭКВИВАЛЕНТНОСТЬ ПРЕЖНИХ ПУТЕЙ: анафора единственного числа
    (этап 258) и настоящее мнение живут как до этапа.

Запуск: python tools/stage268_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, isolated_data_dir, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живая реплика: ответ текстом (плоские строки для поиска)."""
    return flat(repl_learn(phrase, state)[0])


def check_full_arc() -> None:
    """1-2: полная арка живой речи множеством + вопрос местоимением."""
    state = _fresh()
    _say("киты это звери", state)
    _say("они живут в океане", state)
    pair = _say("дельфины живут в море", state)
    expect("268-арка: пара рождает связь (урок «они» услышан)",
           "связь" in pair.lower())
    expect("268-арка: связь «живут в» выучена",
           ("живут", "в") in state.relations.list_relations())
    expect("268-арка: факт написан о настоящем множественном предмете",
           state.memory.get_fact("киты живут в океане") == "океане")
    expect("268-арка: фантомного «они» в памяти нет",
           state.memory.get_fact("они живут в океане") is None)
    # «они» зовёт последний МНОЖЕСТВЕННЫЙ предмет нити — после пары
    # это «дельфины» (как держит и разговор: предмет — тот, о ком
    # говорили последними).
    answer, reason, _confidence = repl_learn("они живут где", state)
    expect("268-вопрос: местоимением — знанием",
           "«море»" in flat(answer))
    expect("268-вопрос: причина честно называет понимание местоимения",
           "«они» — это «дельфины»" in reason)
    expect("268-вопрос: причина — знание связей",
           reason.startswith("связь"))


def check_look_back() -> None:
    """3: «они» зовёт последний МНОЖЕСТВЕННЫЙ предмет, минуя единственные."""
    from agi.core import anaphora

    state = _fresh()
    _say("кит это зверь", state)
    _say("киты это звери", state)
    _say("акула это рыба", state)
    expect("268-назад: нить держит все три предмета",
           state.thread.last() == "акула")
    expect("268-назад: последний множественный — «киты»",
           state.thread.plural_last() == "киты")
    resolved = anaphora.resolve("они дышат жабрами", state)
    expect("268-назад: «они» разрешается «киты», не «акула»",
           resolved is not None and resolved[0] == "киты дышат жабрами"
           and resolved[1] == "они" and resolved[2] == "киты")


def check_phantom_dead() -> None:
    """4-5: фантом нити умер; мнение не грязнится мусорным предметом."""
    state = _fresh()
    _say("кит это зверь", state)
    _say("они живут в океане", state)
    # Этап 273 (намеренная смена контракта, прецеденты: 263→264
    # и обновление 272 этапом 273): «они» после класса «зверь»
    # разрешается КЛАССОМ — класс предметом НИТИ не живёт (предмет
    # разговора — «кит», кто представил класс; «а он …» находит
    # кита). Суть фантома мертва по-прежнему: местоимение
    # не пишется в нить, нить держит НАСТОЯЩЕЕ слово.
    expect("268-фантом: нить держит предмет, не «они»",
           state.thread.last() == "кит" and "они" not in state.thread._items)
    expect("268-фантом: фантомного факта о «они» нет",
           state.memory.get_fact("они живут в океане") is None)
    expect("268-фантом: выдуманного «кит живут» тоже нет",
           state.memory.get_fact("кит живут в океане") is None)
    # Мнение не грязнится: при множестве в нити урок местоимением —
    # кандидат о настоящем предмете, не мнение «они дышат».
    opinion_state = _fresh()
    _say("киты это звери", opinion_state)
    heard = _say("они дышат лёгкими", opinion_state)
    expect("268-мнение: урок «они» — не мнение",
           "мнение" not in heard.lower())
    expect("268-мнение: мусорного мнения о «они дышат» нет",
           opinion_state.views.items("они дышат") == [])
    expect("268-мнение: кандидат о настоящем предмете жив",
           "киты дышат лёгкими"
           in [c for c in opinion_state.relations.candidates()])


def check_honest_silence() -> None:
    """6: множественного в нити нет — прежнее поведение, без падения."""
    state = _fresh()
    solo = _say("они живут в океане", state)
    expect("268-молчание: без множества в нити — запасной ответ",
           "ранней стадии" in solo
           and state.memory.get_fact("они живут в океане") is None)
    expect("268-молчание: нить не запятнана «они»",
           state.thread.last() is None)


def check_singular_untouched() -> None:
    """7: единственное число не крадётся старшим множественным."""
    state = _fresh()
    _say("киты это звери", state)
    _say("акула это рыба", state)
    resolved = state.thread.last() == "акула"
    expect("268-единственное: нить на последнем предмете",
           resolved)
    _say("она дышит жабрами", state)
    expect("268-единственное: «она» — прежний путь последнего предмета",
           "акула дышит жабрами" in state.relations.candidates())
    expect("268-единственное: множественное не вкралось в кандидата",
           all("киты" not in c for c in state.relations.candidates()))


def check_morphology() -> None:
    """8: морфология множественности честна (единичные кирпичики)."""
    from agi.core import anaphora

    expect("268-морфология: «киты» — множественное",
           anaphora.plural_head("киты"))
    expect("268-морфология: «кит» — единственное",
           not anaphora.plural_head("кит"))
    expect("268-морфология: «мамы» — множественное",
           anaphora.plural_head("мамы"))
    expect("268-морфология: «море» — единственное",
           not anaphora.plural_head("море"))
    expect("268-морфология: двусмысленное -а не угадывается («пара»)",
           not anaphora.plural_head("пара"))
    expect("268-морфология: двусмысленное -я не угадывается («моря»)",
           not anaphora.plural_head("моря"))
    expect("268-морфология: группа смотрит последнее слово («северные киты»)",
           anaphora.plural_head("северные киты"))
    expect("268-морфология: группа смотрит последнее слово («северное море»)",
           not anaphora.plural_head("северное море"))
    expect("268-морфология: пустой предмет — не множественное",
           not anaphora.plural_head(""))


def check_thread_bricks() -> None:
    """9: нить видит множество; разрешённая фраза держит предмет."""
    state = _fresh()
    _say("киты это звери", state)
    expect("268-нить: определение множеством знакомит «киты»",
           state.thread.last() == "киты")
    _say("они живут в океане", state)
    expect("268-нить: разрешённая фраза держит множественный предмет",
           state.thread.last() == "киты")
    expect("268-нить: повтор подряд не вытесняет сам себя",
           state.thread.last() == "киты")
    thread = type(state.thread)(limit=3)
    for word in ("кит", "киты", "акула", "киты"):
        thread.note(word)
    expect("268-нить: plural_last видит сквозь потолок и назад",
           thread.plural_last() == "киты")


def check_console_path() -> None:
    """10: путь консоли (repl.turn) — те же факты и причина."""
    from agi.console import repl

    state = _fresh()
    repl.turn("киты это звери", state)
    repl.turn("они живут в океане", state)
    repl.turn("дельфины живут в море", state)
    reply = repl.turn("они живут где", state)
    expect("268-консоль: живой оборот отвечает знанием",
           "«море»" in flat(reply))
    expect("268-консоль: причина честна и в живом обороте",
           "«они» — это «дельфины»" in (state.last_reason or ""))


def check_restart() -> None:
    """11: перезапуск начинает новую нить — и для множественного тоже."""
    import shutil

    from agi.core.state import AppState

    folder = isolated_data_dir()
    try:
        first = AppState()
        repl_learn("киты это звери", first)
        repl_learn("они живут в океане", first)
        repl_learn("дельфины живут в море", first)
        expect("268-файл: знание о множестве написано при жизни",
               first.memory.get_fact("киты живут в океане") == "океане")
        second = AppState()
        expect("268-перезапуск: знание пережило рестарт",
               second.memory.get_fact("киты живут в океане") == "океане")
        # Нить — встреча: после рестарта «они» не разрешается.
        answer, _reason, _confidence = repl_learn("они живут где", second)
        expect("268-перезапуск: новая нить пуста — честное молчание",
               "«океане»" not in flat(answer))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_equivalence() -> None:
    """12: прежние пути — теми же текстами (этапы 258 и 112)."""
    state = _fresh()
    first = _say("акула дышит жабрами", state)
    expect("268-эквивалентность: первая фраза без пары — кандидат",
           "акула дышит жабрами" in state.relations.candidates())
    lesson = _say("кит это зверь", state)
    plural_free = _say("он дышит лёгкими", state)
    expect("268-эквивалентность: единственная анафора этапа 258 жива",
           "связь" in plural_free.lower())
    view = _say("кофе вкусный", state)
    expect("268-эквивалентность: мнение живо (этап 112)",
           "мнение" in view.lower() and bool(state.views.items("кофе")))
    expect("268-эквивалентность: мнений о «они»-предметах нет",
           state.views.items("они") == []
           and state.views.items("они дышат") == [])


def run_all() -> None:
    """Все проверки этапа 268 (живые обороты, ОЗУ-состояние)."""
    check_full_arc()
    check_look_back()
    check_phantom_dead()
    check_honest_silence()
    check_singular_untouched()
    check_morphology()
    check_thread_bricks()
    check_console_path()
    check_restart()
    check_equivalence()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    if FAIL:
        raise SystemExit(1)
    print("stage268_check: все проверки пройдены")
