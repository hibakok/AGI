#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ДИАГНОСТИКА 445 — почему цепочка-5 и подсказка красные в ярусе.

Разведка давала зелёное на обе сцены (М-2 и Г пробы); в прогоне
яруса они красные. Здесь обе сцены повторяются с ПОЛНОЙ печатью
ответов, чтобы найти разницу (диагностика ДО правки — урок 207:
сцена разбирается до лечения).

Запуск: python tools/diag445_scenes.py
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


def scene_chain(variant: str) -> None:
    state = _fresh_state()
    chains = {
        "probe-мырла": ["мырла это борт", "борт это вельд",
                        "вельд это притча", "притча это повесть",
                        "повесть это сказ"],
        "tier3-корвель": ["корвель это лунка", "лунка это жонка",
                          "жонка это пелеста", "пелеста это дымка",
                          "дымка это былина"],
    }
    for phrase in chains[variant]:
        repl_turn(phrase, state)
    reply = repl_turn(chains[variant][0].split()[0], state)
    print("### ЦЕПОЧКА {} — полный ответ:".format(variant))
    print(str(reply))
    print()


def scene_hint(order: str) -> None:
    state = _fresh_state()
    moves = ("вправо", "вправо", "возьми", "вперёд", "вперёд",
             "вперёд", "вправо", "возьми", "влево", "влево", "влево")
    if order == "разведка-М2":
        repl_turn("поиграем вместе", state)
        for move in moves:
            repl_turn(move, state)
        repl_turn("поиграем вместе", state)
        reply = repl_turn("подскажи", state)
    else:  # ярус: поиграй -> поиграем вместе -> подскажи
        repl_turn("поиграй", state)
        repl_turn("поиграем вместе", state)
        reply = repl_turn("подскажи", state)
    print("### ПОДСКАЗКА {} — полный ответ:".format(order))
    print(str(reply))
    print()


def main() -> None:
    scene_chain("probe-мырла")
    scene_chain("tier3-корвель")
    scene_hint("разведка-М2")
    scene_hint("ярус-поиграй")


if __name__ == "__main__":
    main()
