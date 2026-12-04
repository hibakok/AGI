# -*- coding: utf-8 -*-
"""Проверки этапа 41 (кандидат-факт при старте): рефлексия между встречами.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage33_check.py. Способность этапа (уровень 9 «Глобальных
планов», самоулучшение изнутри): при старте Агни сам пересматривает
накопленные факты — если слово без факта стоит в списке с соседями
одного признака («города = москва париж берлин» + «москва = столица
росии», «париж = столица франции»), баннер сам предлагает гипотезу
«возможно, и берлин — столица?» без вопроса пользователя. Гипотеза
не знание: она зовёт научить; научили — кандидат исчезает сам.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import time

from checklib import expect, flat, run_program


def _cities_state():
    """Состояние примера: список городов и признаки двух соседей."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("города", "москва париж берлин")
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    return state


def check_groups_brick() -> None:
    """Кирпичик _groups: соседи с фактами, сгруппированные по признаку.

    Слово-хозяин (skip) в соседи не попадает; сосед без факта — мимо;
    повторы соседей не считаются; группа живёт по первому слову
    значения факта соседа.
    """
    from agi.core import analogy

    state = _cities_state()
    groups = analogy._groups(state.memory, ["москва", "париж", "берлин"],
                             "берлин")
    expect("группы: соседи с фактами по первому слову значения",
           groups == {"столица": [("москва", "столица россии"),
                                  ("париж", "столица франции")]},
           str(groups))
    empty = analogy._groups(state.memory, ["берлин"], "берлин")
    expect("группы: слово без факта — не сосед", empty == {}, str(empty))


def check_candidate_brick() -> None:
    """Кирпичик candidate: первая закономерность списков / None.

    Слово без факта в списке с двумя соседями одного признака —
    найдено; у слова появился факт — кандидат исчезает сам; сосед
    один — не закономерность; признак из служебных слов одних —
    честно None; пустая память — None; порядок устойчив от запуска
    к запуску.
    """
    from agi.core import analogy
    from agi.core.memory import Memory
    from agi.core.state import AppState

    state = _cities_state()
    expect("кандидат: слово без факта с соседями одного признака",
           analogy.candidate(state.memory)
           == ("берлин", "столица", ["москва", "париж"],
               "города", "москва париж берлин"), "")

    taught = _cities_state()
    taught.memory.set_fact("берлин", "столица германии")
    expect("кандидат: научили — исчез сам",
           analogy.candidate(taught.memory) is None, "")

    one = AppState(ram=True)
    one.memory.set_fact("города", "москва берлин")
    one.memory.set_fact("москва", "столица россии")
    expect("кандидат: один сосед — не закономерность",
           analogy.candidate(one.memory) is None, "")

    stop = AppState(ram=True)
    stop.memory.set_fact("места", "москва париж берлин")
    stop.memory.set_fact("москва", "в центре")
    stop.memory.set_fact("париж", "в округе")
    expect("кандидат: признак из служебных слов — честно None",
           analogy.candidate(stop.memory) is None, "")

    expect("кандидат: пустая память — None",
           analogy.candidate(Memory()) is None, "")

    again = analogy.candidate(state.memory)
    expect("кандидат: порядок устойчив от запуска к запуску",
           again == ("берлин", "столица", ["москва", "париж"],
                     "города", "москва париж берлин"), "")


def check_candidate_line() -> None:
    """Кирпичик candidate_line: текст баннера с честной гипотезой.

    Соседи, признак и источник названы; гипотеза зовёт научить;
    закономерностей нет — пустая строка (баннер не шумит).
    """
    from agi.core import review
    from agi.core.memory import Memory

    line = review.candidate_line(_cities_state().memory)
    expect("строка: соседи и признак названы",
           "«москва» и «париж»" in line and "признаком «столица»" in line,
           line)
    expect("строка: источник — факт пользователя",
           "«города = москва париж берлин»" in line, line)
    expect("строка: гипотеза зовёт научить",
           "берлин это столица" in line, line)
    expect("строка: без закономерностей — пустая",
           review.candidate_line(Memory()) == "", "")


def check_hypothesis_unchanged() -> None:
    """Рефакторинг этапа 41 не меняет вывод по аналогии (этапы 33–35)."""
    from agi.core import analogy

    state = _cities_state()
    found = analogy.hypothesis(state.memory, "берлин")
    expect("гипотеза: прежний результат после выноса _groups",
           found == ("столица", ["москва", "париж"],
                     "города", "москва париж берлин"), str(found))
    expect("гипотеза: у слова с фактом — None",
           analogy.hypothesis(state.memory, "москва") is None, "")


def check_speed() -> None:
    """Скорость пересмотра: сотни фактов — мгновенно (баннер не тормозит).

    300 фактов со списками — реалистичный потолок личной памяти;
    пересмотр должен укладываться в доли секунды, чтобы запуск
    оставался мгновенным (раздел 11 METHODOLOGY.md).
    """
    from agi.core import analogy
    from agi.core.state import AppState

    state = AppState(ram=True)
    for number in range(100):
        state.memory.set_fact("города {}".format(number),
                              "москва париж берлин{}".format(number))
        state.memory.set_fact("москва {}".format(number), "столица россии")
        state.memory.set_fact("париж {}".format(number), "столица франции")
    started = time.monotonic()
    analogy.candidate(state.memory)
    elapsed = time.monotonic() - started
    expect("скорость: 300 фактов — быстрее 0.5 с",
           elapsed < 0.5, "{:.3f} с".format(elapsed))


def check_banner_e2e() -> None:
    """Сквозная проверка (этап 41): кандидат-факт в баннере вживую.

    Пользователь однажды завёл список и факты о соседях — при следую-
    щем запуске Агни сам поднимает закономерность в баннере; научил —
    при следующем запуске кандидат исчез (пустой баннер не шумит).
    """
    import json
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage41_")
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
        live = run_program("выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        # Этап 94: баннер переносит длинные строки — проверка
        # содержания через flat (вёрстка проверке не мешает).
        shown = flat(live.stdout)
        expect("сквозная: кандидат-факт в баннере",
               "Я заметил закономерность" in shown
               and "«москва» и «париж»" in shown
               and "берлин это столица" in shown,
               live.stdout[:600])
        expect("сквозная: баннер не путает слово и признак",
               "а «берлин» стоит с ними в одном списке" in shown,
               live.stdout[:600])

        with open(os.path.join(folder, "memory.json"), "w",
                  encoding="utf-8") as file:
            json.dump({
                "города": "москва париж берлин",
                "москва": "столица россии",
                "париж": "столица франции",
                "берлин": "столица германии",
            }, file, ensure_ascii=False)
        taught = run_program("выход\n")
        expect("сквозная: научили — кандидат исчез из баннера",
               "закономерность" not in taught.stdout, taught.stdout[:600])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 41 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_groups_brick()
    check_candidate_brick()
    check_candidate_line()
    check_hypothesis_unchanged()
    check_speed()
    check_banner_e2e()
