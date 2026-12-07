# -*- coding: utf-8 -*-
"""Проверки этапа 139 (ступень R20 — шаг 1: мера петли).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage135_check.py — tools/stage138_check.py. Первый шаг ступени
R20 «Рекурсивное самоулучшение» (docs/Лестница AGI.md, этаж 7
«Сингулярность»): измеримая прокси петли — обороты на встречу
и время «находка → правка» — становятся числом. Что проверяется:

1. ЖУРНАЛ ЧЕСТЕН: цикл записи → чтения, потолок оборотов, битый
   файл — пустой журнал (не падение), отрицательные возрасты
   не читаются, возраст пишется только известный;
2. ПЕТЛЯ ЗНАНИЯ: зона закрывается знанием из разговора — оборот
   пишется, счётчик зон честнее числа событий (2 зоны — один оборот);
3. ПЕТЛЯ ЦЕЛИ: постановка (goal_opened) и закрытие (goals_closed)
   пишут оборот с возрастом; цель без метки — оборот без возраста;
4. ПЕТЛЯ СПОСОБНОСТИ: спрос копится (demand), принятие чертежа
   из знания (countlearn: «посчитай гласные») замыкает оборот
   с возрастом; врождённый чертёж («римские числа») — оборот
   без возраста, спрос не выдумывается;
5. ЖИВОЙ ОБОРОТ: настоящий путь реплики (checklib.repl_turn)
   пишет обороты сам — знание из разговора замыкает петлю зоны;
6. ВОПРОС О СЕБЕ: «как быстро ты самоулучшаешься» отвечает числами
   журнала (живое мышление), пустой журнал — честное «не замкнулась»;
7. ЖИВАЯ ПРОГРАММА: сквозной запуск «python -m agi» — оборот
   переживает перезапуск файлом data/loopmeter.json, вопрос отвечает
   по журналу, «статус» несёт строку оборотов.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, mind_reply, repl_turn


def check_journal() -> None:
    """Журнал честен: цикл, потолок, битый файл, возраст."""
    from agi.core.loopmeter import LoopMeter

    # Пустой журнал молчит: ни оборотов, ни строк «статуса».
    empty = LoopMeter()
    ok = empty.count() == 0 and empty.lines() == []
    ok = ok and empty.average_age() is None and empty.meets() == []
    # Оборот с возрастом и без: неизвестное не выдумывается.
    # Этап 145 (R20 — шаг 3): закрытие доносит возрасты зон списком;
    # две зоны без часа (пережили перезапуск) — оборот без возраста.
    card = LoopMeter()
    card.zones_closed([0.0, 0.0])
    card.goals_closed(["коралл"])
    ok = ok and card.count() == 2 and card.zones_total() == 2
    ok = ok and card.count_kind("знание") == 1 and card.count_kind("цель") == 1
    ok = ok and card.average_age() is None  # возрастов нет — не ноль
    # Цикл записи → чтения: файл честно переживает перезапуск.
    folder = tempfile.mkdtemp()
    path = Path(folder) / "loopmeter.json"
    try:
        first = LoopMeter(path=path)
        first.goal_opened("риф")
        first.zones_closed([0.0])
        again = LoopMeter(path=path)
        ok = ok and again.count() == 1 and again.zones_total() == 1
        ok = ok and again.count_kind("знание") == 1
        # Метка постановки пережила перезапуск: закрытие пишет возраст.
        again.goals_closed(["риф"])
        ages = [one[3] for one in again.turns() if one[1] == "цель"]
        ok = ok and len(ages) == 1 and ages[0] > 0
        # Битый файл — пустой журнал (не падение).
        path.write_text("{битый", encoding="utf-8")
        ok = ok and LoopMeter(path=path).count() == 0
        # Чужой формат: отрицательные возрасты не читаются.
        path.write_text(json.dumps(
            {"обороты": [["м", "знание", "чужое", -5.0]]}),
            encoding="utf-8")
        broken = LoopMeter(path=path)
        ok = ok and broken.count() == 1 and broken.turns()[0][3] == 0.0
        # Потолок оборотов: чужой миллион читается первыми.
        many = {"обороты": [["м{}", i, "знание", "зона".format(i), 1.0]
                            for i in range(1000)]}
        path.write_text(json.dumps(many), encoding="utf-8")
        ok = ok and LoopMeter(path=path).count() <= 500
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    expect("мера петли: журнал честен", ok,
           "цикл, потолок, битый файл, возраст только известный")


def check_zone_loop() -> None:
    """Петля знания: зона закрылась знанием из разговора — оборот."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply = repl_turn("что такое коралл", state)
    ok = state.loopmeter.count() == 0  # зона родилась — петля не замкнута
    reply = repl_turn("коралл это морской полип", state)
    ok = ok and "закрыло 1" in reply
    ok = ok and state.loopmeter.count() == 1
    ok = ok and state.loopmeter.count_kind("знание") == 1
    ok = ok and state.loopmeter.zones_total() == 1
    # Вторая зона тем же знанием: событие одно, честный счёт зон — 2.
    state2 = AppState(ram=True)
    repl_turn("что такое коралл", state2)
    repl_turn("опиши коралл", state2)
    reply2 = repl_turn("коралл это морской полип", state2)
    ok = ok and "2 слепые зоны" in reply2
    ok = ok and state2.loopmeter.count() == 1  # оборот один
    ok = ok and state2.loopmeter.zones_total() == 2  # зон две
    expect("мера петли: петля знания", ok,
           "оборот один, счётчик зон честнее событий")


def check_goal_loop() -> None:
    """Петля цели: постановка и закрытие пишут оборот с возрастом."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Постановка цели прямо (как owngoals.set_goal при старте).
    ok = state.owngoals.set_goal("коралл", 2)
    ok = ok and state.loopmeter.count() == 0  # цель открыта — не оборот
    # Закрытие знанием: оборот с возрастом (постановка известна).
    from agi.core import mind

    mind.think("коралл это морской полип", state)
    closed = state.owngoals.close_learned(state.memory)
    ok = ok and closed == ["коралл"]
    ok = ok and state.loopmeter.count_kind("цель") == 1
    ages = [one[3] for one in state.loopmeter.turns() if one[1] == "цель"]
    ok = ok and len(ages) == 1 and ages[0] > 0
    # Цель без метки постановки (чужой файл): оборот без возраста.
    state2 = AppState(ram=True)
    state2.owngoals.set_goal("риф", 2)
    state2.loopmeter._goal_marks.clear()  # метку унес потолок/чужой файл
    mind.think("риф это скала в море", state2)
    state2.owngoals.close_learned(state2.memory)
    ages2 = [one[3] for one in state2.loopmeter.turns() if one[1] == "цель"]
    ok = ok and len(ages2) == 1 and ages2[0] == 0.0
    expect("мера петли: петля цели", ok,
           "возраст от постановки до закрытия, без метки — честно без")


def check_skill_loop() -> None:
    """Петля способности: спрос → кирпичик из знания — оборот с возрастом."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Спрос копится (начало петли), знание-список замыкает её принятием.
    repl_turn("посчитай гласные в слове мир", state)
    ok = state.loopmeter.count() == 0  # спрос — не оборот
    repl_turn("гласные это а е ё и о у ы э ю я", state)
    reply = repl_turn("посчитай гласные в слове мир", state)
    ok = ok and "гласные" in reply and "сам" in reply
    ok = ok and state.loopmeter.count_kind("способность") == 1
    ages = [one[3] for one in state.loopmeter.turns()
            if one[1] == "способность"]
    ok = ok and len(ages) == 1 and ages[0] > 0  # спрос был — возраст есть
    # Врождённый чертёж («римские числа»): спрос не копился — оборот
    # без возраста, возраст не выдумывается.
    state2 = AppState(ram=True)
    reply2 = repl_turn("считай римские числа", state2)
    ok = ok and "римские числа" in reply2
    ok = ok and state2.loopmeter.count_kind("способность") == 1
    ages2 = [one[3] for one in state2.loopmeter.turns()
             if one[1] == "способность"]
    ok = ok and len(ages2) == 1 and ages2[0] == 0.0
    expect("мера петли: петля способности", ok,
           "спрос → кирпичик с возрастом; врождённый — честно без")


def check_live_reply() -> None:
    """Вопрос о скорости петли: числа журнала живым мышлением."""
    from agi.core.state import AppState

    # Пустой журнал — честное «не замкнулась» с путём.
    bare = AppState(ram=True)
    answer = mind_reply(bare, "как быстро ты самоулучшаешься")
    ok = "не замкнулась" in answer
    # Наполненный журнал — числа и последние обороты.
    state = AppState(ram=True)
    repl_turn("что такое коралл", state)
    repl_turn("коралл это морской полип", state)
    answer2 = mind_reply(state, "а как быстро ты самоулучшаешься сейчас")
    ok = ok and "замкнулась 1 оборот" in answer2 and "знание закрыло" in answer2
    ok = ok and "Последние обороты" in answer2
    # Чужой хвост — не вопрос о петле (честный отказ).
    answer3 = mind_reply(state, "как быстро ты самоулучшаешься в шахматы")
    ok = ok and "замкнулась" not in answer3
    expect("мера петли: вопрос о скорости", ok,
           "пустой журнал честен, полный — числами")


def check_live_program() -> None:
    """Живая программа: оборот переживает перезапуск файлом."""
    from checklib import isolated_data_dir, run_program

    data = isolated_data_dir()
    env = dict(os.environ, AGI_DATA=data, PYTHONIOENCODING="utf-8")
    try:
        first = run_program(
            "что такое коралл\nкоралл это морской полип\nкак быстро ты "
            "самоулучшаешься\nвыход\n").stdout
        ok = "Услышал и запомнил" in first and "замкнулась 1 оборот" in first
        path = Path(data) / "loopmeter.json"
        ok = ok and path.exists()
        second = run_program(
            "как быстро ты самоулучшаешься\nстатус\nвыход\n").stdout
        ok = ok and "замкнулась 1 оборот" in second
        ok = ok and "оборотов петли самоулучшения: 1" in second
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("мера петли: живая программа", ok,
           "оборот переживает перезапуск, статус несёт строку")


def run_all() -> None:
    """Открывает проверки этапа 139 одной функцией (прецедент — этапы)."""
    check_journal()
    check_zone_loop()
    check_goal_loop()
    check_skill_loop()
    check_live_reply()
    check_live_program()
