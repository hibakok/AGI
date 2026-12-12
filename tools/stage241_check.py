#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 241: урок зоны обратного порядка вопроса.

Ревизия 45 «Критического разбора» (по коду и живым пробам ДО
правок — сначала по плану столпа, потом по находке): план Шага 3
«окно прогноза шире индекса продолжений» был измерен экспериментом
(tools/probe241_jump.py, tools/exp241_measures.py) и ЧЕСТНО
ОТВЕРГНУТ: наивный прыжок слиянием ВРЕДИТ мере (47.1% → 35.4%
на 40 темах: чужие продолжения топят прямые), прыжок-после
и дозаполнение не срабатывают (прямой пул ≥ TOP у 94–99.5%
реплик), встречи-развязка не имеет равных счётов — счёт скрытого
слоя уже ранжирует точнее (топ-2 у прямых продолжений —
честные попадания). Мера прогноза в живом обороте не улучшается
расширением окна — материал прямого индекса почти всегда полон.
Разрыв найден пробой ЖИВОГО диалога (главный сценарий, свежая
память, С НУЛЯ — урок методики ревизии 42): контур обучения рвётся
на вопросе ОБРАТНОГО порядка — «чем дышит кит» (вопросное слово
в начале):

1. _zone_head зоны разбирал ТОЛЬКО хвостовой порядок (слово
   в конце): зона «чем дышит кит» ждала, урок «кит дышит
   лёгкими» падал в МНЕНИЕ («Услышал ваше мнение» — корень
   «лёгк»), зона не закрывалась, повтор вопроса — отказ;
2. relquestion.question_reply для «чем»-семейства не имел роли
   (ROLE_WORDS: формы «кто» были, форм «что» — нет): даже
   выученное знание оставалось вопросу недостижимым.

Закрыто двумя правками одного этапа: (1) _zone_head понимает
ОБА порядка (вопросное слово в конце или в начале), _matches_head
пробует прямую и реверснутую голову, heard кладёт субъект и связь
на места живой речи (_zone_order); (2) ROLE_WORDS получил
«что»-семейство форм («чего», «чему», «чем», «чём») — роль «что»,
как «кем» всегда был ролью «кто».

Что проверяется (живыми пробами, ДО/ПОСЛЕ по коду):

1. ГЛАВНЫЙ ЦИКЛ (обратный порядок): вопрос «чем дышит кит» →
   зона → урок «кит дышит лёгкими» — УРОК, не мнение; знание
   «из разговора»; повтор вопроса — ЗНАНИЕМ;
2. ПОВТОР В ОБОИХ ПОРЯДКАХ: «чем дышит кит» и «кит дышит чем»
   отвечаются знанием (язык двупоряден — прецедент tailask);
3. ПРЯМОЙ ПОРЯДОК НЕ СЛОМАН: «акула дышит чем» → урок «акула
   дышит жабрами» — прежний путь этапа 237 до буквы;
4. РОЛЬ «ЧТО» У «ЧЕМ»-СЕМЕЙСТВА: relquestion отвечает на
   «чем дышит акула» после урока; хвостовая ветвь tailask за
   чужой порядок по-прежнему молчит (ветвь честна своей дороге);
5. ВЫДУМКИ НЕТ: зона «чем дышит кит» + урок с ЧУЖОЙ головой
   («тюлень лежит на льду») — не урок (мнение/покой, зона живёт);
6. ЗОНА-НЕ-ВОПРОС: высказывание без вопросного слова зоной
   урока не ждёт (голова без вопросного — не зона);
7. ЧИСТОТА ПРЕДИКАТА: waiting не пишет память (проверка
   stage238 жива — репутация прежних этапов не тронута);
8. ЖИВАЯ ПРОГРАММА: настоящий запуск (run_program) — вопрос,
   урок, повтор: знание; «статус» жив.
"""
from __future__ import annotations

from checklib import expect, run_program  # noqa: E402


def _fed():
    """Состояние живого диалога с зоной обратного порядка (с нуля)."""
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl.turn("дельфин плавает в море", state)
    repl.turn("кит плавает в море", state)
    reply = repl.turn("чем дышит кит", state)
    return state, reply


def check_main_cycle() -> None:
    """Обратный порядок: урок — УРОК, не мнение; повтор — знанием."""
    from agi.console import repl

    state, _reply = _fed()
    lesson = repl.turn("кит дышит лёгкими", state)
    expect("241: урок обратного порядка — УРОК, не мнение",
           "Услышал и запомнил урок" in lesson
           and "«кит» — дышит — «лёгкими»" in lesson,
           lesson[:160])
    repeat = repl.turn("чем дышит кит", state)
    expect("241: повтор обратного вопроса — ЗНАНИЕМ",
           "«кит» — дышит — «лёгкими»" in repeat
           and "из разговора" in repeat,
           repeat[:100])
    straight = repl.turn("кит дышит чем", state)
    expect("241: повтор прямого порядка — тоже знанием",
           "«кит» — дышит — «лёгкими»" in straight,
           straight[:100])


def check_direct_order_alive() -> None:
    """Прямой порядок (этап 237) не сломан: прежний путь до буквы."""
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl.turn("акула дышит чем", state)
    lesson = repl.turn("акула дышит жабрами", state)
    expect("241: прямой порядок — урок как раньше (этап 237 жив)",
           "Услышал и запомнил урок" in lesson
           and "«акула» — дышит — «жабрами»" in lesson,
           lesson[:120])
    repeat = repl.turn("акула дышит чем", state)
    expect("241: прямой порядок — повтор знанием",
           "«акула» — дышит — «жабрами»" in repeat,
           repeat[:100])


def check_role_what_forms() -> None:
    """Роль «что» у «чем»-семейства: relquestion отвечает, tailask молчит."""
    from agi.console import repl
    from agi.core import relquestion, roleparse, tailask

    state, _reply = _fed()
    repl.turn("кит дышит лёгкими", state)
    expect("241: «чем» — форма «что»-семейства (WHAT_FORMS)",
           "чем" in roleparse.WHAT_FORMS
           and "чему" in roleparse.WHAT_FORMS
           and "чего" in roleparse.WHAT_FORMS
           and "что" in roleparse.WHAT_FORMS,
           str(roleparse.WHAT_FORMS))
    expect("241: роль «что» не задаётся (понимание не тронуто)",
           roleparse.role_word("чем") is None
           and roleparse.role_word("что") is None,
           "чем=" + str(roleparse.role_word("чем")))
    answer = relquestion.question_reply("чем дышит кит", state)
    expect("241: relquestion отвечает на обратный вопрос знанием",
           answer is not None
           and "«кит» — дышит — «лёгкими»" in answer[0],
           str(answer)[:100])
    expect("241: хвостовая ветвь за чужой порядок молчит",
           tailask.tail_question("чем дышит кит", state) is None,
           "not None")


def check_no_invention() -> None:
    """Выдумки нет: чужая голова урока — не урок, зона живёт."""
    from agi.console import repl

    state, _reply = _fed()
    other = repl.turn("тюлень лежит на льду", state)
    expect("241: чужая голова — не урок (зона не закрыта чужим)",
           "Услышал и запомнил урок" not in other,
           other[:100])
    still = repl.turn("чем дышит кит", state)
    expect("241: зона жива после чужой фразы (не закрыта)",
           "«кит» — дышит — «лёгкими»" not in still
           or "из разговора" not in still,
           still[:100])


def check_zone_not_statement() -> None:
    """Высказывание без вопросного слова зоной урока не ждёт."""
    from agi.core import zonelesson
    from agi.core.state import AppState

    state = AppState(ram=True)
    head = zonelesson._zone_head("кит дышит быстро")
    expect("241: высказывание (без вопросного) — не зона",
           head is None, str(head))
    head = zonelesson._zone_head("чем дышит кит")
    expect("241: обратный порядок — голова без вопросного",
           head == ["дышит", "кит"], str(head))
    order = zonelesson._zone_order("чем дышит кит")
    expect("241: порядок зоны назван — обратный",
           order == zonelesson.REVERSE, order)
    order = zonelesson._zone_order("кит дышит чем")
    expect("241: порядок зоны назван — хвостовой",
           order == zonelesson.FORWARD, order)


def check_predicate_pure() -> None:
    """waiting не пишет память (репутация stage238 жива)."""
    from agi.core import zonelesson

    state, _reply = _fed()
    before_memory = state.memory.version
    before_relations = state.relations.count_relations()
    before_candidates = state.relations.count_candidates()
    before_gaps = len(state.gaps.items())
    for phrase in ("кит дышит лёгкими", "тюлень лежит на льду",
                   "кит дышит", "а чем дышит кит"):
        zonelesson.waiting(phrase, state)
    expect("241: предикат чист — память, склад и зоны не тронуты",
           state.memory.version == before_memory
           and state.relations.count_relations() == before_relations
           and state.relations.count_candidates() == before_candidates
           and len(state.gaps.items()) == before_gaps,
           "версия {}/связи {}/кандидаты {}/зоны {}"
           .format(state.memory.version,
                   state.relations.count_relations(),
                   state.relations.count_candidates(),
                   len(state.gaps.items())))
    expect("241: предикат видит урок обратной зоны",
           zonelesson.waiting("кит дышит лёгкими", state) is True,
           "False")
    expect("241: предикат честен к чужим фразам",
           zonelesson.waiting("тюлень лежит на льду", state) is False,
           "True")


def check_live() -> None:
    """Живая программа: вопрос, урок, повтор — знание; статус жив.

    Изолированная папка данных (AGI_DATA) — прецедент stage238:
    живой запуск не трогает данные пользователя и не зависит
    от прошлых прогонов.
    """
    import os
    import shutil

    from checklib import flat, isolated_data_dir

    saved = os.environ.get("AGI_DATA")
    folder = isolated_data_dir()
    try:
        script = "\n".join(
            ["чем дышит кит", "кит дышит лёгкими", "чем дышит кит",
             "кит дышит чем", "статус", "выход"]) + "\n"
        done = run_program(script)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
    text = flat(done.stdout or "")
    expect("241: живой запуск — урок обратного порядка усвоен",
           "Услышал и запомнил урок" in text
           and text.count("«кит» — дышит — «лёгкими»") >= 3,
           text[:300])
    expect("241: живой запуск — повтор в обоих порядках знанием",
           "«кит» — дышит — «лёгкими» (из разговора)" in text,
           text[:300])
    expect("241: живой запуск — статус жив (падения нет)",
           "Состояние:" in text, text[-200:])


def run_all() -> None:
    """Все проверки этапа 241 (запускается из selfcheck)."""
    check_main_cycle()
    check_direct_order_alive()
    check_role_what_forms()
    check_no_invention()
    check_zone_not_statement()
    check_predicate_pure()
    check_live()


if __name__ == "__main__":
    run_all()
    print("Этап 241: все проверки пройдены.")
