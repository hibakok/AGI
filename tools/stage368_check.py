# -*- coding: utf-8 -*-
r"""Проверки этапа 368 — «НОВЫЙ РОД, ШАГИ 3–4: ЗАПРОСЫ СЛОТОВ
К ЗНАНИЮ» (0.358.0).

Задача Наработки/ЗАДАЧА_новый_род_программы_над_знанием.md, шаги
3–4. Живая проба ДО кода — tools/probe368_before.py (сцена Б
замерила материал запросов живым: классы «зверь»/«рыба» и объекты
связей «лёгкими»/«жабрами» лежат в памяти; сцена А/В — программы
из примеров не существовало).

Суть этапа: запросы слотов (explainquery) — чистые функции
«предмет + состояние -> слово»: КЛАСС ПРЕДМЕТА (тройка «X это Y»,
шаг 3) и ОБЪЕКТ СВЯЗИ (факт «X <глагол> <объект>», шаг 4).
Сборка (explainmake.fit): выравнивание (этап 367) + подгонка —
каждый слот наполняет ПЕРВЫЙ запрос, воспроизводящий его значения
на ВСЕХ примерах; программа — данные (скелет + имена запросов),
НЕ хранится — пересобирается из склада и знания при вопросе
(примеры — истина, знание — живое). Гейты честности: слот без
запроса — отказ (б); примеры решают истину — воспроизведение (а).

Проверки (живым оборотом repl.turn на ОЗУ, как проба):

1. ЗАПРОС КЛАССА: class_of живого знания — «кит» -> «зверь»,
   незнакомый — None.
2. ЗАПРОС СВЯЗИ: link_object — «кит» -> «лёгкими» (факт
   «кит дышит лёгкими»), незнакомый — None; детерминизм —
   первая связь в порядке памяти.
3. ОДНОСЛОТОВАЯ ПРОГРАММА (шаг 3): «объясни кит = зверь» +
   «объясни акула = рыба» — fit собирает [None] + запрос
   «класс»; apply отвечает классом ЛЮБОГО знакомого предмета.
4. ДВУХСЛОТОВАЯ ПРОГРАММА (шаг 4): класс + объект связи —
   «зверь который дышит лёгкими» / «рыба которая дышит жабрами»:
   скелет [None, который, дышит, None], запросы [класс,
   связь-объект]; apply переносит на НОВЫЙ предмет его знанием.
5. ГЕЙТ (б): слот-глагол («дышит»/«питается» — запросов-глаголов
   нет) — программа НЕ собирается (не выдумывать).
6. ГЕЙТ (а): программа воспроизводит ВСЕ примеры; слот, который
   запрос не различает (классы не те) — отказ.
7. PLACEHOLDER: предмет в скелете — словом спрашиваемого.
8. ПУСТОЕ ЗНАНИЕ: apply к предмету без знания — None (программа
   молчит, не выдумывает).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import explainmake, explainquery  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

# Материал пробы 368 (заморожен): живое знание и примеры.
TEACH_CLASSES = ("кит это зверь", "акула это рыба")
PAIR_CLASSES = [("кит", "зверь"), ("акула", "рыба")]

TEACH_FULL = ("кит это зверь", "кит дышит лёгкими",
              "акула это рыба", "акула дышит жабрами")
# Материал двух слотов — союз «что» (бессогласовательный): род
# русского языка («который»/«которая») — честная граница v1
# (разные слова = слот без запроса, гейт (б)), заморожена ниже.
PAIRS_FULL = [("кит", "зверь что дышит лёгкими"),
              ("акула", "рыба что дышит жабрами")]


def _taught(teach) -> AppState:
    """Состояние с живым знанием (обороты repl.turn, как проба)."""
    state = AppState(ram=True)
    for phrase in teach:
        repl_turn(phrase, state)
    return state


def class_query() -> None:
    """1: класс предмета живым знанием / незнакомый пуст."""
    state = _taught(TEACH_CLASSES)
    expect("368-класс: «кит» -> «зверь»",
           explainquery.class_of("кит", state) == "зверь")
    expect("368-класс: незнакомый предмет — None",
           explainquery.class_of("тритон", state) is None)


def link_query() -> None:
    """2: объект первой связи / незнакомый пуст / детерминизм."""
    state = _taught(TEACH_FULL)
    expect("368-связь: «кит» -> «лёгкими»",
           explainquery.link_object("кит", state) == "лёгкими")
    expect("368-связь: «акула» -> «жабрами»",
           explainquery.link_object("акула", state) == "жабрами")
    expect("368-связь: незнакомый предмет — None",
           explainquery.link_object("тритон", state) is None)
    again = explainquery.link_object("кит", state)
    expect("368-связь: детерминизм (первая связь памяти)",
           again == "лёгкими", "значение: {}".format(again))


def one_slot_program() -> None:
    """3: однослотовая программа — класс (шаг 3 задачи)."""
    state = _taught(TEACH_CLASSES)
    program = explainmake.fit(PAIR_CLASSES, state)
    expect("368-программа: однослотовая собрана",
           program is not None,
           "программа: {}".format(program))
    if program is not None:
        skeleton, queries = program
        # ЭТАП 372: запросы — ПАРЫ (имя, глагол); строка протухла
        # невидимо (счётчик — этап 375), чинится до текущей валюты.
        expect("368-программа: скелет [слот] и запрос «класс»",
               skeleton == [None] and queries == [("класс", None)],
               "скелет {} запросы {}".format(skeleton, queries))
        expect("368-программа: apply «кит» -> «зверь»",
               explainmake.apply(program, "кит", state) == "зверь")
        expect("368-программа: apply «акула» -> «рыба»",
               explainmake.apply(program, "акула", state) == "рыба")


def two_slot_program() -> None:
    """4: двухслотовая программа — класс + объект связи (шаг 4)."""
    state = _taught(TEACH_FULL)
    program = explainmake.fit(PAIRS_FULL, state)
    expect("368-программа: двухслотовая собрана",
           program is not None,
           "программа: {}".format(program))
    if program is None:
        return
    skeleton, queries = program
    expect("368-программа: скелет с двумя слотами",
           skeleton == [None, "что", "дышит", None],
           "скелет: {}".format(skeleton))
    expect("368-программа: запросы класс + связь-объект (пары 372)",
           queries == [("класс", None), ("связь-объект", "дышит")],
           "запросы: {}".format(queries))
    expect("368-программа: apply «кит» воспроизводит пример",
           explainmake.apply(program, "кит", state)
           == "зверь что дышит лёгкими")
    # ПЕРЕНОС: свежий предмет со своим знанием — программой.
    for teach in ("дельфин это рыба", "дельфин дышит жабрами"):
        repl_turn(teach, state)
    expect("368-перенос: apply «дельфин» — его знанием",
           explainmake.apply(program, "дельфин", state)
           == "рыба что дышит жабрами")
    # ГРАНИЦА v1 (согласование рода) ИСЦЕЛЕНА ЭТАПОМ 374: слот
    # [«который», «которая»] наполняет запрос «род-форма» (форма
    # местоимения по роду класса); строка протухла невидимо
    # (счётчик — этап 375) и чинится до текущей истины.
    gender = [("кит", "зверь который дышит лёгкими"),
              ("акула", "рыба которая дышит жабрами")]
    expect("368-граница: род языка — форма с этапа 374 (исцелена)",
           explainmake.fit(gender, state) is not None)


def gate_no_query() -> None:
    """5: слот-глагол — запроса нет, программа не выдумывается."""
    state = AppState(ram=True)
    for phrase in ("кит это зверь", "кит дышит лёгкими",
                   "тюлень это зверь", "тюлень питается рыбой"):
        repl_turn(phrase, state)
    pairs = [("кит", "зверь который дышит лёгкими"),
             ("тюлень", "зверь который питается рыбой")]
    expect("368-гейт (б): слот-глагол без запроса — отказ",
           explainmake.fit(pairs, state) is None)


def gate_reproduce() -> None:
    """6: запрос, не различающий примеры, — отказ (гейт а/г)."""
    state = _taught(TEACH_CLASSES)
    pairs = [("кит", "зверь"), ("акула", "море")]
    expect("368-гейт (а): слот не воспроизводится — отказ",
           explainmake.fit(pairs, state) is None)
    ok_pairs = PAIR_CLASSES
    program = explainmake.fit(ok_pairs, state)
    expect("368-гейт (а): воспроизводящая программа собирается",
           program is not None)
    if program is not None:
        expect("368-гейт (а): reproduce всех примеров — True",
               explainmake.reproduce(program, ok_pairs, state))


def placeholder_apply() -> None:
    """7: placeholder скелета — словом спрашиваемого предмета."""
    state = _taught(TEACH_FULL)
    pairs = [("кит", "зверь что дышит как кит"),
             ("акула", "рыба что дышит как акула")]
    program = explainmake.fit(pairs, state)
    expect("368-предмет: программа с placeholder собрана",
           program is not None)
    if program is not None:
        expect("368-предмет: apply «кит» — своим словом",
               explainmake.apply(program, "кит", state)
               == "зверь что дышит как кит")


def empty_knowledge() -> None:
    """8: предмет без знания — apply честно пуст (не выдумка)."""
    state = _taught(TEACH_CLASSES)
    program = explainmake.fit(PAIR_CLASSES, state)
    expect("368-пусто: apply незнакомому — None",
           program is not None
           and explainmake.apply(program, "тритон", state) is None)


def run_all() -> None:
    """Все проверки этапа 368 (окно контроля: --stage 368)."""
    class_query()
    link_query()
    one_slot_program()
    two_slot_program()
    gate_no_query()
    gate_reproduce()
    placeholder_apply()
    empty_knowledge()


if __name__ == "__main__":
    run_all()
