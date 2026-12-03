# -*- coding: utf-8 -*-
"""Проверки этапа 62 (единый взгляд на факты): аналогия видит тройки.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage56_check.py. Способность этапа: факт о слове виден в любой
форме — и плоской парой («москва = столица россии»), и тройкой
(«москва это столица россии», этап 53) — единый кирпичик triples.
word_fact для feature, _groups, hypothesis и candidate аналогии.
До этапа вывод по аналогии видел только пары: сценарий R1 («что такое
берлин» после трёх соседей — свой вывод) проходил на парах, но молчал
на тройках. Сюда же — сценарий R1 на тройках целиком (вывод, «почему»,
откат «неправдой») и гигиена скорости (индекс субъектов). Запускается
всё вместе: python tools/selfcheck.py
"""
from __future__ import annotations

import time

from checklib import expect, repl_learn, run_program


def _state():
    """Состояние примера: список и тройки о соседях (сценарий R1 на тройках)."""
    from agi.core import triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("города", "москва париж берлин рим")
    triples.set_triple(state.memory, "москва", "столица россии")
    triples.set_triple(state.memory, "париж", "столица франции")
    triples.set_triple(state.memory, "рим", "столица италии")
    return state


def _state_pairs():
    """Состояние примера прежних пар (регресс: пары работают как раньше)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("города", "москва париж берлин рим")
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    state.memory.set_fact("рим", "столица латвии")
    return state


def check_word_fact_brick() -> None:
    """Кирпичик word_fact: факт о слове в любой форме, пара главнее."""
    from agi.core import triples
    from agi.core.state import AppState

    state = _state()
    expect("взгляд: тройка — тот же факт о слове",
           triples.word_fact(state.memory, "москва") == "столица россии", "")
    expect("взгляд: прямая пара главнее тройки",
           triples.word_fact(state.memory, "города")
           == "москва париж берлин рим", "")
    pairs = _state_pairs()
    expect("взгляд: пара — как раньше",
           triples.word_fact(pairs.memory, "москва") == "столица россии", "")
    expect("взгляд: слова без факта — None",
           triples.word_fact(state.memory, "берлин") is None
           and triples.word_fact(state.memory, "") is None, "")
    # Слово с фактом-тройкой видится имеющим факт — гипотеза и кандидат
    # его пропускают (вывод не спорит с готовым знанием).
    expect("взгляд: факт о слове с тройкой — не None",
           triples.word_fact(state.memory, "рим") == "столица италии", "")


def check_analogy_brick() -> None:
    """Кирпичики аналогии: соседи-тройки — свидетели, своё знание — барьер."""
    from agi.core import analogy, triples
    from agi.core.state import AppState

    state = _state()
    # feature: признак виден и из тройки (этап 62 — единый взгляд).
    expect("признак: тройка даёт признак соседа",
           analogy.feature(state.memory, "москва") == "столица", "")
    # hypothesis: соседи с тройками — свидетели закономерности
    # (до этапа 62 тройки были невидимы — гипотеза молчала).
    found = analogy.hypothesis(state.memory, "берлин")
    expect("гипотеза: соседи-тройки — свидетели",
           found is not None and found[0] == "столица"
           and sorted(found[1]) == ["москва", "париж", "рим"], str(found))
    # Слово с фактом-тройкой отвечает само — гипотеза его не занимается
    # (единый взгляд, а не только пары).
    expect("гипотеза: слово с тройкой — не дело гипотезы",
           analogy.hypothesis(state.memory, "рим") is None, "")
    # candidate: слово с тройкой не поднимается кандидатом (у него есть
    # факт — оно отвечает само); поднимается слово без факта (берлин).
    lifted = analogy.candidate(state.memory)
    expect("кандидат: слово с тройкой не поднимается, без факта — поднимается",
           lifted is not None and lifted[0] == "берлин"
           and lifted[1] == "столица", str(lifted))
    # Кандидат поднимает слово без факта и с меньшим числом соседей
    # (порог показа MIN_PEERS = 2) — тройки соседей видны.
    solo = AppState(ram=True)
    solo.memory.set_fact("города", "москва париж берлин")
    triples.set_triple(solo.memory, "москва", "столица россии")
    triples.set_triple(solo.memory, "париж", "столица франции")
    lifted_solo = analogy.candidate(solo.memory)
    expect("кандидат: закономерность двух троек поднимается",
           lifted_solo is not None and lifted_solo[0] == "берлин"
           and lifted_solo[1] == "столица", str(lifted_solo))


def check_commit_brick() -> None:
    """Кирпичик commit: сценарий R1 из находки сессии 0.56.0 — на тройках."""
    from agi.core import analogy

    # Находка сессии 0.56.0 (Наработки): три тройки соседей — commit
    # молчал; единый взгляд (этап 62) вписывает вывод.
    state = _state()
    found = analogy.commit(state.memory, "берлин")
    expect("вписывание: три тройки — вывод вписывается",
           found == ("берлин", "столица", 3), str(found))
    expect("вписывание: вывод — видом знания «вывод»",
           state.memory.kind("берлин") == "вывод", "")
    # Регресс: прежние пары работают как раньше.
    pairs = _state_pairs()
    found_pairs = analogy.commit(pairs.memory, "берлин")
    expect("вписывание: регресс пар — как раньше",
           found_pairs == ("берлин", "столица", 3), str(found_pairs))


def check_thinking() -> None:
    """Мышление: сценарий R1 на тройках — вывод, «почему», откат."""
    from agi.console import commands

    # Путь живой реплики (repl_learn — как в диалоге): только он заполняет
    # последний ответ для «почему» и «неправды».
    state = _state()
    reply, reason, confidence = repl_learn("что такое берлин", state)
    expect("мышление: вывод вписывается и отвечает на тройках",
           "Я вывел это сам (не факт): берлин = столица." in reply, reply)
    expect("мышление: причина — мой вывод по аналогии",
           reason.startswith("мой вывод по аналогии"), reason)
    expect("мышление: уверенность «не уверен»",
           confidence == "не уверен", confidence)
    # «почему» называет источник вывода.
    why = commands.try_handle("почему", state)
    expect("мышление: «почему» называет мой вывод",
           "мой вывод по аналогии: берлин = столица" in why, why)
    # Откат: «неправда» — вывод не упрямится, слово становится
    # контрпримером, повторный вопрос — честное незнание.
    commands.try_handle("неправда", state)
    again, _reason, _confidence = repl_learn("что такое берлин", state)
    expect("мышление: после «неправда» — честное незнание",
           "Я вывел это сам" not in again, again[:160])


def check_speed() -> None:
    """Скорость: сотни фактов — мгновенно (индекс субъектов, этап 62)."""
    from agi.core import analogy, triples
    from agi.core.state import AppState

    # 300 фактов со списками (как stage41_check), только факты соседей —
    # тройки: единый взгляд не просматривает все факты на каждое слово —
    # индекс субъектов троек кэшируется по версии памяти. До индекса
    # 300 фактов × 300 слов разбирались дольше половины секунды.
    state = AppState(ram=True)
    for number in range(100):
        state.memory.set_fact("города {}".format(number),
                              "москва париж берлин{}".format(number))
        triples.set_triple(state.memory,
                           "москва {}".format(number), "столица россии")
        triples.set_triple(state.memory,
                           "париж {}".format(number), "столица франции")
    started = time.monotonic()
    analogy.candidate(state.memory)
    elapsed = time.monotonic() - started
    expect("скорость: 300 фактов с тройками — быстрее 0.5 с",
           elapsed < 0.5, "{:.3f} с".format(elapsed))


def check_e2e() -> None:
    """Сквозная проверка (этап 62): сценарий R1 на тройках живым запуском."""
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage62_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "запомни города = москва париж берлин рим\n"
            "запомни москва это столица россии\n"
            "запомни париж это столица франции\n"
            "запомни рим это столица италии\n"
            "что такое берлин\n"
            "почему\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: вывод на тройках вписывается вживую",
               "Я вывел это сам (не факт): берлин = столица."
               in live.stdout, live.stdout[-600:])
        expect("сквозная: «почему» называет мой вывод по аналогии",
               "мой вывод по аналогии: берлин = столица" in live.stdout,
               live.stdout[-600:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 62 — одной строкой для tools/selfcheck.py."""
    check_word_fact_brick()
    check_analogy_brick()
    check_commit_brick()
    check_thinking()
    check_speed()
    check_e2e()
