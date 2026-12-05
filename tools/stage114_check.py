# -*- coding: utf-8 -*-
"""Проверки этапа 114 (опора мнения — R16: шаг 3).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage113_check.py. Способность ступени R16 (docs/Лестница
AGI.md, этаж 5 «Личность»): «собственное мнение по данным опыта
— знание как опора взгляда, не только интерес числом реплик».
Шаги 1–2 (этапы 112–113) научили слышать мнение, различать «вы
считаете — я думаю» и менять мнение по названной причине; шаг 3
даёт «я думаю» ОПОРУ: строки собственного опыта о предмете
(факты и опыт восприятия) звучат в ответе о мнении. До этапа
моё мнение было только интересом — число реплик без существа.

Что проверяется (свежая тема «вереск»/«дюна» — слов нет ни в данных,
ни в других проверках, правило свежей темы с R12):

1. Ядро (interest): факт считается по субъекту тройки и по чужим
   значениям; пустое слово — 0; опора без опыта — пустой список;
   формы слова не угадываются (честность: догадка — дело склада,
   не опоры).
2. Диалог (ОЗУ, через mind): ответ о мнении несёт строку опоры
   с живым числом; вашего мнения нет — опора всё равно звучит
   (моё — не только против вашего); опоры нет — честно пусто;
   «что такое X» опорой не отвечает (мнение — не знание);
   перемена мнения с опорой не смешивается.
3. Живой запуск: встреча 1 учит фактам о предмете и говорит
   оценку; встреча 2 (перезапуск) спрашивает о мнении — опора
   видна между вашим мнением и моим интересом, число живое.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, flat, run_program

from agi.core import interest, opinion
from agi.core.state import AppState


def check_interest_unit() -> None:
    """Ядро interest: счёт фактов, пустота, чужое — не опора."""
    from agi.core import mind

    state = AppState(ram=True)
    mind.think("вереск это кустарник с цветами", state)
    mind.think("микаэлян это красивый камень", state)
    mind.think("пустыня это микаэлян и бархан", state)
    expect("опора: прямой факт считается",
           interest.fact_count(state, "вереск") == 1)
    expect("опора: упоминание в значении считается",
           interest.fact_count(state, "микаэлян") == 2)
    expect("опора: пустое слово — 0",
           interest.fact_count(state, "") == 0)
    expect("опора: неизученное — 0",
           interest.fact_count(state, "эвкалазит") == 0)
    lines = interest.experience_lines(state, "вереск")
    expect("опора: строка факта строится",
           lines == ["Опора моего взгляда: про «вереск» мне известно "
                     "1 мой факт."])
    expect("опора: без опыта — пустой список",
           interest.experience_lines(state, "эвкалазит") == [])
    expect("опора: has — по опыту",
           interest.has(state, "вереск") is True
           and interest.has(state, "эвкалазит") is False)
    # Чужие оценки — не опора: мнение пользователя пишется в склад
    # мнений, не в факты; факты о предмете при этом остаются его
    # честной опорой (оценка не становится знанием и не исчезает
    # из опыта — «красивый» в значении тройки не считается опорой
    # мнения: вид знания был бы «из разговора», а не оценка).
    mind.think("микаэлян красивый", state)
    counted = interest.fact_count(state, "микаэлян")
    expect("опора: ваша оценка — не мой факт",
           counted == 2 and "красивый" not in [
               value for _key, value in state.memory.items()
               if "микаэлян" in _key])


def check_interest_dialog() -> None:
    """Диалог: строка опоры в ответе, без опоры — честно пусто."""
    from agi.core import mind

    state = AppState(ram=True)
    mind.think("вереск это кустарник с цветами", state)
    mind.think("микаэлян это красивый камень", state)
    answer = mind.think("что ты думаешь про вереск", state)
    flat_answer = flat(answer)
    expect("опора: ответ несёт строку опоры",
           "Опора моего взгляда" in flat_answer
           and "1 мой факт" in flat_answer)
    expect("опора: опора раньше интереса",
           flat_answer.index("Опора") < flat_answer.index("интерес")
           if "интерес" in flat_answer else True)
    # Вашего мнения нет — опора всё равно звучит: моё — не только
    # против вашего.
    expect("опора: без вашего мнения опора звучит",
           "не слышал" in flat_answer)
    # Опоры нет — честно пусто: мнение не выдумывается.
    bare = mind.think("что ты думаешь про эвкалазит", state)
    expect("опора: без опыта — честно пусто",
           "Опора моего взгляда" not in flat(bare))
    # Мнение — не знание: «что такое X» опорой не отвечает.
    unknown = mind.think("что такое вереск", state)
    expect("опора: не притворяется знанием",
           "Опора моего взгляда" not in flat(unknown))
    # Перемена мнения жива рядом с опорой — не смешивается: сказано
    # мнение, потом передумано — подтверждение называет прежнее
    # и новое; опора в нём не участвует (разные кирпичики ветви).
    mind.think("вереск скучный", state)
    change = mind.think("передумал: вереск занятный", state)
    expect("опора: перемена жива рядом с опорой",
           "передумали" in flat(change)
           and "Опора моего взгляда" not in flat(change))


def check_interest_live() -> None:
    """Живой запуск: опора видна между встречами, число живое."""
    folder = Path(tempfile.mkdtemp(prefix="interest_live_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        # Встреча 1: факты сказаны определениями, оценка — мнением;
        # всё обычными фразами, без команд.
        first = run_program(
            "вереск это кустарник с цветами\n"
            "вереск это медоносное растение\n"
            "микаэлян это красивый камень\n"
            "микаэлян полезный\n"
            "выход\n")
        expect("живая опора: встреча 1 прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        import time

        time.sleep(1.1)
        # Встреча 2: вопрос о мнении — ваше названо, опора между
        # вашим и моим интересом, число живое (2 факта о вереске).
        second = run_program(
            "что ты думаешь про вереск\n"
            "что ты думаешь про микаэлян\n"
            "выход\n")
        expect("живая опора: встреча 2 прошла",
               second.returncode == 0, second.stderr.strip()[:200])
        flat_second = flat(second.stdout)
        expect("живая опора: ваше мнение названо",
               "Ваше мнение" in flat_second
               and "полезный" in flat_second)
        expect("живая опора: строка опоры звучит",
               "Опора моего взгляда" in flat_second)
        expect("живая опора: число фактов живое",
               "2 моих факта" in flat_second)
        expect("живая опора: обе темы с опорой",
               flat_second.count("Опора моего взгляда") >= 2)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 114 одной функцией (правила мастерской)."""
    check_interest_unit()
    check_interest_dialog()
    check_interest_live()
