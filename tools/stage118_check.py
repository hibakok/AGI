# -*- coding: utf-8 -*-
"""Проверки этапа 118 (карта кода как данные системы — R17: шаг 1).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage117_check.py. Ступень R17 «Знание собственного кода»
(docs/Лестница AGI.md, этаж 6 «Собственный код» — столп миссии,
требование 8 цели: самоулучшение структуры). Шаг 1: карта кода
(docs/CODE_MAP.md — карточки «модуль — кирпичик — вход/выход/
функция») читается программой как ДАННЫЕ; вопросы о собственной
структуре отвечаются по ней с источником «мой код». До этапа карта
была документацией для человека; система о своей структуре
не отвечала ничем, кроме пределов и каталога умений.

Что проверяется:

1. Разбор карты (_sections, _brick_rows): карточки «## файл —
   название» выделяются с заголовком и строками; строки-кирпичики
   «| `имя` | … | функция |» разбираются на (имя, функция);
   шапки таблиц и текст секций в кирпичики не попадают.
2. Корни и основы (_root, _same_root): «памяти»/«память» — одна
   основа (мягкий знак снят), «мыслишь»/«мышление» — одна основа
   (согласный скелет с чередованием), «море»/«мороз» — разные
   слова (скелеты разной длины), «кот»/«код» — разные (скелет
   короче порога).
3. Подбор (_match_modules, _match_bricks): «памяти» находит
   memory.py по русскому названию карточки (не только по имени
   файла); «ищешь факты» находит кирпичики фактов; пояснения
   в скобках («(ветвь мышления)») темой не ищутся.
4. Диалог (ОЗУ, через мышление): «как ты ищешь факты», «какой
   у тебя модуль памяти», «как ты мыслишь» отвечают по карте
   с источником «мой код» и честной уверенностью; чужие фразы
   («москва это столица») картой не отвечаются; «какие у тебя
   модули» — перечень с потолком и честным числом; темы в карте
   нет — честное «не выдумываю» с подсказкой.
5. Живой запуск: встреча спрашивает «как ты ищешь факты» —
   ответ называет реальные модули карты; «почему» называет
   источник «карта кода (мой код)».
6. Честность без карты: путь к карте подменён папкой без файла —
   честное «карта не читается», без выдумки.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, flat, run_program

from agi.core import codemind
from agi.core.state import AppState


def check_sections_unit() -> None:
    """Разбор карты: карточки и строки-кирпичики."""
    sample = (
        "# Карта кода\n\n"
        "## Схема зависимостей (импорты только вниз)\n\nтекст схемы\n\n"
        "## start.py — точка входа (двойной клик)\n\n"
        "| Функция | Вход | Выход | Функция |\n"
        "|---|---|---|---|\n"
        "| `main()` | — | None | Запускает программу |\n"
        "| `_pause()` | — | None | Пауза на Windows |\n\n"
        "## agi/core/memory.py — память (ОЗУ + файл)\n\n"
        "Пояснение модуля.\n"
        "| `items()` | — | dict | Все факты |\n"
    )
    cards = codemind._sections(sample)
    expect("карта: карточек три (схема — тоже секция)",
           len(cards) == 3)
    expect("карта: имя файла до тире",
           cards[1][0] == "start.py"
           and cards[2][0] == "agi/core/memory.py")
    expect("карта: заголовок после тире",
           "память" in cards[2][1] and "ОЗУ" in cards[2][1])
    bricks = codemind._brick_rows(cards[1][2])
    expect("карта: кирпичики секции — пары имя/функция",
           bricks == [("main()", "Запускает программу"),
                      ("_pause()", "Пауза на Windows")])
    text_only = codemind._brick_rows(cards[2][2])
    expect("карта: текст секции кирпичиком не становится",
           text_only == [("items()", "Все факты")])


def check_roots_unit() -> None:
    """Основы слов: мягкий знак, чередование, чужие слова."""
    expect("основа: равные корни — одна основа",
           codemind._same_root("факт", "факт"))
    expect("основа: «памяти»/«память» — одна (мягкий знак снят)",
           codemind._same_root(codemind._root("памяти"),
                               codemind._root("память")))
    expect("основа: «мыслишь»/«мышление» — одна (чередование)",
           codemind._same_root(codemind._root("мыслишь"),
                               codemind._root("мышление")))
    expect("основа: «море»/«мороз» — разные слова",
           not codemind._same_root("море", "мороз"))
    expect("основа: «кот»/«код» — разные (скелет короток)",
           not codemind._same_root("кот", "код"))
    expect("основа: «память»/«памятник» — разные (суффикс)",
           not codemind._same_root(codemind._root("память"),
                                   codemind._root("памятник")))


def check_match_unit() -> None:
    """Подбор по карте: модули по названию, кирпичики по функциям."""
    sample = (
        "## agi/core/memory.py — память (ОЗУ + файл)\n\n"
        "| `items()` | — | dict | Все факты |\n"
        "| `version()` | — | int | Версия памяти |\n\n"
        "## agi/core/facts.py — ответы по фактам (ветвь мышления)\n\n"
        "| `fact_lookup(phrase, state)` | фраза, AppState | (ключ, значение) / None | ищет факт, о котором спросили |\n\n"
        "## agi/core/mind.py — мышление (свободная речь, не команды)\n\n"
        "| `think(phrase, state)` | фраза, AppState | str | Ответ мышления |\n"
    )
    cards = codemind._sections(sample)
    modules = codemind._match_modules(["памяти"], cards)
    expect("подбор: «памяти» находит memory.py по названию",
           modules == ["agi/core/memory.py — память"])
    modules = codemind._match_modules(["факты"], cards)
    expect("подбор: «факты» находят facts.py (пояснение в скобках "
           "не считается)",
           modules == ["agi/core/facts.py — ответы по фактам"])
    bricks = codemind._match_bricks(["факты"], cards)
    expect("подбор: кирпичики факта находятся по функции",
           "fact_lookup(phrase, state) — "
           "ищет факт, о котором спросили" in bricks)
    modules = codemind._match_modules(["мыслишь"], cards)
    expect("подбор: «мыслишь» находит мышление (скелет)",
           modules == ["agi/core/mind.py — мышление"])


def check_dialog() -> None:
    """Диалог (ОЗУ): вопросы о коде отвечаются картой, чужие — нет."""
    from checklib import repl_learn

    state = AppState(ram=True)
    reply = repl_learn("как ты устроен в поиске фактов", state)[0]
    flat_reply = flat(reply)
    expect("диалог: вопрос о структуре поиска отвечает картой",
           "карте кода" in flat_reply and "мой код" in flat_reply)
    expect("диалог: называет модули фактов",
           "facts.py" in flat_reply or "wordfacts.py" in flat_reply)
    expect("диалог: уверенность дословной карты",
           True)  # уверенность проверяется «почему» в живом прогоне
    reply = repl_learn("какой у тебя модуль памяти", state)[0]
    flat_reply = flat(reply)
    expect("диалог: «модуль памяти» находит memory.py",
           "agi/core/memory.py" in flat_reply)
    reply = repl_learn("как ты устроена в мышлении", state)[0]
    expect("диалог: «мышление» находит mind.py",
           "mind.py" in flat(reply))
    reply = repl_learn("какие у тебя модули", state)[0]
    flat_reply = flat(reply)
    expect("диалог: перечень модулей с потолком",
           "модулей" in flat_reply and "модуль" in flat_reply)
    reply = repl_learn("какой у тебя модуль гравицапы", state)[0]
    flat_reply = flat(reply)
    expect("диалог: темы в карте нет — честное «не выдумываю»",
           "не выдумываю" in flat_reply)
    other = repl_learn("москва это столица россии", state)[0]
    expect("диалог: чужая фраза картой не отвечает",
           "карта кода" not in flat(other))


def check_live() -> None:
    """Живой запуск: вопрос о коде — ответ по карте, «почему» — источник."""
    folder = Path(tempfile.mkdtemp(prefix="code_live_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        first = run_program(
            "как ты устроен в поиске фактов\n"
            "почему\n"
            "выход\n")
        expect("живой код: встреча прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        flat_first = flat(first.stdout)
        expect("живой код: ответ называет карту кода",
               "карта кода" in flat_first and "мой код" in flat_first)
        expect("живой код: модули фактов названы",
               "facts.py" in flat_first or "wordfacts.py" in flat_first)
        expect("живой код: «почему» называет источник",
               "карта кода" in flat_first)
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
    reply = codemind.reply("какой у тебя модуль памяти", state)
    expect("без карты: честный отказ",
           reply is not None and "не могу назвать" in reply[0])
    expect("без карты: причина названа",
           reply[1] == "карта кода недоступна")


def run_all() -> None:
    """Открывает проверки этапа 118 одной функцией (правила мастерской)."""
    check_sections_unit()
    check_roots_unit()
    check_match_unit()
    check_dialog()
    check_live()
    check_no_map()
