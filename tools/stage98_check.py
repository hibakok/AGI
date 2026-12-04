# -*- coding: utf-8 -*-
"""Проверки этапа 98 (собственные цели из карты незнания — R11, шаг 1).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage96_check.py. Способность этапа (ступень R11 «Цели
и инициатива», docs/Лестница AGI.md, этаж 3 «Автономия»): собственные
цели — не только список пользователя. Первый шаг: пробел со спросом
(не меньше GOAL_DEMAND — сценарий R11: «пользователь дважды не
получил ответ о теме») становится ЦЕЛЬЮ Агни — обязательством до
закрытия, не показом на одну встречу: цель переживает встречи,
баннер напоминает о ней с точным вопросом по делу (unknownvalue.
question — тот же кирпичик, что у ценного пробела этапа 94),
наученное закрывает цель событием («Моя цель выполнена: «X» —
спасибо!» — live в реплике, при старте — благодарностью в баннере).
Одна цель за раз: открытая цель не меняется на «более ценную» —
цель это обязательство, а не показ.

Проверяется: хранилище (постановка с порогом спроса, потолок,
переживает перезапуск, битый файл молчит), поведение (открытая цель
держится; спрос ниже порога — не цель; наученное закрывает — событие
в живой реплике), баннер (напоминание с вопросом; цель закрыта между
встречами — благодарность), «статус» (открытые цели названы), живой
экзамен на свежей теме («коралл»/«малахит»/«янтарь» — слов нет ни
в данных, ни в проверках): спрос → цель → напоминание → научение →
закрытие событием → новая цель из карты.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, flat, repl_learn, run_program


def check_store() -> None:
    """Хранилище целей: порог спроса, потолок, перезапуск, битый файл."""
    from agi.core.owngoals import GOAL_DEMAND, OwnGoals

    goals = OwnGoals()
    expect("хранилище: спрос ниже порога — не цель",
           not goals.set_goal("коралл", GOAL_DEMAND - 1)
           and goals.count() == 0, str(goals.words()))
    expect("хранилище: спрос достиг порога — цель поставлена",
           goals.set_goal("Коралл!", GOAL_DEMAND)
           and goals.has("коралл") and goals.demand("коралл") == 2,
           str(goals.words()))
    expect("хранилище: пустое слово не ставится",
           not goals.set_goal("", 5), str(goals.words()))
    # Переживает перезапуск: новая копия читает тот же файл.
    path = Path(tempfile.mkdtemp(prefix="agi_stage98_")) / "goals.json"
    long = OwnGoals(path=path)
    long.set_goal("малахит", 3)
    reread = OwnGoals(path=path)
    expect("хранилище: цель переживает перезапуск",
           reread.has("малахит") and reread.demand("малахит") == 3,
           str(reread.words()))
    # Битый файл и чужой формат — не катастрофа: целей нет, программа
    # работает (цель будет поставлена заново из той же карты).
    path.write_text("{битый json", encoding="utf-8")
    expect("хранилище: битый файл — целей нет",
           OwnGoals(path=path).count() == 0, "")
    path.write_text('{"коралл": "много", "малахит": 1}', encoding="utf-8")
    expect("хранилище: чужой формат отбрасывается",
           OwnGoals(path=path).count() == 0, "")
    shutil.rmtree(path.parent, ignore_errors=True)


def check_goal_life() -> None:
    """Жизнь цели: постановка из карты, держится, наученное закрывает."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("что такое коралл", state)
    repl_learn("где найти коралл", state)
    repl_learn("что такое малахит", state)
    # Спрос «коралла» достиг двух зон — цель из карты незнания.
    expect("жизнь: спрос двух зон ставит цель из карты",
           state.owngoals.set_from_map(state) == "коралл"
           and state.owngoals.count() == 1, str(state.owngoals.words()))
    # Открытая цель держится: новый спрос не меняет её (обязательство,
    # не показ); цель не дублируется.
    state.gaps.note("что такое малахит")
    state.gaps.note("где малахит")
    expect("жизнь: открытая цель не меняется на «более ценную»",
           state.owngoals.set_from_map(state) is None
           and state.owngoals.count() == 1, str(state.owngoals.words()))
    # Напоминание: цель + точный вопрос по делу.
    line = state.owngoals.line(state)
    expect("жизнь: напоминание — цель с точным вопросом",
           line.startswith("Моя цель — узнать, что такое «коралл» "
                           "(спрашивали в 2 зонах).")
           and "Что такое «коралл»?" in line, line[:120])
    # Наученное закрывает цель — событием в живой реплике.
    reply, _reason, _confidence = repl_learn(
        "коралл это скелет морских полипов", state)
    expect("жизнь: наученное закрывает цель событием",
           "Моя цель выполнена: «коралл» — спасибо!" in reply
           and state.owngoals.count() == 0, reply[-120:])
    # После закрытия — новая цель из карты: «малахит» накопил спрос.
    expect("жизнь: после закрытия — новая цель из карты",
           state.owngoals.set_from_map(state) == "малахит",
           str(state.owngoals.words()))


def check_status_and_live() -> None:
    """«Статус» называет открытые цели; живой экзамен свежей темы.

    Живой запуск (правило 1 лестницы; слова «коралл»/«малахит»/
    «янтарь» — свежие, нет ни в данных, ни в проверках): встреча 1 —
    спрос (два вопроса о «коралле» без ответа); встреча 2 — баннер
    сам напоминает о цели с точным вопросом, «статус» называет её;
    научение закрывает цель событием; встреча 3 — цель закрыта
    (благодарность не нужна — событие уже прозвучало), новая цель
    из карты — «малахит».
    """
    from agi.console import commands
    from agi.core.state import AppState

    # «Статус»: открытые цели названы честно.
    state = AppState(ram=True)
    state.owngoals.set_goal("янтарь", 2)
    state.journal.start_session()
    status = commands.try_handle("статус", state)
    expect("статус: открытые цели названы",
           "моих открытых целей: 1" in flat(status), flat(status)[:300])
    empty = AppState(ram=True)
    empty.journal.start_session()
    expect("статус: без целей — строка не шумит",
           "моих открытых целей" not in flat(
               commands.try_handle("статус", empty)), "")

    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage98e_"))
    os.environ["AGI_DATA"] = str(root)
    try:
        first = run_program(
            "что такое коралл\nгде найти коралл\nчто такое малахит\n"
            "выход\n")
        expect("живой: встреча 1 чиста (спрос накоплен)",
               first.returncode == 0, first.stderr.strip()[:200])
        second = run_program(
            "статус\nкоралл это скелет морских полипов\nвыход\n")
        expect("живой: встреча 2 чиста",
               second.returncode == 0, second.stderr.strip()[:200])
        banner = flat(second.stdout.split("\nВы>")[0])
        expect("живой: баннер напоминает о цели с вопросом",
               "Моя цель — узнать, что такое «коралл»" in banner
               and "спрашивали в 2 зонах" in banner
               and "Что такое «коралл»?" in banner, banner[:300])
        expect("живой: «статус» называет цель",
               "моих открытых целей: 1" in flat(second.stdout),
               flat(second.stdout)[:400])
        expect("живой: научение закрывает цель событием",
               "Моя цель выполнена: «коралл» — спасибо!"
               in flat(second.stdout), flat(second.stdout)[-300:])
        # Встреча 3: цель закрыта — новая из карты («малахит» со спросом
        # 1 — пока не цель: порог не достигнут; спрос «янтаря» нулевой).
        third = run_program("выход\n")
        expect("живой: встреча 3 чиста",
               third.returncode == 0, third.stderr.strip()[:200])
        banner3 = flat(third.stdout.split("\nВы>")[0])
        expect("живой: закрытая цель больше не напоминает",
               "Моя цель — узнать, что такое «коралл»" not in banner3
               and "Самый важный мой пробел: «малахит»" in banner3,
               banner3[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 98 (см. докстринг модуля)."""
    check_store()
    check_goal_life()
    check_status_and_live()
