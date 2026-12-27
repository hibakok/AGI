#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Диагностика 459-Б: почему петля иногда молчит на том же сценарии.

Сцена 3 окна (изолированно) отвечала петлёй; сцены 7/10 того же
окна (после сцен 4–6 в том же процессе) — петля молчала и выслушивание
писало фантом. Гипотеза: межсценная утечка процесс-глобального
состояния. Замеряет Тот же сценарий: (а) первым в процессе,
(б) после прогона «петля ноль» (вопрос без знания) в другом state.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import repl_turn  # noqa: E402


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach(state) -> None:
    repl_turn("жомб дышит лёгкими", state)
    repl_turn("вельд дышит жабрами", state)


def _ask(state) -> str:
    return repl_turn("жомб или вельд дышит жабрами", state)


def main() -> int:
    print("=== (а) сценарий ПЕРВЫМ в процессе ===")
    state = _state()
    _teach(state)
    print("  ответ:", repr(_ask(state)))

    print("=== (б) после «петля ноль» в ДРУГОМ state ===")
    empty = _state()
    print("  пустой вопрос:", repr(_ask(empty))[:80], "...")
    state2 = _state()
    _teach(state2)
    print("  ответ:", repr(_ask(state2)))

    print("=== (в) состояние relations после учения ===")
    state3 = _state()
    _teach(state3)
    print("  list_relations:", state3.relations.list_relations())
    for key in ("вельд дышит жабрами", "жомб дышит лёгкими"):
        print("  memory[{:r}] = {!r}".format(key, state3.memory.get_fact(key)))
    print("  ответ:", repr(_ask(state3)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
