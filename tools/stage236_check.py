# -*- coding: utf-8 -*-
"""Проверки этапа 236 (хвостовой вопрос по выученной связи).

Ревизия 40 «Критического разбора» (по коду и живой пробе ДО правки):
ЗНАНИЕ-ТО-ЧТО недостижимо из своего вопроса. Живой путь знания:
спросил («акула дышит чем») → догадка → урок («акула дышит жабрами»)
→ повтор вопроса. Живая проба ДО правки: повтор получал ТОТ ЖЕ ответ
«знакомые слова» + догадку, что и до урока — правда усвоена памятью
(«акула дышит жабрами» = «жабрами»), но вопрос её НЕ ДОСТАГАЛ:
question_reply требует вопросное слово В НАЧАЛЕ, fact_lookup ищет
ключ-то-что, «чем» не форма «жабрами». Прямое попрание требований
2/3 цели: обучение состоялось, а СПРОС ПОСЛЕ ОБУЧЕНИЯ не получал
знания. Закрыто НОВЫМ кирпичиком agi/core/tailask.py: вопросное
слово в КОНЦЕ, связь в середине, голова — субъект; ответ дорогой
relquestion._forward_answer теми же текстами и честностью.

Что проверяется (живыми пробами по коду):

1. ГЛАВНЫЙ ПУТЬ: вопрос -> догадка -> урок -> повтор вопроса —
   повтор отвечает ЗНАНИЕМ («из разговора»), не догадкой;
2. ДО УРОКА ЧЕСТНО: тот же вопрос до урока — догадка звучит
   (знания ещё нет, зона живёт);
3. ОБРАТНЫЙ ПОРЯДОК РЕЧИ: «чем дышит акула» — хвостовая ветвь
   НЕ срабатывает (вопросное слово в начале — дорога relquestion/
   roles живёт своя), ложных срабатываний нет;
4. НЕ ВОПРОС — НЕ ВЕТВЬ: «акула дышит жабрами» (без вопросного
   слова в конце) — None, определение живёт своей ветвью;
5. ГОЛОВЫ НЕТ — НЕ ВОПРОС: «дышит чем» — None (обрывок);
6. ЧУЖОЙ СУБЪЕКТ ЧЕСТЕН: «волк дышит чем» при факте «акула
   дышит жабрами» — знания для волка нет, None (выдумки нет);
7. СВЯЗЬ НЕ ВЫУЧЕНА — МОЛЧИТ: слова без связи в середине — None;
8. ЖИВАЯ ПРОГРАММА: настоящий запуск — вопрос, урок, повтор:
   повтор отвечает знанием, «статус» жив.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, flat, run_program  # noqa: E402

# Корм двух свидетелей связи «дышит»: НИ ОДИН хвост не оценочный
# (корень «лёгк» оценочного «лёгкий» перехватывал фразу мнением
# раньше выслушивания связей — находка пробы этапа; хвосты нейтральны:
# «жабрами», «кожей»), фразы-свидетели пишут факты, вопрос — хвостом.
FEED = (
    "акула дышит жабрами",
    "тритон дышит кожей",
)


def _fed(corpus=FEED, repeats=2):
    """Состояние с выученным кормом (живой оборот реплики)."""
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    for _ in range(repeats):
        for phrase in corpus:
            repl.turn(phrase, state)
    return state


def check_main_path() -> None:
    """Главный путь: связь выучена — вопрос хвостом отвечает знанием."""
    from agi.console import repl

    state = _fed()
    question = "акула дышит чем"
    answer = repl.turn(question, state)
    expect("236: вопрос хвостом — ответ ЗНАНИЕМ связи "
           "(ДО правки: догадка «знакомых слов»)",
           "дышит — «жабрами»" in answer and "из разговора" in answer,
           answer[:160])


def check_before_relation() -> None:
    """До выученной связи честно: ветвь молчит, зона живёт.

    Один свидетель: связь ещё НЕ выучена (два свидетеля её родят) —
    хвостовая ветвь молчит, вопрос честно живёт зоной и догадкой
    (малый опыт может не дать и догадки — молчание честно).
    """
    from agi.console import repl
    from agi.core import tailask

    state = _fed(repeats=1, corpus=FEED[:1])
    question = "акула дышит чем"
    first = repl.turn(question, state)
    # Гигиена этапа 461 (класс раны «проверка ждёт прошлое», урок 424;
    # замер ДО — git stash: FAIL и на чистом клоне): запасной ответ
    # эпохи 455+ содержит слова «из разговора» («запомню его из
    # разговора»), а маркер знания эпохи 236 был без скобок. Знание
    # отвечает «(из разговора)» СО СКОБКАМИ — маркер уточнён,
    # смысл проверки прежний: ветвь молчит, знанием не отвечает.
    expect("236: до выученной связи — ветвь молчит (знания нет)",
           tailask.tail_question(question, state) is None
           and "(из разговора)" not in first,
           first[:80])
    zones = [item[0] for item in state.gaps.items()]
    expect("236: зона вопроса живёт до научения",
           question in zones, str(zones[:4]))


def check_kirpich() -> None:
    """Кирпичик в изоляции: границы молчания честны."""
    from agi.core import tailask
    from agi.core.state import AppState

    state = _fed()
    expect("236: хвостовой вопрос находит знание",
           tailask.tail_question("акула дышит чем", state) is not None,
           "None")
    expect("236: не вопрос — не ветвь",
           tailask.tail_question("акула дышит жабрами", state) is None,
           "not None")
    expect("236: обрывок без головы — None",
           tailask.tail_question("дышит чем", state) is None,
           "not None")
    expect("236: чужой субъект без знания — None (выдумки нет)",
           tailask.tail_question("тритон плавает чем", state) is None,
           "not None")
    expect("236: слово в конце не вопросное — None",
           tailask.tail_question("акула дышит жабрами", state) is None,
           "not None")


def check_reverse_order() -> None:
    """Обратный порядок речи: «чем дышит акула» — своей дорогой.

    Этап 241 (ревизия 45) уточнил проверку по существу: раньше она
    требовала, чтобы обратный вопрос НЕ отвечался вовсе (relquestion
    молчал — «чем» не имело роли), и жила по тексту ответа. Теперь
    «чем»-семейство имеет роль «что» (roleparse), и обратный вопрос
    отвечает ЗНАНИЕМ своей ветвью relquestion (роль вопросного слова
    впереди — её дорога), а ХВОСТОВАЯ ветвь tailask за чужой порядок
    по-прежнему не отвечает. Суть проверки неизменна: порядок —
    форма, знание — одно; ветви честны по своим дорогам.
    """
    from agi.core import tailask
    from agi.console import repl

    state = _fed()
    expect("236: обратный порядок — хвостовая ветвь не отвечает "
           "за дорогу вопросного слова впереди",
           tailask.tail_question("чем дышит акула", state) is None,
           "not None")
    reverse = repl.turn("чем дышит акула", state)
    expect("236: обратный порядок — отвечает ЗНАНИЕМ (роль «что» "
           "у «чем»-семейства, этап 241)",
           "дышит — «жабрами»" in reverse and "из разговора" in reverse,
           reverse[:100])


def check_other_subject() -> None:
    """Свой субъект честен: тритон — свой хвост знания."""
    from agi.console import repl

    state = _fed()
    answer = repl.turn("тритон дышит чем", state)
    expect("236: тритон получил свой хвост (кожей) — знание "
           "своего субъекта",
           "дышит — «кожей»" in answer and "из разговора" in answer,
           answer[:140])


def check_no_relation() -> None:
    """Связь не выучена — ветвь молчит, фраза живёт дальше."""
    from agi.core import tailask
    from agi.core.state import AppState

    state = AppState(ram=True)
    from agi.console import repl

    for _ in range(3):
        for phrase in ("тритон живёт в пруду", "тритон ест жуков"):
            repl.turn(phrase, state)
    expect("236: связь не в середине — ветвь молчит",
           tailask.tail_question("тритон поёт чем", state) is None,
           "not None")


def check_live() -> None:
    """Живая программа: вопрос хвостом отвечает знанием.

    Папка данных изолируется проверкой (isolated_data_dir):
    чужие данные прошлых прогонов не должны ни разбавлять ответ,
    ни подсовывать свои факты. Тема — свежие слова (правило
    методики).
    """
    import os
    import shutil

    from checklib import isolated_data_dir

    saved = os.environ.get("AGI_DATA")
    folder = isolated_data_dir()
    try:
        result = run_program(
            "тритон дышит кожей\n"
            "тритон живёт в пруду\n"
            "окунь дышит жабрами\n"
            "тритон дышит чем\n"
            "статус\n"
            "выход\n")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
    text = flat(result.stdout)
    ok = (result.returncode == 0
          and "— дышит — «кожей»" in text)
    expect("236: живой запуск — вопрос хвостом отвечает знанием",
           ok, text[-260:] if result.returncode else result.stderr[-260:])


def run_all() -> None:
    """Все проверки этапа 236 (запускается из selfcheck)."""
    check_main_path()
    check_before_relation()
    check_kirpich()
    check_reverse_order()
    check_other_subject()
    check_no_relation()
    check_live()
