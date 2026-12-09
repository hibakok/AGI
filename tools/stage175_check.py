# -*- coding: utf-8 -*-
"""Проверки этапа 175 (связь-цели: цель из разрыва структуры знания).

Шаг 5 столпа единого пространства смысла («Глобальные планы» —
уровень 10: «поле в целях»): до этапа собственные цели Агни рождались
из СПРОСА (этап 98) и ИНТЕРЕСА (этап 171) — оба смотрят на слова.
Разрыв СТРУКТУРЫ самого знания целью не бывал никогда: система,
у которой «кот это зверь» и «пёс это зверь», в одном факте от того,
чтобы её вывод соединил понятия, не замечала этого и не хотела
этого. Этап 175 добавляет третий источник целей — СВЯЗНОСТЬ:
пара понятий с общим словом-мостом и без связи между ними
становится обязательством «связать X и Y» (agi/core/linkgoals.py),
баннер зовёт узнать точную недостающую связь, замкнувшаяся цель
закрывается событием с благодарностью.

Что проверяется:

1. ПОИСК РАЗРЫВА: факты с общим словом-мостом и без связи →
   цель поставлена сама, без всякого вопроса пользователя;
2. ПРИОРИТЕТ ЧЕСТЕН: спрос главнее, интерес главнее — связь-цель
   живёт в полной тишине спроса и любопытства;
3. ОДНА ЦЕЛЬ: открытая связь-цель — обязательство, не показ;
4. СОВЕТ ТОЧЕН И ПЕРЕСЧИТЫВАЕТСЯ: одна недостающая связь —
   «скажите её»; две — «скажите обе»; целый факт советом
   не называется;
5. УЖЕ СВЯЗАННЫЕ — НЕ РАЗРЫВ: прямой факт или путь вывода
   в любую сторону не оставляют цели;
6. ЗАКРЫТИЕ СОБЫТИЕМ: наученная связь закрывает цель
   благодарностью в реплике, вывод соединяет понятия;
7. ЧУЖОЕ ЗНАНИЕ ЦЕЛЬ НЕ ЗАКРЫВАЕТ: путь между сторонами
   не появился — цель живёт;
8. ПЕТЛЯ МЕРЯЕТСЯ: оборот «разрыв структуры → знание» пишет
   журнал петель (loopmeter, вид «цель»);
9. ПЕРСИСТЕНТНОСТЬ: цель переживает перезапуск файлом;
   битый файл и чужой формат читаются пустыми; потолок
   MAX_GOALS защищает память;
10. ДЕТЕРМИНИЗМ: одна структура знания — одна цель;
11. СТАТУС: строка «моих связей-целей» после постановки,
    тишина до неё и после закрытия;
12. ЖИВАЯ ПРОГРАММА: две встречи настоящим запуском —
    баннер зовёт узнать связь, научение замыкает цель
    с благодарностью, вывод соединяет понятия.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import shutil

from checklib import expect, flat, isolated_data_dir, repl_learn, run_program


def _taught_state():
    """Свежее состояние с мостом «кот — зверь — пёс» без связи кота и пса."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("кот это зверь", state)
    repl_learn("пёс это зверь", state)
    return state


def check_discovery() -> None:
    """Разрыв структуры найден сам: цель поставлена без спроса."""
    from agi.core.state import AppState

    state = _taught_state()
    ok = state.owngoals.count() == 0  # тишина спроса и любопытства
    found = state.linkgoals.set_from_structure(state)
    ok = ok and found == ("кот", "пёс")
    ok = ok and state.linkgoals.has("кот", "пёс")
    ok = ok and state.linkgoals.count() == 1
    line = flat(state.linkgoals.line(state))
    ok = ok and "Моя цель — связать «кот» и «пёс»" in line
    ok = ok and "стало интересно связать самой" in line
    ok = ok and "Вижу мост «зверь»" in line
    ok = ok and "не хватает связи «зверь это пёс»" in line
    ok = ok and "скажите её" in line
    expect("связь-цели: разрыв структуры найден сам", ok,
           "кот — зверь — пёс без связи → цель «связать кот и пёс»")


def check_priority() -> None:
    """Спрос главнее, интерес главнее: третий голос — самый тихий."""
    from agi.core.owngoals import WHY_ASK, WHY_INTEREST
    from agi.core.state import AppState

    state = _taught_state()
    ok = state.owngoals.set_goal("фарфор", 2, why=WHY_ASK)
    ok = ok and state.linkgoals.set_from_structure(state) is None
    ok = ok and state.linkgoals.count() == 0
    fresh = _taught_state()
    ok = ok and fresh.owngoals.set_goal("тайна", 2, why=WHY_INTEREST)
    ok = ok and fresh.linkgoals.set_from_structure(fresh) is None
    ok = ok and fresh.linkgoals.count() == 0
    expect("связь-цели: приоритет честен", ok,
           "спрос и интерес главнее — тишина третьего голоса")


def check_one_goal() -> None:
    """Открытая цель — обязательство: вторая постановка молчит."""
    from agi.core.state import AppState

    state = _taught_state()
    state.linkgoals.set_from_structure(state)
    grew = AppState(ram=True)
    repl_learn("лиса это зверь", grew)
    # Тот же мост вырос (лиса — зверь), но открытая цель не меняется
    # на «более сильную» — та же валюта, что у целей-слов.
    ok = state.linkgoals.set_from_structure(state) is None
    ok = ok and state.linkgoals.pair() == ("кот", "пёс")
    expect("связь-цели: одна цель — обязательство", ok,
           "открытая цель не меняется на более сильную")


def check_advice_both_links() -> None:
    """Две недостающие связи — честное «скажите обе»."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("москва это столица россии", state)
    repl_learn("берлин это столица германии", state)
    found = state.linkgoals.set_from_structure(state)
    ok = found is not None
    line = flat(state.linkgoals.line(state))
    # Обе связи моста — не целые факты (факты несут «столица россии»
    # и «столица германии», не «столица»): совет честно называет обе.
    ok = ok and "не хватает связей" in line
    ok = ok and "«берлин это столица»" in line
    ok = ok and "«столица это москва»" in line
    ok = ok and "скажите обе" in line
    expect("связь-цели: совет точен — обе связи названы", ok,
           "мост без целых фактов → «скажите обе»")


def check_connected_not_goal() -> None:
    """Уже связанные понятия — не разрыв: цели нет."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("кот это зверь", state)
    repl_learn("зверь это пёс", state)
    repl_learn("пёс это зверь", state)
    ok = state.linkgoals.set_from_structure(state) is None
    ok = ok and state.linkgoals.count() == 0
    expect("связь-цели: связанное — не разрыв", ok,
           "прямой факт и путь вывода не оставляют цели")


def check_close_event() -> None:
    """Наученная связь закрывает цель событием; вывод соединяет."""
    from agi.core import mind
    from agi.core.state import AppState

    state = _taught_state()
    state.linkgoals.set_from_structure(state)
    reply, _reason, _confidence = repl_learn("зверь это пёс", state)
    flat_reply = flat(reply)
    ok = "Моя цель выполнена: связать «кот» и «пёс» — спасибо!" in flat_reply
    ok = ok and state.linkgoals.count() == 0
    # Цель не декларация: понятия действительно соединились —
    # цепной вывод отвечает «кот это пёс» путём из 2 фактов.
    answer = flat(mind.think("кот это пёс", state))
    ok = ok and "вывод из 2 фактов" in answer
    expect("связь-цели: закрытие событием и вывод", ok,
           "научение → благодарность → вывод соединил понятия")


def check_foreign_knowledge() -> None:
    """Чужое знание цель не закрывает: пути между сторонами нет."""
    from agi.core.state import AppState

    state = _taught_state()
    state.linkgoals.set_from_structure(state)
    repl_learn("море это вода", state)
    ok = state.linkgoals.close_connected(state.memory) == []
    ok = ok and state.linkgoals.count() == 1
    expect("связь-цели: чужое знание не закрывает", ok,
           "путь между котом и псом не появился — цель живёт")


def check_meter() -> None:
    """Петля меряется: оборот «разрыв → знание» в журнале петель."""
    from agi.core.loopmeter import KIND_GOAL
    from agi.core.state import AppState

    state = _taught_state()
    ok = state.loopmeter.count_kind(KIND_GOAL) == 0
    state.linkgoals.set_from_structure(state)
    ok = ok and state.loopmeter.count_kind(KIND_GOAL) == 0  # только постановка
    repl_learn("зверь это пёс", state)
    ok = ok and state.loopmeter.count_kind(KIND_GOAL) == 1  # оборот замкнут
    expect("связь-цели: петля меряется журналом", ok,
           "обороты «разрыв структуры → знание» — вид «цель»")


def check_persistence() -> None:
    """Цель переживает перезапуск файлом; битый файл — пуст."""
    from agi.core.linkgoals import LinkGoals
    from agi.core.state import AppState
    from agi.system import paths

    data = isolated_data_dir()
    try:
        state = AppState()
        repl_learn("кот это зверь", state)
        repl_learn("пёс это зверь", state)
        state.linkgoals.set_from_structure(state)
        path = paths.linkgoals_path()
        ok = json.loads(path.read_text(encoding="utf-8")) == {"кот|пёс": 1}
        two = AppState()
        ok = ok and two.linkgoals.pair() == ("кот", "пёс")
        # Битый файл — пустые цели, не падение (тихие ошибки).
        path.write_text("{битый json", encoding="utf-8")
        three = LinkGoals(path=path)
        ok = ok and three.count() == 0
        # Чужой формат — тоже тихо пустой.
        path.write_text(json.dumps(["не", "словарь"]), encoding="utf-8")
        four = LinkGoals(path=path)
        ok = ok and four.count() == 0
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("связь-цели: перезапуск и битый файл", ok,
           "цель пережила рестарт; мусор — пуст")


def check_caps() -> None:
    """Потолок MAX_GOALS: чужой файл сверх потолка читается пустым."""
    from agi.core import linkgoals as module
    from agi.core.linkgoals import LinkGoals

    data = isolated_data_dir()
    try:
        from agi.system import paths

        path = paths.linkgoals_path()
        foreign = {"а{}б|в{}г".format(num, num): 1
                   for num in range(module.MAX_GOALS + 1)}
        path.write_text(json.dumps(foreign), encoding="utf-8")
        one = LinkGoals(path=path)
        ok = one.count() == 0  # сверх потолка — тихо пустой
        within = {"а|б": 1, "в|г": 1}
        path.write_text(json.dumps(within), encoding="utf-8")
        two = LinkGoals(path=path)
        ok = ok and two.count() == 2
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("связь-цели: потолок целей", ok,
           "{} целей — потолок памяти от чужого файла".format(
               module.MAX_GOALS))


def check_determinism() -> None:
    """Одна структура знания — одна цель (два прогона совпали)."""
    first = _taught_state()
    second = _taught_state()
    one = first.linkgoals.set_from_structure(first)
    two = second.linkgoals.set_from_structure(second)
    ok = one == two == ("кот", "пёс")
    ok = ok and (first.linkgoals.line(first)
                 == second.linkgoals.line(second))
    expect("связь-цели: детерминизм", ok,
           "одна структура — одна цель, один совет")


def check_live_program() -> None:
    """Живой оборот двумя встречами: разрыв → цель → научение → вывод."""
    data = isolated_data_dir()
    try:
        first = run_program("кот это зверь\nпёс это зверь\nвыход\n")
        ok = first.returncode == 0
        second = run_program("зверь это пёс\nкот это пёс\nвыход\n")
        ok = ok and second.returncode == 0
        banner = flat(second.stdout)
        ok = ok and "Моя цель — связать «кот» и «пёс»" in banner
        ok = ok and "не хватает связи «зверь это пёс»" in banner
        ok = ok and "Моя цель выполнена: связать «кот» и «пёс» — спасибо!" in banner
        ok = ok and "мой вывод из 2 фактов" in banner
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("связь-цели: живая программа и замыкание", ok,
           "баннер зовёт узнать связь; научение замкнуло; вывод соединил")


def check_status_line() -> None:
    """Строка «статуса»: связь-цель названа, до постановки — тишина."""
    from agi.console import commands
    from agi.core.state import AppState

    state = _taught_state()
    quiet = commands.try_handle("статус", state)
    ok = "связей-целей" not in quiet
    state.linkgoals.set_from_structure(state)
    shown = commands.try_handle("статус", state)
    ok = ok and "моих связей-целей: 1 (баннер зовёт узнать связь)" in shown
    repl_learn("зверь это пёс", state)
    after = commands.try_handle("статус", state)
    ok = ok and "связей-целей" not in after
    expect("связь-цели: строка статуса честна", ok,
           "после постановки названа; до и после закрытия — тишина")


def run_all() -> None:
    """Все проверки этапа 175 — одной строкой для tools/selfcheck.py."""
    check_discovery()
    check_priority()
    check_one_goal()
    check_advice_both_links()
    check_connected_not_goal()
    check_close_event()
    check_foreign_knowledge()
    check_meter()
    check_persistence()
    check_caps()
    check_determinism()
    check_status_line()
    check_live_program()
