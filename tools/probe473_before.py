#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПРОБА 473 ДО КОДА — знание растёт только одиночной декларацией.

ФРОНТ «единая петля роста», шаг 5 части 15 (ПРОГРАММЫ, ПИШУЩИЕ
ЗНАНИЕ). Разведка — tools/explore473_knowledge.py + Наработки/
ЭТАП_473_дизайн.md. ДВЕ половины одной раны:

- ВХОД РЕЧИ: человек учит классы ПАЧКОЙ («зурпа, кылт и хлюм —
  блямжы») — форма погибает: без связи — глухота запаса, со
  связью — мусорная МНОГОСЛОВНАЯ тройка («зурпа и кылт» =
  «блямжы»), которую таблица знания (однословные стороны) не
  видит ВООБЩЕ.
- РОСТ ИЗ ОПЫТА: просьба-выбор по НЕИЗВЕСТНОМУ классу с правкой
  человека («блямжы из зурпа кылт хлюм» = «зурпа кылт») —
  кузница не выводит класс из материала: знание НИКОГДА не
  растёт из примеров, только буквальной речью.

Метод: сцены — СВОЁ чистое состояние (ram), живой оборот
repl_turn, учение ТОЛЬКО естественной речью. Маркеры яруса
(стена новизны, греп в обе стороны): блямж, зурпа, кылт, хлюм,
жимса, снып — слов нет ни в чьих батареях, ни в программе.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402


def _table(state):
    """Живая таблица знания: {слово: класс} (forge_knowledge)."""
    from agi.core import forge_knowledge

    return forge_knowledge.table(state)


def scene_a() -> bool:
    """Пачка с тире: три члена одним высказыванием?"""
    from agi.core.state import AppState

    state = AppState(ram=True)
    r = repl_turn("зурпа, кылт и хлюм — блямжы", state)
    table = _table(state)
    healthy = (table.get("зурпа") == "блямж"
               and table.get("кылт") == "блямж"
               and table.get("хлюм") == "блямж")
    print("[А] пачка-тире: ответ={} таблица={}".format(
        " ".join(r.split())[:60], table or "-"))
    return healthy


def scene_b() -> bool:
    """Пачка со связью «это»: члены по одному, мусорной НЕТ?"""
    from agi.core.state import AppState

    state = AppState(ram=True)
    r = repl_turn("зурпа и кылт это блямжы", state)
    table = _table(state)
    garbage = [key for key, value in state.memory.items()
               if " " in key] if hasattr(state.memory, "items") else []
    healthy = (table.get("зурпа") == "блямж"
               and table.get("кылт") == "блямж"
               and "зурпа и кылт" not in str(table))
    print("[Б] пачка-это: ответ={} таблица={} мусорные-ключи={}".format(
        " ".join(r.split())[:60], table or "-", garbage or "-"))
    return healthy


def scene_c() -> bool:
    """Пачка ИЗВЕСТНОГО класса: приведение по таблице («сныпы»->«снып»)?"""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("хлюм это снып", state)
    r = repl_turn("зурпа и кылт это сныпы", state)
    table = _table(state)
    healthy = (table.get("зурпа") == "снып"
               and table.get("кылт") == "снып"
               and table.get("хлюм") == "снып")
    print("[В] пачка-известный-класс: ответ={} таблица={}".format(
        " ".join(r.split())[:60], table or "-"))
    return healthy


def scene_d() -> bool:
    """Гипотеза из материала: знание выросло, способность применяет?"""
    from agi.core.state import AppState

    state = AppState(ram=True)
    for request, fix in (
            ("блямжы из зурпа кылт хлюм", "зурпа кылт"),
            ("блямжы из кылт хлюм зурпа жимса", "кылт зурпа")):
        repl_turn(request, state)
        repl_turn(fix, state)
    table = _table(state)
    mounted = "блямжы из" in state.sandbox.subjects()
    r = repl_turn("блямжы из хлюм зурпа кылт жимса", state)
    flat = " ".join(r.split())
    healthy = (mounted and table.get("зурпа") == "блямж"
               and table.get("кылт") == "блямж"
               and "зурпа кылт" in flat)
    print("[Г] гипотеза: таблица={} смонтировано={} ответ={}".format(
        table or "-", mounted, flat[:70]))
    return healthy


def scene_e() -> bool:
    """КОНТРОЛЬ (зелёный ДО и ПОСЛЕ): канон 462 жив."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("нарв это флем", state)
    repl_turn("веск это флем", state)
    r = repl_turn("какие флемы из нарв веск тольм", state)
    flat = " ".join(r.split())
    healthy = "нарв" in flat and "веск" in flat and "тольм" not in \
        flat.split()
    print("[Д] контроль-канон: ->", flat[:70])
    return healthy


def main() -> int:
    print("ПРОБА 473 ДО КОДА (сцены А–Г — рана, Д — контроль):")
    results = [scene_a(), scene_b(), scene_c(), scene_d(), scene_e()]
    green = sum(1 for ok in results if ok)
    print("ИТОГ ДО: {}/5 зелёных (ожидаются красными только А–Г)".format(
        green))
    return 0


if __name__ == "__main__":
    sys.exit(main())
