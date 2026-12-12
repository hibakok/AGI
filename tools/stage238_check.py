# -*- coding: utf-8 -*-
"""Проверки этапа 238 (мнение не глушит урок ждущей зоны).

Ревизия 42 «Критического разбора» (по коду и живой пробе ДО правки —
расширенная проба этапа 237 в живой программе): словарь оценок
перехватывал УРОК мнением. Живая проба ДО правки: «кит дышит чем»
→ зона (программа зовёт «скажите правильный ответ — выучу») →
урок «кит дышит лёгкими» → «Услышал ваше мнение: «кит дышит —
лёгкими»» — корень «лёгк» оценочного «лёгкий» перехватывал фразу
мнением РАНЬШЕ выслушивания связей, зона не закрывалась, повтор
вопроса не получал знания («слон дышит хоботом» тем же диалогом
учился честно — хвост без оценочного корня). Прямое попрание
требований 2/3 цели: программа сама звала ответ, а услышанный
ответ становился мнением. Закрыто воротами в stated.reply: фраза,
отвечающая ждущей зоне (zonelesson.waiting), идёт уроком МИМО
мнения и догадки ролей — программа звала ответ, отвечающая фраза
есть урок, а не оценка.

Что проверяется (живыми пробами по коду):

1. ГЛАВНЫЙ ПУТЬ: вопрос («кит дышит чем») → урок с оценочным
   хвостом («кит дышит лёгкими») — УРОК, не мнение: знание
   «из разговора», зона закрыта, повтор вопроса — знанием;
2. МНЕНИЕ ЖИВО БЕЗ ЗОНЫ: «кофе вкусный» без ждущего вопроса —
   по-прежнему мнение (репутация мнений не тронута);
3. ЧУЖАЯ ГОЛОВА: мнение с чужой головой при живой зоне —
   мнение (зона ждёт своего вопроса);
4. ИЗВЕСТНАЯ СВЯЗЬ — ПУТЬ ПРЕЖНИЙ: связь выучена (повтор
   структуры), урок с оценочным хвостом пишется известной
   дорогой relationlisten, не мнением и не уроком зоны;
5. ПРЕДИКАТ ЧИСТ: waiting ничего не пишет (память не растёт,
   склад связей не тронут);
6. ЖИВАЯ ПРОГРАММА: настоящий запуск — вопрос, урок с «лёгкими»,
   повтор: знание, не мнение; «статус» жив.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, flat, run_program  # noqa: E402


def _fresh():
    """Состояние с одной ждущей зоной вопроса (живой оборот)."""
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl.turn("кит дышит чем", state)
    return state


def check_main_path() -> None:
    """Главный путь: урок с оценочным хвостом — урок, не мнение."""
    from agi.console import repl

    state = _fresh()
    lesson = repl.turn("кит дышит лёгкими", state)
    expect("238: урок с оценочным хвостом — УРОК, не мнение",
           "«кит» — дышит — «лёгкими»" in lesson
           and "мнение" not in lesson
           and "урок для вашего вопроса" in lesson,
           lesson[:160])
    zones = [item[0] for item in state.gaps.items()]
    expect("238: зона закрыта уроком с оценочным хвостом",
           "кит дышит чем" not in zones, str(zones[:4]))
    again = repl.turn("кит дышит чем", state)
    expect("238: повтор вопроса — ЗНАНИЕМ (ДО правки: зона жила)",
           "«кит» — дышит — «лёгкими»" in again
           and "из разговора" in again,
           again[:140])


def check_opinion_alive() -> None:
    """Мнение живо без ждущей зоны — репутация не тронута."""
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    answer = repl.turn("кофе вкусный", state)
    expect("238: мнение без зоны — по-прежнему мнение",
           "мнение" in answer.lower() or "ваше" in answer,
           answer[:140])
    with_zone = _fresh()
    stranger = repl.turn("кофе вкусный", with_zone)
    expect("238: чужая голова при живой зоне — мнение",
           "мнение" in stranger.lower() or "ваше" in stranger,
           stranger[:140])


def check_known_relation_path() -> None:
    """Известная связь — прежний путь, не мнение и не урок зоны."""
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    for phrase in ("акула дышит жабрами", "тритон дышит кожей"):
        repl.turn(phrase, state)               # связь «дышит» рождена
    repl.turn("окунь дышит чем", state)        # зона своей рыбы
    lesson = repl.turn("окунь дышит лёгкими", state)
    expect("238: известная связь + оценочный хвост — путь прежний",
           "«окунь» — дышит — «лёгкими»" in lesson
           and "мнение" not in lesson
           and "урок для вашего вопроса" not in lesson,
           lesson[:140])


def check_predicate_pure() -> None:
    """Предикат waiting чист: ничего не пишет."""
    from agi.console import repl
    from agi.core import zonelesson

    state = _fresh()
    before_memory = state.memory.version
    before_relations = state.relations.count_relations()
    before_candidates = state.relations.count_candidates()
    for phrase in ("кит дышит лёгкими", "кофе вкусный",
                   "кит дышит", "а что дышит жабрами"):
        zonelesson.waiting(phrase, state)
    expect("238: предикат чист — память и склад не тронуты",
           state.memory.version == before_memory
           and state.relations.count_relations() == before_relations
           and state.relations.count_candidates() == before_candidates,
           "версия {}/связи {}/кандидаты {}"
           .format(state.memory.version,
                   state.relations.count_relations(),
                   state.relations.count_candidates()))
    expect("238: предикат видит ждущий урок",
           zonelesson.waiting("кит дышит лёгкими", state) is True,
           "False")
    expect("238: предикат честен к чужим фразам",
           zonelesson.waiting("кофе вкусный", state) is False,
           "True")


def check_live() -> None:
    """Живая программа: урок с оценочным хвостом — знание."""
    import os
    import shutil

    from checklib import isolated_data_dir

    saved = os.environ.get("AGI_DATA")
    folder = isolated_data_dir()
    try:
        result = run_program(
            "кит дышит чем\n"
            "кит дышит лёгкими\n"
            "кит дышит чем\n"
            "статус\n"
            "выход\n")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
    text = flat(result.stdout)
    expect("238: живой запуск — урок признан (не мнение)",
           "«кит» — дышит — «лёгкими»" in text
           and "Услышал ваше мнение" not in text,
           text[:220])
    expect("238: живой запуск — повтор вопроса отвечает знанием",
           text.count("«кит» — дышит — «лёгкими»") >= 2,
           text[-300:])
    expect("238: живой запуск — статус жив (падения нет)",
           "Состояние:" in text, text[-200:])


CHECKS = (
    check_main_path,
    check_opinion_alive,
    check_known_relation_path,
    check_predicate_pure,
    check_live,
)


def run_all() -> None:
    """Все проверки этапа 238 (запускается из selfcheck)."""
    for check in CHECKS:
        check()
