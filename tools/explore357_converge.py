# -*- coding: utf-8 -*-
r"""РАЗВЕДКА 357 — измерить ДВЕ границы символьной двери ДО пробы:

(1) СКОЛЬКО ПОВТОРОВ живого оборота требует сходимость связки
    («акула дышит» -> «жабрами») при потолке пар PAIR_CAP=16;
(2) что порождает жадный argmax на СМЕШАННОМ корпусе (две фразы
    об одном субъекте) — повторяемость/мусор связки.

Живой оборот repl.turn (не прямые вызовы), ОЗУ-состояние ram=True.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402


def main() -> int:
    state = AppState(ram=True)
    phrase = "акула дышит жабрами"
    # (1) сходимость: сколько повторов до первого «жабрами»
    first = None
    for rep in range(1, 121):
        state.neurogen.hear(phrase)
        from agi.core import neurovoice
        spoken = neurovoice.speak("акула дышит", state)
        if spoken == ["жабрами"]:
            first = rep
            break
    print("повторов до первого ['жабрами']:", first)
    # (2) смешанный корпус: вторая правда того же субъекта
    for rep in range(30):
        state.neurogen.hear("акула дышит жабрами")
        state.neurogen.hear("акула плывёт быстро")
    for tail in ("акула дышит", "акула плывёт"):
        from agi.core import neurovoice
        print(tail, "->", neurovoice.speak(tail, state))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
