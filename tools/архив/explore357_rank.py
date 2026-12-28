# -*- coding: utf-8 -*-
r"""РАЗВЕДКА 357 (ранг правды) — где в распределении символы правды
на несошедшейся модели, и достанет ли их топ-K обход.

Вопросы:
(1) ранг «ж» на 'акула дышит ' при 10/20/30/40 повторах живого
    оборота (сходимость = ранг 1);
(2) ранги символов «жабрами» по шагам на 30 повторах — если все
    в топ-K, луч-K с резолвом рождает связку раньше сходимости;
(3) то же на смешанном корпусе (две правды одного субъекта).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402


def rank_of(model, context, wanted):
    """Ранг символа в распределении: 1 = argmax; None = вне словаря."""
    if any(char not in model._codes for char in context):
        return None
    trainer = model._trainer
    window = trainer._input(model, context)
    hidden = trainer._hidden(model, window)
    scores = trainer._scores(model, hidden)
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    code = model._codes.get(wanted)
    if code is None:
        return None
    return order.index(code) + 1, round(scores[code], 3)


def main() -> int:
    # (1) ранг «ж» по числу повторов
    for reps in (10, 20, 30, 40):
        state = AppState(ram=True)
        for _ in range(reps):
            repl_turn("акула дышит жабрами", state)
        model = state.neurogen
        print("повторов {}: ранг 'ж' на 'акула дышит ':".format(reps),
              rank_of(model, "акула дышит ", "ж"))
    # (2) ранги «жабрами» по шагам на 30 повторах
    state = AppState(ram=True)
    for _ in range(30):
        repl_turn("акула дышит жабрами", state)
    model = state.neurogen
    context = "акула дышит "
    for char in "жабрами":
        print("30 повт., шаг {!r}: ранг".format(char),
              rank_of(model, context, char))
        context = context + char
    # (3) смешанный корпус
    state2 = AppState(ram=True)
    for _ in range(30):
        repl_turn("акула дышит жабрами", state2)
        repl_turn("акула плывёт быстро", state2)
    model2 = state2.neurogen
    print("смешанный: ранг 'ж' на 'акула дышит ':",
          rank_of(model2, "акула дышит ", "ж"))
    print("смешанный: ранг 'б' на 'акула плывёт ':",
          rank_of(model2, "акула плывёт ", "б"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
