#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""РАЗВЕДКА 473 — гипотеза класса из материала (шаг 5 части 15).

Вопросы разведки (живым оборотом, чистое ram-состояние):
1. Понимает ли система множественную декларацию класса
   («нарв и веск флемы») — без формата, естественной речью?
2. Растёт ли знание из неё (тройки «X это Y»)?
3. Может ли кузница ВЫВЕСТИ класс из батареи-материала
   («флемы из нарв веск тольм = нарв веск») — гипотеза класса?
4. Отвечает ли выбор по классу после живого учения?
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402


def facts_of(state):
    """Все тройки знания живого состояния."""
    from agi.core import triples

    table = {}
    for x, y, _value, _kind in triples.items(state.memory):
        table.setdefault(y, []).append(x)
    return table


def scene_plural():
    """Множественная декларация класса живой речью."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    r1 = repl_turn("нарв и веск флемы", state)
    r2 = repl_turn("какие флемы ты знаешь", state)
    r3 = repl_turn("нарв это кто", state)
    print("[1] «нарв и веск флемы» ->", " ".join(r1.split())[:90])
    print("    «какие флемы ты знаешь» ->", " ".join(r2.split())[:90])
    print("    «нарв это кто» ->", " ".join(r3.split())[:90])
    table = facts_of(state)
    print("    знание после:", table or "-")
    return bool(table.get("флем"))


def scene_battery_hypothesis():
    """Батарея, чья правда — гипотеза класса из материала."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    # живой контур кузницы: просьба -> правка (без форматов)
    for req, fix in (("флемы из нарв веск тольм", "нарв веск"),
                     ("флемы из веск нарв тольм кламза", "веск нарв")):
        repl_turn(req, state)
        repl_turn(fix, state)
    r = repl_turn("флемы из тольм нарв веск кламза", state)
    print("[2] батарея-гипотеза: ответ ->", " ".join(r.split())[:90])
    table = facts_of(state)
    print("    знание выросло само?", table or "-")
    mounted = [s for s in state.sandbox.subjects() if "флем" in s]
    print("    смонтировано:", mounted or "-")
    return bool(table.get("флем"))


def scene_teach_then_ask():
    """После живого учения троек — выбор классом (канон 462)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("нарв это флем", state)
    repl_turn("веск это флем", state)
    repl_turn("тольм это зорк", state)
    r = repl_turn("какие флемы из нарв веск тольм", state)
    print("[3] контроль канона (462 жив): ->", " ".join(r.split())[:90])
    return "нарв" in r and "веск" in r and "тольм" not in r.split()


def main() -> int:
    print("== РАЗВЕДКА: знание из живой речи ==")
    ok1 = scene_plural()
    print()
    print("== РАЗВЕДКА: гипотеза класса из батареи ==")
    ok2 = scene_battery_hypothesis()
    print()
    print("== КОНТРОЛЬ: канон выбора классом жив ==")
    ok3 = scene_teach_then_ask()
    print()
    print("ИТОГ: множественная декларация={}, гипотеза из батареи={}, "
          "канон={}".format(ok1, ok2, ok3))
    return 0


if __name__ == "__main__":
    sys.exit(main())
