# -*- coding: utf-8 -*-
"""Проверки этапа 47 (формы слов в сводке о слове): морфология —
шаг 7 (уровень 7 «Глобальных планов»).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage36_check.py. Способность этапа: «что ты знаешь про столицу»
— слово спросили в другой форме, точного факта нет, но раздел фактов
сводки честно пробует формы (те же кирпичики и тот же порядок, что
у мышления: form_lookup — одно слово, этап 36; form_phrase_lookup —
несколько, этап 42; synonym_form_lookup — словарь синонимов по корню,
этап 39) и честно помечает находку «по форме слова». Точный факт
главнее формы; два кандидата — честно не угадывать; уверенность
не выше «скорее уверен».
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def _state_with_fact():
    """Состояние примера: факт «столица = главный город»."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("столица", "главный город")
    return state


def check_form_brick() -> None:
    """Кирпичик _form_fact_lines: форма слова находит словарный факт.

    Одно слово («столице») — form_lookup (этап 36); несколько
    («столице франции» при факте «столица франции») — form_phrase_lookup
    (этап 42); словарь синонимов по корню («столицей» при паре
    «москва = столица») — synonym_form_lookup (этап 39). Каждая находка
    помечена «похоже на форму»; фактов нет — пусто; два кандидата —
    честно пусто (не угадывать).
    """
    from agi.core import wordsummary
    from agi.core.state import AppState

    state = _state_with_fact()
    one = wordsummary._form_fact_lines("столице", state)
    expect("форма: одно слово находит факт",
           bool(one) and "похоже на форму слова «столица»" in "\n".join(one)
           and "столица = главный город" in "\n".join(one),
           "\n".join(one))

    phrase_state = AppState(ram=True)
    phrase_state.memory.set_fact("столица франции", "париж")
    many = wordsummary._form_fact_lines("столице франции", phrase_state)
    expect("форма: несколько слов находят факт",
           bool(many) and "похоже на формы слов" in "\n".join(many),
           "\n".join(many))

    synonym_state = AppState(ram=True)
    synonym_state.synonyms.add("москва", "столица")
    synonym_state.memory.set_fact("москва", "столица россии")
    via = wordsummary._form_fact_lines("столицей", synonym_state)
    expect("форма: словарь синонимов по корню находит факт",
           bool(via) and "похоже на форму слова «столица»" in "\n".join(via),
           "\n".join(via))

    nothing = wordsummary._form_fact_lines("машина", AppState(ram=True))
    expect("форма: без факта — пусто", nothing == [], str(nothing))

    two = AppState(ram=True)
    two.memory.set_fact("столица", "главный город")
    two.memory.set_fact("столицей", "падеж слова")
    both = wordsummary._form_fact_lines("столице", two)
    expect("форма: два кандидата — честно пусто", both == [], str(both))


def check_summary_form_section() -> None:
    """Сводка: раздел «Факты (по форме слова)» и уверенность.

    «что ты знаешь про столицу» без точного факта «столице» — карта
    несёт раздел фактов по форме, причина называет источник «факты
    по форме слова», уверенность — «скорее уверен» (догадка о слове).
    Точный факт остаётся точным: «что ты знаешь про столица» — раздел
    «Факты:», уверенность «уверен» (этап 15 не изменился).
    """
    from agi.core import wordsummary

    state = _state_with_fact()
    reply, reason, confidence = wordsummary.summary(
        "что ты знаешь про столицу", state)
    expect("сводка: раздел фактов по форме",
           "Факты (по форме слова):" in reply
           and "похоже на форму слова «столица»" in reply, reply[:300])
    expect("сводка: причина называет форму",
           "факты по форме слова" in reason, reason)
    expect("сводка: уверенность — скорее уверен (догадка)",
           confidence == "скорее уверен", confidence)

    reply, reason, confidence = wordsummary.summary(
        "что ты знаешь про столица", state)
    expect("сводка: точный факт остаётся точным",
           "Факты:" in reply and "Факты (по форме слова):" not in reply,
           reply[:300])
    expect("сводка: точный факт — уверен (этап 15 прежний)",
           confidence == "уверен", confidence)


def check_summary_honesty() -> None:
    """Честность сводки: незнание не становится формой.

    Слова, чья форма не находится (нет фактов, два кандидата), —
    честное «не знаю» как раньше: сводка не выдумывает знание
    из похожести корней.
    """
    from agi.core import wordsummary
    from agi.core.state import AppState

    fresh = AppState(ram=True)
    reply, _reason, confidence = wordsummary.summary(
        "что ты знаешь про столице", fresh)
    expect("честность: без фактов — честное «не знаю»",
           "я пока ничего не знаю" in reply, reply[:200])
    expect("честность: уверенность — не уверен",
           confidence == "не уверен", confidence)

    two = AppState(ram=True)
    two.memory.set_fact("столица", "главный город")
    two.memory.set_fact("столицей", "падеж слова")
    reply, _reason, _confidence = wordsummary.summary(
        "что ты знаешь про столице", two)
    expect("честность: два кандидата — честное «не знаю»",
           "я пока ничего не знаю" in reply, reply[:200])


def check_summary_e2e() -> None:
    """Сквозная проверка (этап 47): форма в живом диалоге.

    Живой запуск: пользователь запоминает факт «столица = главный
    город» и спрашивает «что ты знаешь про столицу» — сводка отвечает
    картой с разделом фактов по форме («похоже на форму слова
    «столица»»); «почему» честно называет источник догадки.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage47_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "запомни столица = главный город\n"
            "что ты знаешь про столицу\n"
            "почему\nвыход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: сводка нашла факт по форме",
               "похоже на форму слова «столица»" in live.stdout
               and "столица = главный город" in live.stdout,
               live.stdout[-500:])
        expect("сквозная: раздел помечен формой",
               "Факты (по форме слова):" in live.stdout, live.stdout[-500:])
        expect("сквозная: «почему» называет форму",
               "факты по форме слова" in live.stdout, live.stdout[-500:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 47 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_form_brick()
    check_summary_form_section()
    check_summary_honesty()
    check_summary_e2e()
