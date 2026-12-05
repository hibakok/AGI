# -*- coding: utf-8 -*-
"""Проверки этапа 119 (носители умений в коде — R17: шаг 2).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage118_check.py. Ступень R17 «Знание собственного кода»
(docs/Лестница AGI.md, этаж 6 «Собственный код» — столп миссии).
Шаг 2: связывание способностей со своими кирпичиками — система
видит разницу между собой и своим кодом. Инструментальный вопрос
«чем ты слышишь мнения» честно различает умение (способность)
и его носителя в коде (модуль/кирпичики по карте кода); «что ты
умеешь» дописывает строку-связку к этому вопросу.

Что проверяется:

1. Разбор темы (carriers.tool_topic): «чем ты слышишь мнения» ->
   «слышишь мнения»; «чем ты стала» — не инструментальный (прошедшее
   время — вопрос роста, рост в selfask раньше); «чем ты лучше меня» —
   не глагол; «чем ты» — пустой хвост; «как ты играешь» — глагол
   не называет способность кода (белый список; игровой опыт живёт
   в ветви миров); «чем ты сейчас слышишь мнения» — заполнитель
   снят, тот же вопрос.
2. Подбор по предмету умения: «слышишь мнения» находит opinion.py
   (по слову «мнения», не по корню глагола — глагол ловит чужие
   основы и мешал бы); «ищешь факты» находит фактовое семейство;
   темы в карте нет — честное «не знаю, каким кирпичиком».
3. Диалог (ОЗУ, через мышление): «чем ты слышишь мнения» отвечает
   различением «Умение … — моё (способность), а его носитель
   в моём коде» и называет opinion.py; «как ты ищешь факты»
   (оборот сценария R17, долг этапа 118) — тот же ответ о носителе;
   «почему» называет источник «карта кода (мой код)».
4. Неразрушение соседей: «какой у тебя модуль памяти» — прежний
   ответ о структуре; «как ты устроен» — прежний; «что ты думаешь
   про мёд» — мнение (не перехвачено); «чем ты стала» — рост.
5. Команда «что ты умеешь»: последняя строка — связка
   «Носитель каждого умения — мой код…» с примером вопроса.
6. Живой запуск: встреча спрашивает «чем ты слышишь мнения» —
   ответ называет opinion.py с источником «мой код».
7. Честность без карты: путь к карте подменён — честный отказ
   (тот же, что у вопроса о структуре: один кирпичик map_missing).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, flat, repl_learn, run_program

from agi.core import carriers, codemind, codemap, identity
from agi.core.state import AppState


def check_topic_unit() -> None:
    """Разбор инструментального вопроса: тема и чужие фразы."""
    expect("тема: «чем ты слышишь мнения» -> «слышишь мнения»",
           carriers.tool_topic("чем ты слышишь мнения")
           == "слышишь мнения")
    expect("тема: заполнитель снят до проверки глагола",
           carriers.tool_topic("чем ты сейчас слышишь мнения")
           == "слышишь мнения")
    expect("тема: «чем ты стала» — не инструментальный (рост)",
           carriers.tool_topic("чем ты стала") == "")
    expect("тема: «чем ты лучше меня» — не глагол",
           carriers.tool_topic("чем ты лучше меня") == "")
    expect("тема: «чем ты» — пустой хвост",
           carriers.tool_topic("чем ты") == "")
    expect("тема: «как ты ищешь факты» — тот же вопрос о носителе",
           carriers.tool_topic("как ты ищешь факты") == "ищешь факты")
    expect("тема: «как ты устроен» — вопрос о структуре, не носитель",
           carriers.tool_topic("как ты устроен в поиске фактов") == ""
           and codemind.asking("как ты устроен в поиске фактов"))


def check_match_unit() -> None:
    """Подбор носителей по предмету умения, не по корню глагола."""
    map_source = codemap.map_text(AppState(ram=True))
    cards = [card for card in codemap.sections(map_source)
             if ".py" in card[0]]
    expect("подбор: карта читается (карточки есть)",
           len(cards) > 100)
    modules = codemap.match_modules(["мнения"], cards)
    expect("подбор: «мнения» находят opinion.py (предмет умения)",
           any("opinion.py" in one for one in modules), str(modules[:3]))
    expect("подбор: «мнения» находят склад мнений viewstore",
           any("viewstore.py" in one for one in modules))
    modules = codemap.match_modules(["факты"], cards)
    expect("подбор: «факты» находят фактовое семейство",
           any("facts.py" in one for one in modules)
           and any("wordfacts.py" in one for one in modules))
    expect("подбор: корень глагола не ищется («слышишь» — не слово "
           "карты: подбор по предмету, глагол — форма вопроса)",
           all("слышиш" not in one for one in modules))


def check_dialog() -> None:
    """Диалог (ОЗУ): различение умения и носителя, честный отказ."""
    state = AppState(ram=True)
    reply = repl_learn("чем ты слышишь мнения", state)[0]
    flat_reply = flat(reply)
    expect("диалог: различение умения и носителя",
           "Умение «слышишь мнения» — моё (способность)" in flat_reply
           and "носитель в моём коде" in flat_reply)
    expect("диалог: носитель назван по карте (opinion.py)",
           "opinion.py" in flat_reply)
    expect("диалог: дословные строки карты (источник «мой код»)",
           "мой код" in flat_reply)
    reply = repl_learn("как ты ищешь факты", state)[0]
    flat_reply = flat(reply)
    expect("диалог: «как ты ищешь факты» — ответ о носителе "
           "(долг этапа 118 закрыт)",
           "Умение «ищешь факты»" in flat_reply
           and "wordfacts.py" in flat_reply)
    reply = repl_learn("чем ты варишь борщ", state)[0]
    flat_reply = flat(reply)
    expect("диалог: темы в карте нет — честное «не знаю, каким "
           "кирпичиком»",
           "не знаю" in flat_reply and "Не выдумываю" in flat_reply)
    # «почему» проверяется живым прогоном ниже (check_live): причина
    # ответа записывается полным циклом диалога (прецедент этапа 118).


def check_neighbors() -> None:
    """Неразрушение: соседние вопросы живут своими ветвями."""
    state = AppState(ram=True)
    reply = repl_learn("какой у тебя модуль памяти", state)
    expect("соседи: вопрос о структуре отвечает картой как раньше",
           "Моя структура" in flat(reply[0]))
    reply = repl_learn("что ты думаешь про мёд", state)
    expect("соседи: вопрос о мнении не перехвачен",
           "мнение о «мёд»" in reply[1] or "мнение" in reply[1])
    reply = repl_learn("чем ты стала", state)
    expect("соседи: «чем ты стала» — вопрос роста (летопись)",
           "летопись" in flat(reply[0]))
    reply = repl_learn("как ты играешь", state)
    expect("соседи: «как ты играешь» — ветвь миров (из игры)",
           reply[1] == "из игры")


def check_skills_link() -> None:
    """Команда «что ты умеешь»: строка-связка к вопросу о носителе."""
    text = identity.skills_text()
    lines = text.splitlines()
    expect("умения: последняя строка — связка с носителями",
           lines[-1].startswith("Носитель каждого умения — мой код"))
    expect("умения: связка зовёт вопрос «чем ты …»",
           "чем ты" in lines[-1] and "карте кода" in lines[-1])
    expect("умения: в каталоге есть умение о носителях (этап 119)",
           any("носителей своих умений" in one
               for one in identity.abilities()))
    expect("умения: пропущенное этапом 118 умение о коде "
           "возвращено в каталог",
           any("знать собственный код" in one
               for one in identity.abilities()))


def check_live() -> None:
    """Живой запуск: вопрос о носителе — ответ по карте."""
    folder = Path(tempfile.mkdtemp(prefix="carrier_live_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        first = run_program(
            "чем ты слышишь мнения\n"
            "почему\n"
            "выход\n")
        expect("живой запуск: встреча прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        flat_first = flat(first.stdout)
        expect("живой запуск: различение умения и носителя",
               "способность" in flat_first
               and "носитель" in flat_first)
        expect("живой запуск: opinion.py назван",
               "opinion.py" in flat_first)
        expect("живой запуск: «почему» называет карту кода",
               "карта кода" in flat_first and "мой код" in flat_first)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def check_no_map() -> None:
    """Честность: карта не читается — честный отказ, без выдумки."""
    state = AppState(ram=True)
    state.code_map_text = ""  # карта «не читается» — пустой текст
    reply = carriers.tool_reply("чем ты слышишь мнения", state)
    expect("без карты: честный отказ",
           reply is not None and "не могу назвать" in reply[0])
    expect("без карты: причина названа (как у вопроса о структуре)",
           reply[1] == "карта кода недоступна")


def run_all() -> None:
    """Открывает проверки этапа 119 одной функцией (правила мастерской)."""
    check_topic_unit()
    check_match_unit()
    check_dialog()
    check_neighbors()
    check_skills_link()
    check_live()
    check_no_map()
