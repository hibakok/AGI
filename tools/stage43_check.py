# -*- coding: utf-8 -*-
"""Проверки этапа 43 (анти-повтор кандидата-факта): баннер не повторяет себя.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage41_check.py. Способность этапа (уровень 9 «Глобальных
планов», рефлексия между встречами — шаг 2): поднятый в баннере
кандидат-факт запоминается (data/insights.json, модуль core/insights.py)
и при следующем старте пропускается — баннер не повторяет вчерашнюю
новость от встречи к встрече; новая закономерность всё равно
поднимается. Анти-повтор касается только баннера: гипотеза по слову
при вопросе пользователя (этапы 33–35) работает как раньше.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile

from checklib import expect, flat, run_program


def _cities_state():
    """Состояние примера: список городов и признаки двух соседей."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("города", "москва париж берлин")
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    return state


def _two_candidates_state():
    """Состояние с двумя независимыми кандидатами: «берлин» и «юпитер».

    Первый список — города с признаком «столица» (кандидат «берлин»,
    этап 41), второй — планеты с признаком «красная планета» (кандидат
    «юпитер», признак из нескольких слов — этап 34).
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("города", "москва париж берлин")
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    state.memory.set_fact("планеты", "марс венера юпитер")
    state.memory.set_fact("марс", "красная планета")
    state.memory.set_fact("венера", "красная планета")
    return state


def check_insights_brick() -> None:
    """Кирпичик Insights: новое слово — новость, повтор — не новость.

    Нормализация как у ключей фактов, пустое слово не помнится,
    потолок MAX_INSIGHTS уносит самое старое, файл переживает
    перезапуск, битый файл молча отбрасывается (баннер в худшем случае
    однажды повторится — программа не падает).
    """
    from agi.core.insights import MAX_INSIGHTS, Insights

    insights = Insights()
    expect("Insights: новое слово — True (первый раз поднято)",
           insights.note("берлин") is True, "")
    expect("Insights: повтор — False (не новость)",
           insights.note("берлин") is False, "")
    expect("Insights: known знает поднятое слово",
           insights.known("берлин"), "")
    expect("Insights: known не знает чужого слова",
           not insights.known("париж"), "")
    expect("Insights: слово нормализуется (регистр и пробелы)",
           insights.note("  Берлин  ") is False, str(insights.words()))
    expect("Insights: пустое слово честно не помнится",
           insights.note("   ") is False and insights.count() == 1, "")
    expect("Insights: words — множество поднятых слов",
           insights.words() == {"берлин"}, str(insights.words()))

    folder = tempfile.mkdtemp(prefix="agi_stage43a_")
    try:
        path = os.path.join(folder, "insights.json")
        with open(path, "w", encoding="utf-8") as file:
            json.dump(["берлин"], file, ensure_ascii=False, indent=2)
        loaded = Insights(path=path)
        expect("Insights: файл переживает перезапуск",
               loaded.known("берлин") and loaded.count() == 1, "")
        with open(path, "w", encoding="utf-8") as file:
            file.write("{битый json")
        broken = Insights(path=path)
        expect("Insights: битый файл — молча пусто",
               broken.count() == 0, str(broken.words()))
    finally:
        shutil.rmtree(folder, ignore_errors=True)

    ceiling = Insights()
    for number in range(MAX_INSIGHTS + 5):
        ceiling.note("слово {}".format(number))
    expect("Insights: потолок держится, уходит самое старое",
           ceiling.count() == MAX_INSIGHTS
           and not ceiling.known("слово 0")
           and ceiling.known("слово {}".format(MAX_INSIGHTS + 4)),
           str(ceiling.count()))


def check_candidate_skip() -> None:
    """Выбор кандидата с пропуском: поднятое слово пропускается.

    Один кандидат и он поднят — честно None (все закономерности
    звучали); два кандидата и первый поднят — поднимается второй;
    пустой skip — прежний первый кандидат (регресс этапа 41);
    чужой skip не мешает.
    """
    from agi.core import analogy

    state = _cities_state()
    expect("выбор: пустой skip — первый кандидат (регресс этапа 41)",
           analogy.candidate(state.memory)
           == ("берлин", "столица", ["москва", "париж"],
               "города", "москва париж берлин"), "")

    expect("выбор: поднятый кандидат пропускается — None",
           analogy.candidate(state.memory, skip={"берлин"}) is None, "")

    two = _two_candidates_state()
    expect("выбор: два кандидата — первый без skip",
           analogy.candidate(two.memory)[0] == "берлин", "")
    expect("выбор: первый поднят — поднимается второй",
           analogy.candidate(two.memory, skip={"берлин"})
           == ("юпитер", "красная планета", ["марс", "венера"],
               "планеты", "марс венера юпитер"), "")
    expect("выбор: оба подняты — честно None",
           analogy.candidate(two.memory, skip={"берлин", "юпитер"})
           is None, "")
    expect("выбор: чужой skip не мешает первому кандидату",
           analogy.candidate(two.memory, skip={"лондон"})[0] == "берлин", "")


def check_line_skip() -> None:
    """Кирпичики candidate_text и candidate_line: текст по кандидату.

    candidate_line — тонкая обёртка (текст прежний, этап 41), skip
    даёт строку следующего кандидата; без кандидата — пустая строка.
    """
    from agi.core import analogy, review

    state = _cities_state()
    line = review.candidate_line(state.memory)
    expect("строка: текст этапа 41 прежний",
           "«москва» и «париж»" in line
           and "«города = москва париж берлин»" in line
           and "берлин это столица" in line, line)
    expect("строка: skip поднятого — пустая (баннер молчит)",
           review.candidate_line(state.memory, skip={"берлин"}) == "", "")

    two = _two_candidates_state()
    second = review.candidate_line(two.memory, skip={"берлин"})
    expect("строка: skip поднимает текст второго кандидата",
           "«юпитер»" in second
           and "«планеты = марс венера юпитер»" in second, second)
    expect("строка: candidate_text(None) — пустая",
           review.candidate_text(None) == "", "")
    expect("строка: candidate_text повторяет candidate_line",
           review.candidate_text(analogy.candidate(two.memory))
           == review.candidate_line(two.memory), "")


def check_hypothesis_untouched() -> None:
    """Анти-повтор — дело только баннера: гипотеза по слову жива.

    Пользователь спрашивает «что такое берлин» — даже если слово уже
    поднималось кандидатом в баннере, обратная цепочка дописывает
    к ответу вывод по аналогии (этапы 33–35): skip не участвует.
    """
    from agi.core import analogy

    state = _cities_state()
    found = analogy.hypothesis(state.memory, "берлин")
    expect("гипотеза: прежняя после анти-повтора",
           found == ("столица", ["москва", "париж"],
                     "города", "москва париж берлин"), str(found))
    expect("гипотеза: текст дописывания прежний",
           "Возможно, и «берлин» — столица?" in analogy.addition(
               state.memory, "берлин"), "")


def check_banner_e2e() -> None:
    """Сквозная проверка (этап 43): баннер не повторяет себя вживую.

    Первый запуск поднимает кандидата и запоминает слово; второй —
    честно молчит о закономерности, но вопрос «что такое берлин» всё
    ещё получает вывод по аналогии (анти-повтор — только баннер);
    третий — новая закономерность поднимается, старая не повторяется.
    """
    folder = tempfile.mkdtemp(prefix="agi_stage43b_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        with open(os.path.join(folder, "memory.json"), "w",
                  encoding="utf-8") as file:
            json.dump({
                "города": "москва париж берлин",
                "москва": "столица россии",
                "париж": "столица франции",
            }, file, ensure_ascii=False)
        first = run_program("выход\n")
        # Этап 94: баннер переносит длинные строки — flat для содержания.
        shown = flat(first.stdout)
        expect("сквозная: первый запуск — кандидат в баннере",
               "Я заметил закономерность" in shown
               and "берлин это столица" in shown,
               first.stdout[:600])
        with open(os.path.join(folder, "insights.json"),
                  encoding="utf-8") as file:
            remembered = json.load(file)
        expect("сквозная: поднятое слово записано (insights.json)",
               remembered == ["берлин"], str(remembered))

        second = run_program("что такое берлин\nвыход\n")
        expect("сквозная: второй запуск не повторяет кандидата",
               "закономерность" not in second.stdout, second.stdout[:600])
        answer = flat(second.stdout)
        expect("сквозная: гипотеза по слову жива (не только баннер)",
               "Вывод по аналогии" in answer
               and "Возможно, и «берлин» — столица" in answer,
               second.stdout[:800])

        with open(os.path.join(folder, "memory.json"), "w",
                  encoding="utf-8") as file:
            json.dump({
                "города": "москва париж берлин",
                "москва": "столица россии",
                "париж": "столица франции",
                "планеты": "марс венера юпитер",
                "марс": "красная планета",
                "венера": "красная планета",
            }, file, ensure_ascii=False)
        third = run_program("выход\n")
        shown = flat(third.stdout)
        expect("сквозная: новая закономерность поднимается",
               "Я заметил закономерность" in shown
               and "юпитер это красная планета»" in shown,
               third.stdout[:600])
        expect("сквозная: старая не повторяется",
               "а «берлин» стоит" not in third.stdout, third.stdout[:600])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 43 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_insights_brick()
    check_candidate_skip()
    check_line_skip()
    check_hypothesis_untouched()
    check_banner_e2e()
