#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПРОБА 443 — замер раны ДО кода (сессия 239).

Рана (следующий фронт после яруса 2 — акт 4 размышлений, запись
сессии 238): предмет «аналогия» яруса 1 зелён ЧЕСТНОСТЬЮ ТОНА
запасного ответа («не знаю… научите»), а не выводом. «тол» после
«зук это птица» + «мив это птица» не строит класс-гипотезу по рёбрам
«это»: два соседа-субъекта одного класса должны давать кандидата-
вывод («возможно, тол — тоже рыба»), помеченного выводом и зовущего
научить. Сегодня ответ — запасной (честный, но слепой к соседям).

Сцены:

А. РАНА (живой оборот): «зук это птица» + «мив это птица» -> «бод»
   — ответ запасной, класс-гипотезы нет. Гейт: «птиц» в ответе
   ИЛИ честное незнание — замер ДО кода обязан показать запасной
   (тогда рана жива: вывода нет).
Б. ГОЛЫЙ ВОПРОС не трогается: «что такое снюрк» без соседей —
   честное «не знаю» + зов научить (живёт и после лечения).
В. ЗАЩИТА СОСЕДЕЙ: факт о слове отвечает сам (аналогия молчит),
   одно слово нити (порог 2) не даёт гипотезы, вопросы «что такое»
   не превращаются в гипотезу.
Г. ФОРМА НИТИ: гипотеза берёт последние субъекты (лимит 8) и не
   смотрит вглубь веков — старые субъекты не должны создавать
   ложных классов.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import flat, repl_turn  # noqa: E402

PASSED = 0
TOTAL = 0


def expect(name: str, ok: bool, tail: str = "") -> None:
    global PASSED, TOTAL
    TOTAL += 1
    mark = "[ OK ]" if ok else "[FAIL]"
    print("{} {}".format(mark, name))
    if not ok and tail:
        print("      {}".format(tail[:160]))
    if ok:
        PASSED += 1


def scene_a_wound() -> None:
    """А: рана — класс-гипотеза по двум соседям-тройкам отсутствует."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("зук это птица", state)
    repl_turn("мив это птица", state)
    reply = repl_turn("бод", state)
    flat_reply = flat(reply)
    has_conclusion = "птиц" in flat_reply.lower()
    honest = ("не знаю" in flat_reply.lower() or "научи" in flat_reply.lower())
    expect("443-А1 (гейт лечения): «бод» после двух «это птица» — "
           "ВЫВОД ПО КЛАССУ «птица» с честной пометкой вывода "
           "(ДО этапа 443 — запасной, замер раны)",
           has_conclusion and "вывод" in flat_reply.lower(), flat_reply)
    # Прямое имя класса не выдумывается: соседей нет — гипотезы нет.
    state2 = AppState(ram=True)
    reply2 = repl_turn("что такое снюрк", state2)
    expect("443-А2: «что такое снюрк» без соседей — честное незнание "
           "(не фантазия)",
           "не знаю" in flat(reply2).lower()
           or "научи" in flat(reply2).lower(), flat(reply2))


def scene_b_neighbors() -> None:
    """Б: защита соседей — одно слово нити гипотезу не даёт."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("зук это птица", state)
    reply = repl_turn("бод", state)
    flat_reply = flat(reply)
    expect("443-Б1: один сосед — совпадение, не закономерность: "
           "«бод» после ОДНОЙ тройки — честное незнание, гипотезы нет",
           "птиц" not in flat_reply.lower(), flat_reply)


def scene_c_facts_live() -> None:
    """В: факт о слове и вопрос «что такое» не тронуты лечением."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("зук это птица", state)
    reply = repl_turn("зук", state)
    expect("443-В1: факт о слове отвечает сам (гипотеза не нужна)",
           "птиц" in flat(reply).lower(), flat(reply))
    state2 = AppState(ram=True)
    repl_turn("зук это птица", state2)
    repl_turn("мив это птица", state2)
    reply2 = repl_turn("что такое бод", state2)
    expect("443-В2: вопрос «что такое бод» — прежний путь вопроса "
           "(не голое слово): запасной/подсказка, выдумки нет",
           "птиц" not in flat(reply2).lower()
           or "не знаю" in flat(reply2).lower(), flat(reply2))


def scene_d_thread_depth() -> None:
    """Г: нить ограничена — старые субъекты не создают ложных классов."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("вель это туман", state)
    repl_turn("морс это кисель", state)
    reply = repl_turn("бод", state)
    expect("443-Г1: соседи РАЗНЫХ классов (туман/кисель) — гипотезы "
           "нет (нет одного общего класса двух соседей)",
           "туман" not in flat(reply).lower()
           and "кисель" not in flat(reply).lower(), flat(reply))


def main() -> int:
    print("ПРОБА 443 (замер ДО кода): класс-гипотеза по нити отсутствует")
    scene_a_wound()
    scene_b_neighbors()
    scene_c_facts_live()
    scene_d_thread_depth()
    print("ИТОГ: {}/{} проверок".format(PASSED, TOTAL))
    return 0 if PASSED == TOTAL else 1


if __name__ == "__main__":
    sys.exit(main())
