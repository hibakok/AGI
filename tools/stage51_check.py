# -*- coding: utf-8 -*-
"""Проверки этапа 51 (учёба на поправках): ступень R1 — шаг 3.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage50_check.py. Способность этапа: серия опровержений одного
вида выводов понижает к нему доверие — признак с числом отвергнутых
выводов >= COOL_AFTER больше не порождает вписываний (только показ
кандидата), а «статус» честно называет остывший признак.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def _peers_state():
    """Состояние примера: три соседа «столицы» и два слова без факта."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("города", "москва париж берлин рим прага")
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    state.memory.set_fact("рим", "столица италии")
    return state


def check_cooling_brick() -> None:
    """Кирпичик остывания: два отката по признаку — вписывание молчит."""
    from agi.core import analogy

    # До отката: три соседа — порог доказательности достигнут.
    fresh = _peers_state()
    expect("остывание: до отката вывод вписывается",
           analogy.commit_word(fresh.memory, "берлин",
                               rejected=fresh.counterexamples.feature_count)
           is not None, "")

    # Два отката по признаку «столица» — признак остыл.
    cooled = _peers_state()
    cooled.counterexamples.note("берлин", "столица")
    cooled.counterexamples.note("прага", "столица")
    expect("остывание: порог COOL_AFTER = 2",
           analogy.COOL_AFTER == 2, "")
    expect("остывание: два отката глушат вписывание",
           analogy.commit_word(cooled.memory, "берлин",
                               exclude=cooled.counterexamples.words(),
                               rejected=cooled.counterexamples.feature_count)
           is None, "")
    # Показ кандидата жив: остывание касается только вписываний,
    # гипотеза (зовущая научить) продолжает работать — только не
    # по словам-контрпримерам (exclude), а по новым словам списка.
    expect("остывание: счётчик признака честно считает",
           cooled.counterexamples.feature_count("столица") == 2, "")
    expect("остывание: чужой признак не остыл",
           cooled.counterexamples.feature_count("планета") == 0, "")


def check_reconsider_coolead() -> None:
    """Пересмотр уважает остывание: кандидат показан, вывод не вписан."""
    from agi.core import analogy
    from agi.core.state import AppState

    state = _peers_state()
    state.counterexamples.note("берлин", "столица")
    state.counterexamples.note("прага", "столица")
    # Убираем слова-контрпримеры из списка, чтобы кандидат искался
    # по свежим словам (прага уже контрпример — исключается exclude).
    state.memory.set_fact("города", "москва париж рим вена")
    line = analogy.reconsider(state, skip=set())
    expect("пересмотр: остывший признак не вписан",
           state.memory.count_kind("вывод") == 0, str(line))
    expect("пересмотр: кандидат показан (или честно пуст)",
           isinstance(line, str), "")


def check_status_line() -> None:
    """«Статус» честно называет остывший признак."""
    from agi.console import commands

    state = _peers_state()
    reply = commands.try_handle("статус", state)
    expect("статус: без остывших — строка не шумит",
           "ошибался" not in reply, reply[-200:])
    state.counterexamples.note("берлин", "столица")
    state.counterexamples.note("прага", "столица")
    reply = commands.try_handle("статус", state)
    expect("статус: остывший признак назван",
           "признак «столица» ошибался 2 раза — предлагаю, "
           "но не делаю выводов сам" in reply, reply[-300:])
    # Один отказ — ещё не остывание: строка не появляется.
    single = _peers_state()
    single.counterexamples.note("берлин", "столица")
    reply = commands.try_handle("статус", single)
    expect("статус: один отказ — не остывание",
           "ошибался" not in reply, reply[-200:])


def check_cooling_e2e() -> None:
    """Сквозная проверка (этап 51): поправки учат осторожности."""
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage51_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "запомни города = москва париж берлин рим прага\n"
            "запомни москва = столица россии\n"
            "запомни париж = столица франции\n"
            "запомни рим = столица италии\n"
            "что такое берлин\n"
            "неправда\n"
            "что такое прага\n"
            "неправда\n"
            "что такое вена\n"
            "статус\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: первый вывод был",
               "Я вывел это сам" in live.stdout, live.stdout[-400:])
        expect("сквозная: остывший признак назван в статусе",
               "ошибался 2 раза" in live.stdout, live.stdout[-400:])
        # После двух откатов третьего вывода («вена») быть не должно:
        # оба вывода уже прозвучали до отката, нового вписывания нет.
        expect("сквозная: после остывания выводов больше нет",
               live.stdout.count("Я вывел это сам") == 2,
               live.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 51 — одной строкой для tools/selfcheck.py."""
    check_cooling_brick()
    check_reconsider_coolead()
    check_status_line()
    check_cooling_e2e()
