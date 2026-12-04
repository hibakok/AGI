# -*- coding: utf-8 -*-
"""Проверки этапа 45 (кандидат-факт в карте «чему научиться»):
самоулучшение изнутри — шаг 6 (уровень 9 «Глобальных планов»).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage43_check.py. Способность этапа: карта пробелов «чему
научиться» сама поднимает кандидат-факт — закономерность накопленных
фактов (этапы 41–43) звучит над списком зон, рядом с кандидатом-
правилом (правило раньше факта: у правила зона видна сразу, у факта —
только гипотеза). Показанное слово запоминается (анти-повтор этапа 43,
Insights.note): повторный показ карты не повторяет строку. Наученное
слово сбрасывает анти-повтор (Insights.erase_unknown из
learn.close_answered — закрытие зон знанием): «уже звучало» не
переживает научение, и новая закономерность того же списка звучит
снова. Зон нет — закономерность не показывается: карта пробелов
про пробелы, баннер про всё.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, flat, repl_learn, run_program


def _facts_state():
    """Состояние примера: список городов и признаки двух соседей."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("города", "москва париж берлин")
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    return state


def _map_state():
    """Состояние карты: факты с закономерностью + две зоны о кофе."""
    state = _facts_state()
    repl_learn("сколько стоит кофе", state)
    repl_learn("где купить кофе", state)
    return state


def check_insight_brick() -> None:
    """Кирпичик insight_line: строка кандидата или молчание.

    Фактов-закономерностей нет — пустая строка (карта не шумит).
    Закономерность есть — строка кандидата (тот же текст
    review.candidate_text, что в баннере), показанное слово
    запоминается: повторный вызов кирпичика честно молчит
    (анти-повтор, этап 43).
    """
    from agi.console import learn
    from agi.core.state import AppState

    empty = learn.insight_line(AppState(ram=True))
    expect("карта: закономерностей нет — молчание", empty == "", empty)

    state = _facts_state()
    line = learn.insight_line(state)
    expect("карта: закономерность — строкой кандидата",
           "Я заметил закономерность" in line
           and "берлин это столица" in line, line)
    expect("карта: показанное слово запомнено",
           state.insights.known("берлин"), str(state.insights.words()))
    expect("карта: повторный вызов молчит (анти-повтор)",
           learn.insight_line(state) == "", "")


def check_map_report() -> None:
    """Карта «чему научиться»: кандидат-факт над списком, рядом с правилом.

    Пробелы и закономерность фактов — оба кандидата над списком зон,
    правило раньше факта (у правила зона видна сразу). Повторный показ
    карты не повторяет строку кандидата-факта. Зон нет — закономерность
    не показывается: карта пробелов про пробелы.
    """
    from agi.console import learn

    state = _map_state()
    report = learn.gaps_report(state)
    rule_at = report.find("Я вижу закономерность")
    fact_at = report.find("Я заметил закономерность")
    zone_at = report.find("— №1")
    expect("карта: кандидат-факт над списком зон",
           fact_at != -1 and fact_at < zone_at, report[:400])
    expect("карта: правило раньше факта (зона виднее гипотезы)",
           rule_at != -1 and rule_at < fact_at, report[:400])
    again = learn.gaps_report(state)
    expect("карта: повторный показ не повторяет кандидата",
           "Я заметил закономерность" not in again, again[:400])

    fresh = _facts_state()
    fresh.gaps.resolve("сколько стоит кофе")
    fresh.gaps.resolve("где купить кофе")
    no_zones = learn.gaps_report(fresh)
    expect("карта: без зон закономерность не показывается",
           "Я заметил закономерность" not in no_zones
           and "Слепых зон нет" in no_zones, no_zones[:200])


def check_erase_brick() -> None:
    """Кирпичик Insights.erase: сброс анти-повтора по словам.

    Стираются только названные, чужие слова и пустой список — False
    (нечего забывать); после сброса слово поднимается снова.
    """
    from agi.core.insights import Insights

    insights = Insights()
    for word in ("берлин", "юпитер"):
        insights.note(word)
    expect("сброс: пустой список — False", insights.erase(set()) is False, "")
    expect("сброс: чужое слово — False",
           insights.erase({"чужое"}) is False, "")
    erased = insights.erase({"берлин"})
    expect("сброс: слово стирается, сосед остаётся",
           erased and not insights.known("берлин")
           and insights.known("юпитер"), str(insights.words()))
    expect("сброс: стёртое слово поднимается снова",
           insights.note("берлин"), "")


def check_erase_unknown_brick() -> None:
    """Кирпичик Insights.erase_unknown: наученное слово честно забывается.

    Слово с фактом — больше не кандидат, память о нём стирается;
    слово без факта остаётся под поднятым (сброс — только по
    наученному). Пример с «берлином»: научили его фактом «столица
    германии» — «уже звучало» стёрто.
    """
    from agi.core.insights import Insights
    from agi.core.memory import Memory

    memory = Memory()
    memory.set_fact("города", "москва париж берлин")
    memory.set_fact("москва", "столица россии")
    memory.set_fact("париж", "столица франции")
    lifted = Insights()
    lifted.note("москва")
    lifted.note("берлин")
    memory.set_fact("москва", "столица россии")  # у «москва» есть факт
    lifted.erase_unknown(memory)
    expect("научение: слово с фактом забыто",
           not lifted.known("москва"), str(lifted.words()))
    expect("научение: слово без факта осталось",
           lifted.known("берлин"), str(lifted.words()))

    taught = Insights()
    taught.note("берлин")
    taught.erase_unknown(memory)
    expect("научение: без факта слово помнится",
           taught.known("берлин"), str(taught.words()))
    # Научили «берлин» — стёрлось.
    memory.set_fact("берлин", "столица германии")
    taught.erase_unknown(memory)
    expect("научение: наученное слово стёрто",
           not taught.known("берлин"), str(taught.words()))


def check_erase_on_teaching() -> None:
    """Путь знания: «запомни» сбрасывает анти-повтор через close_answered.

    Кандидат был поднят (слово запомнено) — научили слово фактом,
    зоны закрылись, и анти-повтор честно сброшен: поднятые слова
    без фактов не считаются «уже звучавшими» новостями. Командный
    путь — тот же кирпичик learn.close_answered, что зовут «запомни»,
    «синоним» и гигиена при старте.
    """
    from agi.console import commands
    from agi.console import learn
    from agi.core.state import AppState

    state = _map_state()
    learn.insight_line(state)  # кандидат поднят, слово «берлин» запомнено
    expect("научение: кандидат был поднят", state.insights.known("берлин"), "")
    commands.try_handle("запомни берлин = столица германии", state)
    expect("научение: анти-повтор сброшен после «запомни»",
           not state.insights.known("берлин"), str(state.insights.words()))


def check_map_e2e() -> None:
    """Сквозная проверка (этап 45): кандидат-факт в карте живого диалога.

    Живой запуск: зоны о кофе + факты с закономерностью — «чему
    научиться» поднимает кандидата-факта над списком. Научили слово —
    зона закрылась знанием, и при следующем показе карты закономерности
    больше нет (слово с фактом — не кандидат). Выученное слово записано
    в data/insights.json не задерживается: наученное не считается
    «уже звучавшим».
    """
    import json
    import os
    import shutil
    import tempfile

    from agi.system import paths

    folder = tempfile.mkdtemp(prefix="agi_stage45_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        # Подготовка честная — живым диалогом: зоны и факты.
        prep = run_program(
            "запомни города = москва париж берлин\n"
            "запомни москва = столица россии\n"
            "запомни париж = столица франции\n"
            "сколько стоит кофе\nгде купить кофе\nвыход\n")
        expect("сквозная: подготовка прошла",
               prep.returncode == 0 and "Запомнено" in prep.stdout,
               prep.stderr.strip()[:200])

        first = run_program("чему научиться\nвыход\n")
        # Этап 94: баннер переносит длинные строки — flat для содержания.
        shown = flat(first.stdout)
        expect("сквозная: кандидат-факт в карте вживую",
               "Я заметил закономерность" in shown
               and "берлин это столица" in shown,
               first.stdout[:600])
        expect("сквозная: кандидат над списком зон",
               first.stdout.find("Я заметил закономерность")
               < first.stdout.find("— №1"), first.stdout[:600])

        # Научили слово: зона и анти-повтор сбрасываются знанием.
        taught = run_program(
            "запомни берлин = столица германии\nчему научиться\nвыход\n")
        expect("сквозная: после научения закономерности нет",
               "Я заметил закономерность" not in taught.stdout,
               taught.stdout[:600])
        insights_file = os.path.join(folder, "insights.json")
        if os.path.exists(insights_file):
            words = json.loads(
                open(insights_file, encoding="utf-8").read())
            expect("сквозная: наученное слово не «уже звучало»",
                   "берлин" not in words, str(words))
        second = run_program("чему научиться\nвыход\n")
        expect("сквозная: карта после научения чистая",
               "Я заметил закономерность" not in second.stdout,
               second.stdout[:600])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 45 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_insight_brick()
    check_map_report()
    check_erase_brick()
    check_erase_unknown_brick()
    check_erase_on_teaching()
    check_map_e2e()
