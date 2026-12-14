#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 213 (автономная практика между встречами).

Ревизия 21 «Критического разбора» (11.12.2026, шестьдесят четвёртая
сессия, по коду): между встречами программа не росла — консолидация
журнала перечитывает прошлое, миры играются только по просьбе.
Требование цели 6 («саморазвитие без человека») не имело ни одного
механизма НОВОГО опыта без человека. Практика — первый: при старте
Агни сам играет серию в каждом мире реестра.

ЭТАП 216 (ревизия 22 разбора) правит этот модуль ТЕМ ЖЕ ШАГОМ, каким
снимает инвариант старта «старт НЕ кормит нейро-основу»: проверка
инвертирована — «старт кормит» стала НОВОЙ ГАРАНТИЕЙ (слова мира
и события тихих потоков растут от практики), инвариант концепций
жив как был (общие счётчики растут только от встречи). Тихая перемена
проверки — нарушение правила методики; правка объявлена здесь.

Что проверяется:

1. ПРАКТИКА: серия играется сама (число партий = SERIES × миры);
   ЭТАП 216: старт КОРМИТ нейро-основу (слова миров входят в модель,
   события тихих потоков растут — снятый инвариант стал гарантией);
   строка баннера честна;
2. ГРАНИЦА СТАРТА (жива, как была): практика НЕ пишет концепций
   (общие счётчики — летопись, тройки — растут от встречи с человеком,
   не от запуска), разговор об игре («поиграй») вписывает концепцию
   тем же кирпичиком;
3. БАННЕР: identity.intro печатает строку практики; пустая строка —
   не печатается (баннер не шумит);
4. ЧИСЛА: строки баннера говорят правду грамотно (падеж числительных);
5. ЖИВАЯ ПРОГРАММА: настоящий запуск — баннер показывает практику,
   опыт игрока переживает перезапуск (второй запуск играет дальше).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checklib import expect, flat, run_program

from agi.core import autonomy, identity
from agi.core.state import AppState
from agi.worlds import player as player_module, registry


def check_practice() -> None:
    """Практика: серия играется сама, старт КОРМИТ смысл (этап 216), строка честна."""
    state = AppState(ram=True)
    words_before = state.embed.words()
    games_before = state.player.games
    line = autonomy.practice(state)
    games_after = state.player.games
    worlds = len(registry.WORLDS)
    # Этап 270 (игра-эксперимент, намеренная смена поведения — та же
    # философия потолка): после серии Агни проверяет догадку о мире
    # парой партий (при находке): потолок стал «серия + пара
    # эксперимента» на мир. Обновлено тем же шагом, что и код этапа
    # (прецедент — обновление проверок 263 этапом 264).
    experiment_cap = 2 * worlds
    expect("практика: игр сыграно SERIES на каждый мир (+ пара эксперимента при находке)",
           player_module.SERIES * worlds
           <= games_after - games_before
           <= player_module.SERIES * worlds + experiment_cap,
           "было {}, стало {}, миров {}, потолок эксперимента {}".format(
               games_before, games_after, worlds, experiment_cap))
    expect("практика: старт кормит нейро-основу (гарантия этапа 216)",
           state.embed.words() > words_before
           and state.embed.sense_count() > 0
           and state.embed.knows("игра:ягода")
           and state.embed.resolve("ягода") == "игра:ягода",
           "слов было/стало: {}/{}, событий: {}, ягода={}".format(
               words_before, state.embed.words(),
               state.embed.sense_count(),
               state.embed.knows("игра:ягода")))
    expect("практика: изоляция — публичная геометрия речи чиста",
           len(state.embed.all_words()) == 0
           and state.embed.neighbors("мороз") is None,
           "публичных слов: {}".format(len(state.embed.all_words())))
    expect("практика: строка баннера говорит правду",
           line is not None and "сама сыграла" in line
           and "парти" in line, str(line))
    expect("практика: числа падежами честны",
           "1 партию" in line or "партии" in line or "партий" in line,
           str(line))


def check_concepts() -> None:
    """Граница: старт не трогает общие счётчики; разговор вписывает.

    Правило этапа 213: концепции при старте НЕ вписываются — общие
    счётчики (летопись, тройки) растут от ВСТРЕЧИ с человеком, свежая
    программа не врёт «я училась»; кандидат живёт в опыте игрока
    и вписывается первым же разговором об игре.
    """
    from agi.core import factkind
    from agi.console import repl

    state = AppState(ram=True)
    for _ in range(30):
        autonomy.practice(state)
        if state.player.best is not None:
            break
    expect("граница: старт не пишет концепций",
           state.memory.count_kind(factkind.GAME) == 0,
           str(state.memory.count_kind(factkind.GAME)))
    # Разговор об игре вписывает концепцию тем же кирпичиком
    # (потолок — 30 реплик: закономерность — не гарантия мира).
    talked = AppState(ram=True)
    found = False
    for _ in range(30):
        repl.turn("поиграй", talked)
        if talked.memory.count_kind(factkind.GAME) > 0:
            found = True
            break
    expect("граница: разговор вписывает концепцию", found,
           "концепция не нашлась за 30 серий разговора")


def check_banner() -> None:
    """Баннер: строка практики печатается; пустая — не шумит."""
    with_line = identity.intro(autonomy="Пока вас не было: сама сыграла.")
    expect("баннер: строка практики на месте",
           "Пока вас не было" in with_line)
    without = identity.intro()
    expect("баннер: пустая строка не печатается",
           "Пока вас не было" not in without)


def check_grammar() -> None:
    """Числа: склонение партий честно для 1, 2 и 5."""
    state = AppState(ram=True)
    # Проверяем формы напрямую: plural — общий кирпичик (passage).
    from agi.core.passage import plural
    expect("числа: 1 партию",
           plural(1, "партию", "партии", "партий") == "партию")
    expect("числа: 2 партии",
           plural(2, "партию", "партии", "партий") == "партии")
    expect("числа: 5 партий",
           plural(5, "партию", "партии", "партий") == "партий")
    expect("числа: 21 партию (второй десяток)",
           plural(21, "партию", "партии", "партий") == "партию")


def check_live_program() -> None:
    """Живая программа: баннер показывает практику, опыт переживает запуск."""
    folder = tempfile.mkdtemp(prefix="agi_stage213_")
    env = dict(os.environ, AGI_DATA=folder, PYTHONIOENCODING="utf-8")
    import subprocess

    try:
        first = subprocess.run(
            [sys.executable, "-m", "agi"], input="выход\n",
            capture_output=True, encoding="utf-8", errors="replace",
            timeout=60, env=env, cwd=str(Path(__file__).resolve().parent.parent))
        expect("запуск: баннер показывает автономную практику",
               "сама сыграла" in first.stdout,
               first.stdout[:200])
        expect("запуск: старт чистый", first.returncode == 0,
               first.stderr[:200])
        # Второй запуск: практика продолжается (сама играет снова —
        # опыт пережил перезапуск, число партий честно то же).
        second = subprocess.run(
            [sys.executable, "-m", "agi"], input="выход\n",
            capture_output=True, encoding="utf-8", errors="replace",
            timeout=60, env=env, cwd=str(Path(__file__).resolve().parent.parent))
        expect("запуск: практика живёт между запусками",
               "сама сыграла" in second.stdout
               and "в мирах-испытателях" in second.stdout,
               second.stdout[:200])
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Прогоняет проверки этапа 213 (автономная практика)."""
    check_practice()
    check_concepts()
    check_banner()
    check_grammar()
    check_live_program()
