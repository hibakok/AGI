# -*- coding: utf-8 -*-
"""Проверки этапа 37 (формы слов в правилах): морфология — шаг 2.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage33_check.py. Способность этапа (уровень 7 «Глобальных
планов»): правило «когда погода = беру зонт» срабатывает и на форму
слова — «какая сегодня погоде?» получит ответ правила с честной
пометкой «по форме слова: «погоде» похожа на «погода»» и уверенностью
не выше «скорее уверен» (совпадение по форме — догадка, не точное
совпадение слов). Точные фразы отвечают как раньше («уверен»).
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def _weather_state():
    """Состояние примера: правило о погоде (частное и общее)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.scripts.add("погода", "не смотрю в окно")
    state.scripts.add("сегодня погода", "по правилу — дождь")
    return state


def check_word_in_brick() -> None:
    """Кирпичик _word_in: точное слово или форма / None.

    Точное слово из множества возвращается как есть (быстрый путь),
    форма — слово ФРАЗЫ («погоде» для условия «погода»), чужого слова
    во множестве нет — None.
    """
    from agi.core import scripts

    words = {"какая", "сегодня", "погоде"}
    expect("слово: точное совпадение — само слово",
           scripts._word_in("сегодня", words) == "сегодня",
           str(scripts._word_in("сегодня", words)))
    expect("слово: форма — слово фразы, не условия",
           scripts._word_in("погода", words) == "погоде",
           str(scripts._word_in("погода", words)))
    expect("слово: чужого слова нет — None",
           scripts._word_in("зонт", words) is None,
           str(scripts._word_in("зонт", words)))


def check_match_condition_brick() -> None:
    """Кирпичик _match_condition: все слова условия во фразе / None.

    Точное совпадение — пустой список форм; форма — пара (слово фразы,
    слово условия); слова условия нет вовсе — None; часть точная,
    часть формой — точные в список не попадают.
    """
    from agi.core import scripts

    expect("условие: точное совпадение — форм нет",
           scripts._match_condition("сегодня погода",
                                     {"сегодня", "погода"}) == [], "")
    expect("условие: форма — пара слов",
           scripts._match_condition("сегодня погода",
                                    {"сегодня", "погоде"})
           == [("погоде", "погода")], "")
    expect("условие: слова нет вовсе — None",
           scripts._match_condition("сегодня погода",
                                     {"вчера", "дождь"}) is None, "")
    expect("условие: часть точная, часть формой — только форма",
           scripts._match_condition("сегодня погода",
                                    {"сегодня", "погоду"})
           == [("погоду", "погода")], "")


def check_lookup_brick() -> None:
    """Кирпичик lookup: правило по форме с честным списком форм.

    «какая сегодня погоде» — частное правило с парой («погоде»,
    «погода»); точная фраза — тот же результат без форм; чужая фраза —
    None; порядок прежний: частное условие важнее общего.
    """
    state = _weather_state()
    found = state.scripts.lookup("какая сегодня погоде?")
    expect("правило: форма слова срабатывает",
           found == ("по правилу — дождь", "сегодня погода",
                     [("погоде", "погода")]), str(found))
    exact = state.scripts.lookup("какая сегодня погода?")
    expect("правило: точная фраза — без форм",
           exact == ("по правилу — дождь", "сегодня погода", []),
           str(exact))
    expect("правило: короткое условие тоже узнаёт форму",
           state.scripts.lookup("какая погоде?")
           == ("не смотрю в окно", "погода", [("погоде", "погода")]),
           str(state.scripts.lookup("какая погоде?")))
    expect("правило: чужая фраза — None",
           state.scripts.lookup("какой зонт?") is None, "")


def check_rule_path() -> None:
    """Путь мышления: правило по форме с пометкой и понижением.

    «какая сегодня погоде» — ответ правила с пометкой «по форме
    слова» в причине и уверенностью «скорее уверен»; точная фраза —
    «уверен» без пометки; фраза с формой закрывается (не слепая зона);
    «почему» объясняет подбор формы.
    """
    from agi.core import mind

    state = _weather_state()
    reply, reason, confidence = mind.think_with_source(
        "какая сегодня погоде", state)
    expect("путь: правило по форме отвечает",
           reply.startswith("по правилу — дождь"), reply)
    expect("путь: причина помечает форму",
           reason == "ваше правило «когда сегодня погода» "
                     "(по форме слова: «погоде» похожа на «погода»)",
           reason)
    expect("путь: уверенность формы — скорее уверен",
           confidence == "скорее уверен", confidence)
    expect("путь: фраза с формой закрыта — не слепая зона",
           mind.no_answer(reason) is False, reason)

    exact = mind.think_with_source("какая сегодня погода", state)
    expect("путь: точная фраза — уверенность «уверен» без пометки",
           exact[1] == "ваше правило «когда сегодня погода»"
           and exact[2] == "уверен", exact[1] + " / " + exact[2])


def check_zone_closing() -> None:
    """Закрытие зон правилом по форме: зона с формой слова закрывается.

    Правило «когда кофе = вкусно» (созданное ДО зоны) закрывает зону
    со словом-формой «кофею» — есть ответ и на неё: правило узнаёт
    форму своего слова.
    """
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.scripts.add("кофе", "вкусно")
    state.gaps.note("сколько стоит кофею")
    expect("зона: правило узнаёт форму слова зоны",
           mind.answered("сколько стоит кофею", state) is True, "")


def check_rule_e2e() -> None:
    """Сквозная проверка (этап 37): форма слова в правиле вживую.

    Пользователь создаёт правило о погоде и спрашивает в другом
    падеже — Агни отвечает правилом с честной пометкой; «почему»
    объясняет подбор формы.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage37_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        talk = ("когда погода = беру зонт\n"
                "какая сегодня погоде\n"
                "почему\n"
                "выход\n")
        live = run_program(talk)
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: правило узнало форму слова вживую",
               "беру зонт" in live.stdout
               and "по форме слова: «погоде» похожа на «погода»"
               in live.stdout, live.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 37 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_word_in_brick()
    check_match_condition_brick()
    check_lookup_brick()
    check_rule_path()
    check_zone_closing()
    check_rule_e2e()
