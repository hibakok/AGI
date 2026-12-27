#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""РАЗВЕДКА 462-Б: почему форма «знание» не находится."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402


def main() -> None:
    from agi.core.state import AppState
    from agi.core import forge_knowledge

    state = AppState(ram=True)
    repl_turn("нарв это флем", state)
    repl_turn("тольм это крон", state)
    repl_turn("веск это флем", state)
    repl_turn("борн это крон", state)
    knowledge = forge_knowledge.table(state)
    print("таблица знания: {}".format(knowledge))
    print("memory.items(): {}".format(state.memory.items()))
    examples = [("нарв тольм веск", "нарв веск"), ("веск тольм", "веск")]
    found = forge_knowledge.find("какие флем из", examples, state)
    print("find: {}".format(found))
    # подсписок?
    print("подсписок: {}".format(forge_knowledge._sublist_of(examples)))


if __name__ == "__main__":
    main()
