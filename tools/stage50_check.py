# -*- coding: utf-8 -*-
"""Проверки этапа 50 (откат при опровержении): ступень R1 — шаг 2.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage49_check.py. Способность этапа: вывод обязан уметь быть
отвергнутым — «неправда» откатывает последний вывод и запоминает
контрпример; «запомни» поверх вывода другим значением — тоже
опровержение; подтверждение (тем же значением) контрпримером
не становится; контрпример не поднимается ни выводом, ни кандидатом
(вывод не упрямится).
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def _committed_state():
    """Состояние примера: вывод «берлин = столица» уже вписан (этап 49)."""
    from agi.core import analogy
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("города", "москва париж берлин рим")
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    state.memory.set_fact("рим", "столица италии")
    analogy.commit(state.memory, "берлин")
    return state


def check_notruth_command() -> None:
    """Команда «неправда»: откат вывода, контрпример, честность."""
    from agi.console import commands, repl
    from agi.core import mind

    state = _committed_state()
    # Живой путь реплики: think + note_answer (last_reason пишет цикл
    # диалога, не мышление — как в repl.run).
    _reply, reason, confidence = mind.think_with_source("что такое берлин", state)
    repl.note_answer(reason, confidence, state)
    reply = commands.try_handle("неправда", state)
    expect("неправда: вывод откатан",
           "откатываю" in reply and state.memory.get_fact("берлин") is None,
           str(reply))
    expect("неправда: контрпример запомнен",
           state.counterexamples.known("берлин")
           and state.counterexamples.count() == 1, "")
    expect("неправда: счётчик откатов вырос",
           state.counters.value("откаты выводов") == 1, "")
    # Не вывод — честное «не мой вывод», факт пользователя не тронут.
    fresh = _committed_state()
    fresh.last_reason = None
    honest = commands.try_handle("неправда", fresh)
    expect("неправда: без вывода — честное «не мой вывод»",
           "не мой вывод" in honest
           and fresh.memory.get_fact("берлин") == "столица", str(honest))


def check_no_stubborn() -> None:
    """Вывод не упрямится: контрпример не поднимается ни выводом, ни кандидатом."""
    from agi.core import analogy, mind

    state = _committed_state()
    from agi.console import commands, repl
    _reply, reason, confidence = mind.think_with_source("что такое берлин", state)
    repl.note_answer(reason, confidence, state)
    commands.try_handle("неправда", state)
    # Повторный вопрос: ни вывода, ни гипотезы-кандидата по слову.
    reply, reason, confidence = mind.think_with_source("что такое берлин", state)
    expect("откат: вывод не вписывается снова",
           state.memory.get_fact("берлин") is None, "")
    expect("откат: гипотеза по фразе молчит (контрпример)",
           analogy.phrase_reply("что такое берлин", state.memory,
                                exclude=state.counterexamples.words())
           is None, "")


def check_remember_overwrite() -> None:
    """«запомни» поверх вывода другим значением — опровержение."""
    from agi.console import commands

    state = _committed_state()
    reply = commands.try_handle("запомни берлин = город на шпрее", state)
    expect("перезапись: вывод стал фактом пользователя",
           state.memory.get_fact("берлин") == "город на шпрее"
           and state.memory.kind("берлин") == "факт", str(reply))
    expect("перезапись: контрпример запомнен",
           state.counterexamples.known("берлин"), "")
    expect("перезапись: ответ честно называет откат",
           "откатан" in reply, str(reply))
    # Подтверждение тем же значением — не контрпример.
    confirm = _committed_state()
    commands.try_handle("запомни берлин = столица", confirm)
    expect("подтверждение: контрпримера нет",
           not confirm.counterexamples.known("берлин"), "")


def check_rollback_e2e() -> None:
    """Сквозная проверка (этап 50): живой диалог с откатом вывода."""
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage50_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "запомни города = москва париж берлин рим\n"
            "запомни москва = столица россии\n"
            "запомни париж = столица франции\n"
            "запомни рим = столица италии\n"
            "что такое берлин\n"
            "неправда\n"
            "что такое берлин\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: вывод был",
               "Я вывел это сам" in live.stdout, live.stdout[-400:])
        expect("сквозная: «неправда» откатила",
               "откатываю" in live.stdout, live.stdout[-400:])
        expect("сквозная: после отката вывод не повторяется",
               live.stdout.count("Я вывел это сам") == 1,
               live.stdout[-400:])
        # Контрпример пережил перезапуск: вывод не возвращается.
        again = run_program("что такое берлин\nвыход\n")
        expect("сквозная: контрпример пережил перезапуск",
               "Я вывел это сам" not in again.stdout,
               again.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 50 — одной строкой для tools/selfcheck.py."""
    check_notruth_command()
    check_no_stubborn()
    check_remember_overwrite()
    check_rollback_e2e()
