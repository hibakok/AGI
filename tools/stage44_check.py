# -*- coding: utf-8 -*-
"""Проверки этапа 44 (тихий пересмотр на прощании): самостоятельная
работа в фоне — шаг 5 (уровень 9 «Глобальных планов»).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage27_check.py. Способность этапа: прощаясь, Агни тихо
пересматривает накопленные факты — за встречу пользователь мог научить
новое, и в нём могла накопиться новая закономерность (кандидат-факт,
этапы 41–43); нашлась — звучит одной строкой рядом с итогом пробелов
(после него: пробелы важнее гипотез), и показанное слово запоминается
(анти-повтор, этап 43). Зон нет и закономерности нет — прощание чистое;
второе «пока» — просто прощание.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, mind_reply, repl_learn, run_program


def _facts_state():
    """Состояние примера: список городов и признаки двух соседей."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("города", "москва париж берлин")
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    return state


def check_insight_brick() -> None:
    """Кирпичик parting_insight: тихий пересмотр фактов или молчание.

    Фактов-закономерностей нет — пустая строка (пересмотр честно
    молчит). Закономерность есть — строка кандидата (тот же текст,
    что в баннере), показанное слово запоминается: второй пересмотр
    молчит (анти-повтор, этап 43).
    """
    from agi.console import repl
    from agi.core.state import AppState

    empty = repl.parting_insight(AppState(ram=True))
    expect("пересмотр: закономерностей нет — молчание", empty == "", empty)

    state = _facts_state()
    line = repl.parting_insight(state)
    expect("пересмотр: новая закономерность — строкой кандидата",
           "Я заметил закономерность" in line
           and "запомни берлин = столица …" in line, line)
    expect("пересмотр: показанное слово запомнено",
           state.insights.known("берлин"), str(state.insights.words()))
    expect("пересмотр: второй пересмотр молчит (анти-повтор)",
           repl.parting_insight(state) == "", "")


def check_farewell_path() -> None:
    """Путь живой реплики: прощание несёт тихий пересмотр один раз.

    Зон нет, а факты накопили закономерность — «пока» звучит с итогом
    пересмотра (счётчик «итог прощания» срабатывает и от него).
    Пробелы есть и закономерность есть — обе строки, пробел раньше
    (порядок баннера: пробелы важнее гипотез). Второе «пока» — без
    пересмотра. Чужая фраза не меняется.
    """
    from agi.console import repl
    from agi.core import mind

    state = _facts_state()
    reply, reason, _ = mind.think_with_source("пока", state)
    once = repl.parting_hint(reply, reason, state)
    expect("путь: прощание несёт тихий пересмотр",
           once.startswith("До встречи!")
           and "Я заметил закономерность" in once
           and "запомни берлин = столица …" in once, once[-300:])

    both = _facts_state()
    repl_learn("сколько стоит кофе", both)
    repl_learn("где купить кофе", both)
    reply, reason, _ = mind.think_with_source("пока", both)
    together = repl.parting_hint(reply, reason, both)
    gap_at = together.find("Кстати, напоследок")
    fact_at = together.find("Я заметил закономерность")
    expect("путь: пробел раньше гипотезы (порядок баннера)",
           0 < gap_at < fact_at, "пробел: {}, гипотеза: {}"
           .format(gap_at, fact_at))
    expect("путь: обе строки при пробеле и закономерности",
           gap_at != -1 and fact_at != -1, together[-300:])

    twice = repl.parting_hint(reply, reason, both)
    expect("путь: второе «пока» — без пересмотра",
           twice == reply and "закономерность" not in twice, twice[-200:])
    foreign = repl.parting_hint("ответ", "ваш урок «что угодно»", both)
    expect("путь: не прощание — ответ не меняется",
           foreign == "ответ", foreign)

    clean = repl.parting_hint("До встречи!",
                              "врождённый рефлекс «прощание»",
                              _facts_state_with_insight())
    expect("путь: кандидат уже звучал — прощание чистое",
           clean == "До встречи!", clean)


def _facts_state_with_insight():
    """Состояние, где кандидат уже поднят и запомнен (анти-повтор)."""
    state = _facts_state()
    state.insights.note("берлин")
    return state


def check_farewell_e2e() -> None:
    """Сквозная проверка (этап 44): тихий пересмотр в живом прощании.

    За встречу пользователь научил фактам с закономерностью — «пока»
    звучит с тихим пересмотром, а слово записывается в data/insights.json.
    Во второй встрече ни новых фактов, ни повторов — «пока» чистое.
    """
    import json
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage44_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        first = run_program(
            "запомни города = москва париж берлин\n"
            "запомни москва = столица россии\n"
            "запомни париж = столица франции\n"
            "пока\nвыход\n")
        expect("сквозная: живой запуск прошёл чисто",
               first.returncode == 0, first.stderr.strip()[:200])
        expect("сквозная: тихий пересмотр в живом прощании",
               "Я заметил закономерность" in first.stdout
               and "запомни берлин = столица …" in first.stdout,
               first.stdout[-500:])
        with open(os.path.join(folder, "insights.json"),
                  encoding="utf-8") as file:
            remembered = json.load(file)
        expect("сквозная: слово пересмотра записано",
               "берлин" in remembered, str(remembered))

        second = run_program("пока\nвыход\n")
        expect("сквозная: без новых фактов прощание чистое",
               "Я заметил закономерность" not in second.stdout,
               second.stdout[-500:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def check_insight_question_alive() -> None:
    """Пересмотр не трогает вопрос: гипотеза по слову жива как раньше."""
    state = _facts_state()
    text = mind_reply(state, "что такое берлин")
    expect("вопрос: гипотеза по слову жива",
           "Вывод по аналогии" in text, text)


def run_all() -> None:
    """Все проверки этапа 44 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_insight_brick()
    check_farewell_path()
    check_insight_question_alive()
    check_farewell_e2e()
