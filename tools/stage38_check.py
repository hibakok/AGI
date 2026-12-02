# -*- coding: utf-8 -*-
"""Проверки этапа 38 (формы слов в знакомых словах): морфология — шаг 3.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage33_check.py. Способность этапа (уровень 7 «Глобальных
планов»): слово фразы без точного факта и без синонима находит факт
по общему корню — «что такое красной планеты» честно поделится
«Про «планеты» я знаю (похоже на форму слова «планета»)» вместо
пустого «не знаю». Детали слепой зоны («чему научиться N») показывают
то же знание по форме — учить не вслепую.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def _planet_state():
    """Состояние примера: факт о планете."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("планета", "небесное тело")
    return state


def check_find_fact_brick() -> None:
    """Кирпичик _find_fact: точный, синоним, форма — честные границы.

    Точное слово — без пометок (None, None); синоним — (слово, None);
    форма — (None, слово); два кандидата по корню — честно None;
    пустая память — None.
    """
    from agi.core import wordfacts
    from agi.core.state import AppState

    state = _planet_state()
    expect("поиск: точное слово — без пометок",
           wordfacts._find_fact("планета", state.memory, state.synonyms)
           == ("планета", "небесное тело", None, None), "")

    syn = AppState(ram=True)
    syn.memory.set_fact("апартаменты", "большое жильё")
    syn.synonyms.add("жилище", "апартаменты")
    expect("поиск: синоним — синоним в третьей позиции",
           wordfacts._find_fact("жилище", syn.memory, syn.synonyms)
           == ("апартаменты", "большое жильё", "жилище", None), "")

    expect("поиск: форма слова — форма в четвёртой позиции",
           wordfacts._find_fact("планеты", state.memory, state.synonyms)
           == ("планета", "небесное тело", None, "планеты"), "")

    two = AppState(ram=True)
    two.memory.set_fact("планета", "небесное тело")
    two.memory.set_fact("планете", "другое знание")
    expect("поиск: два кандидата по корню — честно None",
           wordfacts._find_fact("планеты", two.memory, two.synonyms) is None,
           "")

    expect("поиск: пустая память — None",
           wordfacts._find_fact("планеты", AppState(ram=True).memory,
                                AppState(ram=True).synonyms) is None, "")


def check_known_brick() -> None:
    """Кирпичик known: форма слова — тоже знакомство (4-кортеж)."""
    from agi.core import wordfacts

    state = _planet_state()
    expect("знакомые: форма вошла в знакомые слова",
           wordfacts.known(state.memory, state.synonyms, "красной планеты")
           == [("планета", "небесное тело", None, "планеты")], "")


def check_word_reply_path() -> None:
    """Путь мышления: форма в ответе по знакомым словам.

    «что такое красной планеты» — знание по форме с честной пометкой,
    незнакомое слово названо, фраза остаётся зоной (знание по слову —
    не полный ответ); точная фраза — прежний текст без пометки формы.
    """
    from agi.core import mind

    state = _planet_state()
    reply, reason, _confidence = mind.think_with_source(
        "что такое красной планеты", state)
    expect("путь: знание по форме с пометкой",
           "Про «планеты» я знаю (похоже на форму слова «планета»): "
           "планета = небесное тело." in reply, reply)
    expect("путь: незнакомое слово названо честно",
           "А про «красной» — не знаю." in reply, reply)
    expect("путь: причина — знакомые слова",
           reason == "знакомые слова фразы: планета", reason)
    expect("путь: фраза остаётся слепой зоной",
           mind.no_answer(reason) is True, reason)

    exact = mind.think_with_source("что такое красная планета", state)
    expect("путь: точная фраза — прежний текст без пометки",
           "Про «планета» я знаю: планета = небесное тело." in exact[0]
           and "похоже на форму" not in exact[0], exact[0])


def check_zone_details() -> None:
    """Детали слепой зоны: знание по форме показывается («чему научиться N»)."""
    from agi.console import learn
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("планета", "небесное тело")
    lines = learn.zone_known_lines(state, "что такое красной планеты")
    expect("зона: знание по форме в деталях зоны",
           "— про «планеты» я знаю (похоже на форму слова «планета»): "
           "планета = небесное тело." in lines, str(lines))
    expect("зона: незнакомое слово в деталях тоже",
           "— а про «красной» — не знаю." in lines, str(lines))


def check_form_e2e() -> None:
    """Сквозная проверка (этап 38): форма в знакомых словах вживую.

    Пользователь учит факт о планете и спрашивает в других падежах —
    Агни честно делится знанием с пометкой формы.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage38_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        talk = ("запомни планета = небесное тело\n"
                "что такое красной планеты\n"
                "выход\n")
        live = run_program(talk)
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: знание по форме вживую с пометкой",
               "Про «планеты» я знаю (похоже на форму слова «планета»)"
               in live.stdout
               and "А про «красной» — не знаю." in live.stdout,
               live.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 38 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_find_fact_brick()
    check_known_brick()
    check_word_reply_path()
    check_zone_details()
    check_form_e2e()
