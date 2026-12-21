# -*- coding: utf-8 -*-
r"""РАЗВЕДКА 357 (продолжение) — ПОЧЕМУ связка молчит после 120
повторов: диагностика модели по шагам (символы, пары, argmax
на каждом шаге хвоста «акула дышит »)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402


def main() -> int:
    state = AppState(ram=True)
    phrase = "акула дышит жабрами"
    for rep in range(60):
        state.neurogen.hear(phrase)
    model = state.neurogen
    print("символов:", model.chars(), "пар:", model.pairs(),
          "реплик:", model.heard())
    # argmax по шагам хвоста — ГЛАВНАЯ ЛОЖЬ жадной двери
    context = " акула дышит "
    for step in range(8):
        char = model.next_char(context[-model._context:])
        print(repr(context[-model._context:]), "->", repr(char))
        if char is None:
            break
        context = context + char
    # пары с окном «дышит »: что видел шаг по цепи (фаза stride)
    print("knows 'ж':", model.knows_char("ж"))
    print("knows 'ч':", model.knows_char("ч"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
