# -*- coding: utf-8 -*-
"""Проверки этапа 120 (связи кода: «что изменится, если убрать модуль X» — R17: шаг 3).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage119_check.py. Ступень R17 «Знание собственного кода»
(docs/Лестница AGI.md, этаж 6 «Собственный код» — столп миссии).
Шаг 3: второй пункт сценария ступени — «что изменится, если убрать
модуль X» — честный прогноз ПО СВЯЗЯМ карты: связи берутся из
НАСТОЯЩЕГО кода (скан строк импорта), удаление не исполняется —
ответ честно помечен «прогноз, не проверка».

Что проверяется:

1. Разбор имён из строк импорта (_names): точки и запятые уходят,
   ключевые слова не считаются именами.
2. Скан синтетического дерева (scan): «from . import y» делает
   файл импортёром y; точки входа рядом с пакетом (start.py)
   входят в скан; пути файлов — относительно корня репозитория.
3. Разбор темы (remove_topic): «что изменится, если убрать модуль
   мнений» -> «мнений»; «что будет без памяти» -> «памяти»;
   чужая фраза -> "".
4. Настоящий скан (по собственному коду): selfask.py — импортёр
   opinion.py (факт настоящего кода); сам скан детерминирован
   (дважды — одинаковые связи).
5. Диалог (ОЗУ, через мышление): прогноз называет модули карты
   и их импортёров, помечен «прогноз, не проверка», уверенность
   «скорее уверен»; темы в карте нет — честный отказ.
6. Живой запуск: встреча спрашивает «что изменится, если убрать
   модуль памяти» — ответ называет memory.py и его импортёров.
7. Честность без карты: путь к карте подменён — честный отказ
   (общий на семью вопросов о коде).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, flat, repl_learn, run_program

from agi.core import codelinks, codemap
from agi.core.state import AppState


def check_names_unit() -> None:
    """Разбор имён из строк импорта."""
    names = codelinks._names("from .codemap import REST_WORDS, "
                             "SHOWN_BRICKS")
    expect("имена: точки и запятые убраны, имена сняты",
           names == ["codemap", "REST_WORDS", "SHOWN_BRICKS"],
           str(names))
    names = codelinks._names("from . import bio, codemind, growth")
    expect("имена: строка «from . import …» — все имена",
           names == ["bio", "codemind", "growth"], str(names))
    names = codelinks._names("from agi.main import run")
    expect("имена: ключевые слова не считаются",
           names == ["agi", "main", "run"], str(names))


def check_scan_unit() -> None:
    """Скан синтетического дерева: кто кого импортирует."""
    folder = Path(tempfile.mkdtemp(prefix="links_scan_"))
    try:
        # Пакет «репозитория»: a/agi/… + точка входа a/start.py.
        package = folder / "agi"
        (package / "core").mkdir(parents=True)
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "core" / "__init__.py").write_text("", encoding="utf-8")
        (package / "core" / "y.py").write_text("VALUE = 1\n",
                                               encoding="utf-8")
        (package / "core" / "x.py").write_text(
            "from . import y\n", encoding="utf-8")
        (package / "core" / "z.py").write_text("from .x import VALUE\n",
                                               encoding="utf-8")
        (folder / "start.py").write_text("from agi.core import x\n",
                                         encoding="utf-8")
        links = codelinks.scan(str(package), (str(folder / "start.py"),))
        expect("скан: x импортирует y (файл — импортёр)",
               links.get("y") == ["agi/core/x.py"], str(links.get("y")))
        expect("скан: z импортирует x",
               "agi/core/z.py" in links.get("x", []))
        expect("скан: точка входа (start.py) — тоже импортёр",
               "start.py" in links.get("x", []))
        expect("скан: дважды — одинаковые связи (детерминизм)",
               links == codelinks.scan(str(package),
                                       (str(folder / "start.py"),)))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_topic_unit() -> None:
    """Разбор темы вопроса о последствиях удаления."""
    expect("тема: «что изменится, если убрать модуль мнений» -> "
           "«мнений»",
           codelinks.remove_topic(
               "что изменится, если убрать модуль мнений")
           == "мнений")
    expect("тема: «что будет без памяти» -> «памяти»",
           codelinks.remove_topic("что будет без памяти")
           == "памяти")
    expect("тема: «что сломается без памяти» -> «памяти»",
           codelinks.remove_topic("что сломается без памяти")
           == "памяти")
    expect("тема: чужая фраза — не вопрос о последствиях",
           codelinks.remove_topic("что ты умеешь") == "")


def check_scan_real() -> None:
    """Настоящий скан: связи собственного кода — факты, не догадки."""
    links = codelinks.scan(codelinks._package_root(),
                           codelinks._entry_files())
    # Проверка идёт за фактом кода (урок 206): ЭТАП 379 увёз вопрос
    # о мнении из selfask в СВОЮ ветвь opinionbranch — selfask больше
    # НЕ импортирует opinion напрямую; импортёр по настоящему коду
    # теперь opinionbranch.py (слышание opinion.heard и вопрос
    # opinion.reply одним домом). Материал проверки обновлён за
    # фактом, как у этапа 114 (мост мнений к свойствам).
    expect("скан свой: opinionbranch импортирует opinion "
           "(настоящий код, этап 379)",
           "agi/core/opinionbranch.py" in links.get("opinion", []),
           str(links.get("opinion", [])[:3]))
    expect("скан свой: selfask больше не импортирует opinion "
           "(вопрос уехал в opinionbranch — этап 379)",
           "agi/core/selfask.py" not in links.get("opinion", []),
           str(links.get("opinion", [])[:3]))
    expect("скан свой: точка входа start.py импортирует main",
           "start.py" in links.get("main", []))
    expect("скан свой: карта не импортируется никем (данные)",
           "opinion.py" not in str(links.get("codemap", []))
           and isinstance(links, dict))


def check_dialog() -> None:
    """Диалог (ОЗУ): прогноз по связям, честная пометка, отказ."""
    state = AppState(ram=True)
    reply = repl_learn("что изменится, если убрать модуль мнений",
                       state)[0]
    flat_reply = flat(reply)
    expect("диалог: прогноз назван по связям кода",
           "Прогноз по связям моего кода" in flat_reply)
    expect("диалог: модуль карты назван (opinion.py)",
           "opinion.py" in flat_reply)
    expect("диалог: импортеры названы (selfask.py)",
           "selfask.py" in flat_reply)
    expect("диалог: пометка «прогноз, не проверка» — удаление "
           "не исполняется",
           "Прогноз, не проверка" in flat_reply)
    reply, reason, confidence = repl_learn(
        "что будет без памяти", state)
    expect("диалог: уверенность прогноза честно ниже цитаты",
           confidence == "скорее уверен"
           and reason == "прогноз по связям кода (мой код)")
    expect("диалог: прогноз памяти называет memory.py",
           "memory.py" in flat(reply))
    reply = repl_learn("что изменится, если убрать гравицапу",
                       state)[0]
    flat_reply = flat(reply)
    expect("диалог: темы в карте нет — честный отказ без выдумки",
           "не могу предсказать" in flat_reply
           and "не выдумываю" in flat_reply)


def check_neighbors() -> None:
    """Неразрушение: соседние вопросы живут своими ветвями."""
    state = AppState(ram=True)
    reply = repl_learn("чем ты слышишь мнения", state)
    expect("соседи: вопрос о носителе не тронут",
           "карта кода (мой код)" in reply[1])
    reply = repl_learn("какой у тебя модуль памяти", state)
    expect("соседи: вопрос о структуре не тронут",
           "Моя структура" in flat(reply[0]))


def check_live() -> None:
    """Живой запуск: вопрос о последствиях — прогноз по связям."""
    folder = Path(tempfile.mkdtemp(prefix="links_live_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        first = run_program(
            "что изменится, если убрать модуль памяти\n"
            "почему\n"
            "выход\n")
        expect("живой запуск: встреча прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        flat_first = flat(first.stdout)
        expect("живой запуск: memory.py и импортеры названы",
               "memory.py" in flat_first
               and "импортируют" in flat_first)
        expect("живой запуск: «почему» называет причину прогноза",
               "прогноз по связям кода" in flat_first)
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
    reply = codelinks.remove_reply(
        "что изменится, если убрать модуль мнений", state)
    expect("без карты: честный отказ",
           reply is not None and "не могу назвать" in reply[0])
    expect("без карты: причина названа",
           reply[1] == "карта кода недоступна")


def run_all() -> None:
    """Открывает проверки этапа 120 одной функцией (правила мастерской)."""
    check_names_unit()
    check_scan_unit()
    check_topic_unit()
    check_scan_real()
    check_dialog()
    check_neighbors()
    check_live()
    check_no_map()
