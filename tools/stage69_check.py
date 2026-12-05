# -*- coding: utf-8 -*-
"""Проверки этапа 69 (знание из потока закрывает зоны + команды объявлены
устаревшими: ступень R5 — взятие).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage67_check.py. Способность этапа — последние два куска ступени
R5 «Обучение из потока»: (1) знание из потока закрывает слепые зоны —
выслушанное определение, извлечённый текст и даже собственный вывод
закрывают фразы, которые раньше были без ответа, сразу, честным числом
в ответе (не дожидаясь гигиены следующего запуска); (2) команды
обучения объявлены устаревшими — «помощь» честно говорит, что главный
путь знания теперь поток (сказанное определение и вставленный текст),
а команды темы «Обучение» — псевдонимы удобства. Запускается всё
вместе: python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile

from checklib import expect, repl_learn, run_program


def check_zones_closed_by_talk() -> None:
    """Выслушанное определение закрывает зону сразу (живой путь)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.gaps.note("что такое токио")
    reply, reason, _confidence = repl_learn(
        "токио это столица японии", state)
    expect("зоны: выслушанное закрыло зону",
           "Новое знание закрыло 1 слепую зону." in reply, reply[:200])
    expect("зоны: зоны в памяти больше нет",
           state.gaps.count() == 0, str(state.gaps.items()))
    expect("зоны: причина — знание из разговора",
           reason.startswith("из разговора"), reason)


def check_zones_closed_by_text() -> None:
    """Извлечённый из текста факт закрывает зону сразу."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.gaps.note("что такое токио")
    state.gaps.note("что такое париж")
    reply, reason, _confidence = repl_learn(
        "Токио — это столица Японии. Париж — это столица Франции.", state)
    expect("зоны: текст закрыл обе зоны",
           "Новое знание закрыло 2 слепые зоны." in reply, reply[:250])
    expect("зоны: обе зоны ушли",
           state.gaps.count() == 0, str(state.gaps.items()))
    expect("зоны: причина — из вашего текста",
           reason.startswith("из вашего текста"), reason)


def check_zones_closed_by_inference() -> None:
    """Вывод пишет знание, но зона живёт до факта; подтверждение закрывает.

    Честная граница (этап 49): вписанный вывод отвечает, но знание
    ещё не факт — фраза остаётся зоной до подтверждения. Подтверждение
    потоком («лондон это город», сказанное без команды) делает знание
    фактом (этап 57) — и только теперь зона закрывается (этап 69):
    закрывает знание, а не догадка о нём.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Список с тремя соседями одного признака: вопрос о четвёртом слове
    # сам вписывает вывод (analogy.commit, этап 49).
    state.memory.set_fact("города", "москва париж берлин лондон")
    state.memory.set_fact("москва это город", "город")
    state.memory.set_fact("париж это город", "город")
    state.memory.set_fact("берлин это город", "город")
    state.gaps.note("что такое лондон")
    reply, _reason, _confidence = repl_learn("что такое лондон", state)
    expect("вывод: отвечает, но зона честно живёт",
           "Я вывел это сам" in reply and state.gaps.count() == 1
           and "Новое знание закрыло" not in reply, reply[:150])
    confirmed = repl_learn("лондон это город", state)
    expect("вывод: подтверждение потоком закрыло зону",
           "Новое знание закрыло 1 слепую зону." in confirmed[0]
           and state.gaps.count() == 0, confirmed[0][:250])


def check_no_write_no_close() -> None:
    """Без нового знания зоны не трогаются (версия памяти не менялась)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.gaps.note("что такое токио")
    reply, _reason, _confidence = repl_learn("привет", state)
    expect("зоны: без знания — без закрытия",
           "Новое знание закрыло" not in reply
           and state.gaps.count() == 1, reply[:120])


def check_help_deprecation() -> None:
    """«Помощь» объявляет команды обучения устаревшими (этап 69, R5)."""
    from agi.console import commands

    topic = commands.help_text("обучение")
    expect("справка: тема «Обучение» объявляет поток главным",
           "Учить можно и без команд" in topic
           and "знание извлечётся само" in topic, topic[:200])
    expect("справка: псевдоним назван псевдонимом",
           "псевдонимы удобства" in topic, topic[:300])
    full = commands.help_text()
    expect("справка: полная справка несёт то же объявление",
           "Учить можно и без команд" in full, "")
    memory_topic = commands.help_text("память")
    expect("справка: чужая тема без объявления",
           "Учить можно и без команд" not in memory_topic, "")
    expect("справка: все видимые команды по-прежнему перечислены",
           all(command.names[0] in full for command in commands.COMMANDS
               if not command.deprecated), "")
    # Этап 125 (уровень 7, шаг 3 — из справки): устаревшие псевдонимы
    # обучения скрыты, но команда остаётся рабочей (привычка не ломается).
    expect("справка: устаревшие псевдонимы обучения скрыты (этап 125)",
           "— запомни" not in full and "— научи" not in full, "")


def check_e2e() -> None:
    """Сквозная проверка (этап 69): зоны закрываются потоком живым запуском."""
    folder = tempfile.mkdtemp(prefix="agi_stage69_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "что такое токио\n"
            "Токио — это столица Японии. Токио очень красив.\n"
            "помощь обучение\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: вопрос без знания оставил зону",
               "чему научиться" in live.stdout, live.stdout[-600:])
        expect("сквозная: текст закрыл зону сразу",
               "Новое знание закрыло 1 слепую зону." in live.stdout,
               live.stdout[-500:])
        expect("сквозная: справка объявляет поток главным",
               "Учить можно и без команд" in live.stdout, live.stdout[-500:])
        # Перезапуск: закрытая зона не возвращается (gaps.json без неё).
        again = run_program("чему научиться\nвыход\n")
        expect("сквозная: закрытая зона не вернулась",
               "что такое токио" not in again.stdout, again.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 69 — одной строкой для tools/selfcheck.py."""
    check_zones_closed_by_talk()
    check_zones_closed_by_text()
    check_zones_closed_by_inference()
    check_no_write_no_close()
    check_help_deprecation()
    check_e2e()
