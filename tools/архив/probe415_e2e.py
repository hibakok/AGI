# -*- coding: utf-8 -*-
"""Зонд этапа 415: живая последовательность оборотов e2e (реплики
дословно из check_e2e) — печатает ответы, чтобы увидеть, какая
правда монтируется на второй реплике и кто ей мешает.

Также замеряет кандидатов гейта на батарее с различителем.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agi.core import syngate
from checklib import repl_turn


def main() -> None:
    from agi.core.state import AppState

    print("— кандидаты без различителя:")
    print(syngate.candidates([("мир", "1"), ("соль", "1")]))
    print("— кандидаты с различителем (банан, яма):")
    full = [("мир", "1"), ("соль", "1"), ("банан", "2"), ("яма", "2")]
    print(syngate.candidates(full))

    print("— последовательность e2e (RAM):")
    state = AppState(ram=True)
    first = repl_turn("сколько гласных в слове: мир = 1, соль = 1", state)
    print("РЕПЛИКА 1:", first.splitlines()[0][:160])
    second = repl_turn("сколько гласных в слове: мир = 1, соль = 1, "
                      "банан = 2, яма = 2", state)
    print("РЕПЛИКА 2:", second.splitlines()[0][:160])
    third = repl_turn("сколько гласных в слове банан", state)
    print("РЕПЛИКА 3:", third.splitlines()[0][:160])
    print("СУБЪЕКТЫ:", list(state.sandbox.subjects()))


if __name__ == "__main__":
    main()
