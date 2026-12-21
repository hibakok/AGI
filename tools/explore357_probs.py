# -*- coding: utf-8 -*-
r"""РАЗВЕДКА 357 (уверенность) — числа softmax на правде и мусоре.

Вопросы:
(1) какова вероятность argmax-символа на хвосте « акула дышит »
    на НЕСОШЕДШЕЙСЯ модели (30 повторов, argmax='ааа' мусор);
(2) каков ВТОРОЙ кандидат распределения там же (гипотеза: «ж»);
(3) какова вероятность на сошедшейся модели (60 повторов, 'жабрами');
(4) убивает ли альтернативная дверь мусор и рождает ли правду
    на смешанном корпусе (две правды, один субъект).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402


def top3(model, context):
    """Топ-3 символа распределения: [(символ, вероятность), …]."""
    trainer = model._trainer
    if any(char not in model._codes for char in context):
        return None
    window = trainer._input(model, context)
    hidden = trainer._hidden(model, window)
    scores = trainer._scores(model, hidden)
    top = max(scores)
    exps = [pow(2.718281828, value - top) for value in scores]
    total = sum(exps)
    ranked = sorted(range(len(scores)), key=lambda i: -exps[i] / total)
    return [(model._chars[i], round(exps[i] / total, 3))
            for i in ranked[:3]]


def main() -> int:
    # НЕСОШЕДШАЯСЯ модель: 30 повторов
    state = AppState(ram=True)
    for _ in range(30):
        repl_turn("акула дышит жабрами", state)
    model = state.neurogen
    print("30 повторов, топ-3 на ' акула дышит ':", top3(model, " акула дышит "))
    print("30 повторов, топ-3 на ' акула дышит а':", top3(model, " акула дышит а"))
    print("30 повторов, топ-3 на ' акула дышит ж':", top3(model, " акула дышит ж"))
    # СОШЕДШАЯСЯ: 60 повторов
    state2 = AppState(ram=True)
    for _ in range(60):
        repl_turn("акула дышит жабрами", state2)
    model2 = state2.neurogen
    print("60 повторов, топ-3 на ' акула дышит ':", top3(model2, " акула дышит "))
    # СМЕШАННЫЙ: две правды одного субъекта
    state3 = AppState(ram=True)
    for _ in range(30):
        repl_turn("акула дышит жабрами", state3)
        repl_turn("акула плывёт быстро", state3)
    model3 = state3.neurogen
    print("смешанный, топ-3 ' акула дышит ':", top3(model3, " акула дышит "))
    print("смешанный, топ-3 ' акула плывёт ':", top3(model3, " акула плывёт "))
    print("смешанный, топ-3 'кула дышит ж':", top3(model3, "кула дышит ж"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
