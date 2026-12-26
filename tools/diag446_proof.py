#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ДИАГНОСТИКА 446 — «докажи» по цепочке 5 звеньев (после роста глубины).

Перечисление («корвель») теперь доходит до «былины» (этап 446,
MAX_DEPTH 5), а «докажи корвель» — нет. Здесь полный ответ
«докажи» и прямой вызов proofthink на той же памяти, чтобы найти
точное место обрыва (диагностика ДО правки — урок 207).

Запуск: python tools/diag446_proof.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import repl_turn  # noqa: E402


def _fresh_state():
    from agi.core.state import AppState

    return AppState(ram=True)


def main() -> None:
    state = _fresh_state()
    for phrase in ["корвель это лунка", "лунка это жонка",
                   "жонка это пелеста", "пелеста это дымка",
                   "дымка это былина"]:
        repl_turn(phrase, state)
    reply = repl_turn("докажи корвель", state)
    print("### ПОЛНЫЙ ОТВЕТ «докажи корвель»:")
    print(str(reply))
    print()
    # Прямой вызов proofthink на той же памяти — где обрыв.
    from agi.core import chainthink, proofthink

    print("### chainthink.path корвель -> былина:")
    edges = chainthink.path(state.memory, "корвель", "былина")
    print(edges if edges is not None else None)
    if edges:
        for one in edges:
            print("   ", one)
    print()
    print("### chainthink.MAX_DEPTH =", chainthink.MAX_DEPTH)
    proof = proofthink.reply("докажи корвель", state)
    print("### proofthink.reply:", proof)


if __name__ == "__main__":
    main()
