# -*- coding: utf-8 -*-
"""Проверки этапа 116 (кем ты была [время] назад — R16: шаг 5).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage115_check.py. Способность ступени R16 (docs/Лестница
AGI.md, этаж 5 «Личность»): «вопрос «кем ты была полгода назад» —
точный ответ по автобиографии с разницей «чем стала»». Шаги 1–4
(этапы 112–115) дали мнение, перемену, опору и ценности; шаг 5
даёт календарную точку в автобиографии: «N встреч назад» честен,
когда встречи частые, — а «полгода назад» честен по часам,
каким бы редким ни был разговор.

Что проверяется (свежая тема «триммер»/«фуганок»/«рейсмус» —
слов нет ни в данных, ни в других проверках, правило свежей темы
с R12):

1. Разбор времени (asking_point): единицы (день/неделя/месяц/
   полгода/год), числа («2 месяца»), «полгода» — само количество,
   хвост «назад»/«тому назад» и без него, «N встреч назад» —
   НЕ календарь (обычная разница), чужие фразы — None.
2. Ядро (_meet_days_ago, _meet_by_days): честная арифметика
   календаря по меткам; точка — последняя встреча не ближе N
   дней; летопись моложе вопроса — самая ранняя с пометкой;
   метки без дат — честный None.
3. Диалог (ОЗУ, через mind): «кем ты была полгода назад» отвечает
   «тогда — теперь» с приближением, названным словами; обычная
   разница («какой ты была», «N встреч назад») не сломана;
   летопись пуста — честная пустота.
4. Живой запуск: встреча 1 (дата в прошлом — файл летописи
   пишется вручную с меткой 200 дней назад, как принесли данные
   со старой машины) + встреча 2 живая: вопрос «кем ты была
   полгода назад» называет старую встречу, её знания и рост
   с тех пор.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, flat, run_program

from agi.core import growth, selftime
from agi.core.bio import Bio
from agi.core.state import AppState


def check_time_asking() -> None:
    """Разбор времени: единицы, числа, хвосты, чужие фразы."""
    expect("время: полгода — 183 дня",
           selftime.asking_point("кем ты была полгода назад")
           == (183, "полгода назад"))
    expect("время: год без числа — 365",
           selftime.asking_point("кем ты был год назад")
           == (365, "год назад"))
    expect("время: 2 месяца — 60",
           selftime.asking_point("кем ты была 2 месяца назад")
           == (60, "2 месяца назад"))
    expect("время: месяц без числа — 30",
           selftime.asking_point("какой ты была месяц назад")
           == (30, "месяц назад"))
    expect("время: 3 недели — 21",
           selftime.asking_point("какой ты была 3 недели назад")
           == (21, "3 недели назад"))
    expect("время: неделю — 7",
           selftime.asking_point("какой ты была неделю назад")
           == (7, "неделю назад"))
    expect("время: 10 дней — 10",
           selftime.asking_point("какой ты была 10 дней назад")
           == (10, "10 дней назад"))
    expect("время: хвост «тому» — тот же год",
           selftime.asking_point("кем ты была год тому назад")
           == (365, "год тому назад".replace(" тому", "")))
    expect("время: без «назад» — тоже время",
           selftime.asking_point("какой ты была месяц") == (30, "месяц"))
    expect("время: встречи — не календарь",
           selftime.asking_point("какой ты была 3 встречи назад") is None)
    expect("время: обычная разница — не время",
           selftime.asking_point("какой ты была") is None)
    expect("время: чужая фраза — None",
           selftime.asking_point("кто ты") is None)
    expect("время: пустая фраза — None",
           selftime.asking_point("") is None)


def _state_with_old_meet() -> AppState:
    """Состояние: старая встреча (200 дней назад) и сегодняшняя.

    Летопись со старой меткой — как данные, принесённые со старой
    машины: Bio с явной меткой пишет запись датой прошлого.
    """
    state = AppState(ram=True)
    old = Bio(meet="20.05.2026 10:00:00")
    old.note("из разговора", "«триммер» — это — «инструмент стрижки»")
    state.bio._items = old.events()
    state.bio.note("из разговора", "«фуганок» — это — «рубанок»")
    return state


def check_time_core() -> None:
    """Ядро: дни по меткам, точка, молодая летопись, метки без дат."""
    state = _state_with_old_meet()
    expect("ядро: дни считаются календарём",
           selftime._meet_days_ago("20.05.2026 10:00:00",
                                 state.bio.meet_mark()) >= 190)
    mark, index, note = selftime._meet_by_days(state, 183)
    expect("ядро: точка — старая встреча", mark == "20.05.2026 10:00:00")
    # Летопись моложе вопроса: пометка «самая ранняя».
    young = AppState(ram=True)
    young.bio.note("из разговора", "«рейсмус» — это — «станок»")
    mark_y, _i, note_y = selftime._meet_by_days(young, 183)
    expect("ядро: моложе вопроса — самая ранняя",
           mark_y is not None and "самую раннюю" in note_y)
    # Метки без дат — честный None (календарь не выдумывается).
    bare = AppState(ram=True)
    bare_bio = Bio(meet="метка без даты")
    bare_bio.note("из разговора", "«X» — это — «Y»")
    bare.bio._items = bare_bio.events()
    bare.bio._meet = "тоже без даты"
    bare.bio.note("из разговора", "«Z» — это — «W»")
    mark_b, _ib, _nb = selftime._meet_by_days(bare, 365)
    expect("ядро: метки без дат — None", mark_b is None)


def check_time_dialog() -> None:
    """Диалог: «тогда — теперь» с приближением, обычное не сломано."""
    from agi.core import mind

    state = _state_with_old_meet()
    answer = mind.think("кем ты была полгода назад", state)
    flat_answer = flat(answer)
    expect("диалог: точка в прошлом названа",
           "20.05.2026" in flat_answer)
    expect("диалог: знание той встречи названо",
           "триммер" in flat_answer)
    expect("диалог: рост с тех пор назван",
           "фуганок" in flat_answer and "мой рост" in flat_answer)
    expect("диалог: приближение честно названо",
           "приближение" in flat_answer)
    # Обычная разница не сломана: «N встреч назад» — прежний путь.
    usual = mind.think("какой ты была 1 встречу назад", state)
    expect("диалог: обычная разница жива",
           "1 встречу назад" in flat(usual))
    # Летопись пуста — честная пустота с подсказкой.
    empty = AppState(ram=True)
    bare = mind.think("кем ты была год назад", empty)
    expect("диалог: пустая летопись честна",
           "летопись роста пуста" in flat(bare))
    # Мнение/интерес не заменяются вопросом о времени.
    other = mind.think("что ты думаешь про фуганок", state)
    expect("диалог: мнение живёт рядом",
           "Кем я была" not in flat(other))


def check_time_live() -> None:
    """Живой запуск: старая летопись + живая встреча — разница видна."""
    folder = Path(tempfile.mkdtemp(prefix="time_live_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        # Встреча 1: летопись «со старой машины» — файл пишем сами
        # (формат bio.json — записи [метка, вид, предмет]; честно:
        # проверки мастерской пишут данные, не код программы).
        (folder / "bio.json").write_text(
            json.dumps([["20.05.2026 10:00:00", "из разговора",
                         "«триммер» — это — «инструмент стрижки»"]],
                       ensure_ascii=False), encoding="utf-8")
        # Встреча 2 (живая): новое знание + вопрос о полугоде.
        second = run_program(
            "фуганок это рубанок для чистовой обработки\n"
            "кем ты была полгода назад\n"
            "выход\n")
        expect("живое время: встреча прошла",
               second.returncode == 0, second.stderr.strip()[:200])
        flat_second = flat(second.stdout)
        expect("живое время: старая встреча названа",
               "20.05.2026" in flat_second)
        expect("живое время: знание той встречи названо",
               "триммер" in flat_second)
        expect("живое время: рост с тех пор назван",
               "фуганок" in flat_second and "мой рост" in flat_second)
        expect("живое время: приближение названо",
               "приближение" in flat_second)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 116 одной функцией (правила мастерской)."""
    check_time_asking()
    check_time_core()
    check_time_dialog()
    check_time_live()
