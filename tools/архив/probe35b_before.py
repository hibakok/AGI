#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Историческая проба 35б (guidethink): разрыв НЕ воспроизведён.

Проба показала: интуиция ставит свой мост «млекопитающее» первым
и обход ведёт им — перенос подтверждения в рассуждение остаётся
кандидатом БУДУЩЕЙ ревизии (fresh-проба на новом корпусе).

«Перенос подтверждения в рассуждение» — названный ревизией 34
остаток: guidethink.intuition ведёт обход продолжениями
follows_words БЕЗ мин-этажа — прямой опыт субъекта не отличим
от чужого продолжения действия. Сценарий: факты «кит это
млекопитающее» + «млекопитающее дышит лёгкими» — мост «млекопитающее»
живёт в прямом индексе кита; параллельная тема («акула это рыба»,
«рыба дышит жабрами») топит индекс продолжений чужими словами.
Проба: входит ли СВОЙ мост «млекопитающее» в интуицию первым
и ведёт ли обход догадкой к нему.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.core.state import AppState
from agi.console import repl


def main() -> None:
    from agi.core import guidethink

    state = AppState(ram=True)
    speech = (
        "кит это млекопитающее",
        "млекопитающее дышит лёгкими",
        "волк это млекопитающее",
        "дельфин это млекопитающее",
        "млекопитающее кормит детёнышей молоком",
        "кит плавает в океане",
        "кит огромный",
        "акула это рыба",
        "рыба дышит жабрами",
        "акула плавает в море",
    )
    for phrase in speech:
        repl.turn(phrase, state)
    from agi.core import factkind, triples
    triples.set_triple(state.memory, "кит", "млекопитающее",
                        factkind.TALK)
    triples.set_triple(state.memory, "млекопитающее", "лёгкие",
                        factkind.TALK)
    model = state.embed
    print("индекс «кит»:", model._follows.get("кит"))
    hints = guidethink.intuition(model, "кит", "лёгкими")
    print("интуиция (кит -> лёгкими):", hints[:8])
    result = guidethink.walk(state.memory, "кит", "лёгкими", state,
                             state.relations)
    print("walk:", result)


if __name__ == "__main__":
    main()
