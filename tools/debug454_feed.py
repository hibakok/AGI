#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Отладка 454: где рвётся цепочка корма (причины, захват, пара, попытка)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import repl_turn  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from agi.core import forge_feed, mind  # noqa: E402


def probe_turn(text, state):
    """Оборот с печатью причины."""
    from agi.console import commands, repl
    reply = repl.turn(text, state)
    print("REPL {!r} -> reason={!r}".format(text[:40], state.last_reason))
    return reply


def main():
    state = AppState(ram=True)
    print("== 1. вопрос-провал ==")
    probe_turn("сколько букв в слове хун", state)
    print("waiting после вопроса:", state.forgefeed._waiting)
    print("split:", forge_feed.split_question("сколько букв в слове хун"))
    print("admitted:",
          forge_feed.admitted_unknown(state.last_reason or ""))
    print("== 2. ответ человека ==")
    r = probe_turn("три", state)
    print("пары после ответа:",
          state.forgefeed.pairs_of("сколько букв в слове"))
    print("== 3. второй вопрос (догадка?) ==")
    probe_turn("сколько букв в слове норэ", state)
    print("waiting:", state.forgefeed._waiting)
    print("admitted:",
          forge_feed.admitted_unknown(state.last_reason or ""))
    print("== 4. второй ответ ==")
    r = probe_turn("четыре", state)
    print("ОТВЕТ НА «четыре» ПОЛНОСТЬЮ:", r)
    print("пары:", state.forgefeed.pairs_of("сколько букв в слове"))
    print("предметы песочницы:", state.sandbox.subjects())
    print("== 5. прямой вызов attempt ==")
    grown = forge_feed.attempt(state)
    print("attempt ->", (grown or "None")[:200])
    print("пары после attempt:",
          state.forgefeed.pairs_of("сколько букв в слове"))
    print("== 6. прямой try_subject ==")
    from agi.core import forge
    res = forge.try_subject(
        "сколько букв в слове",
        [("хун", "3"), ("норэ", "4")], state)
    print("try_subject ->", (res[0][:150] if res else "None"))
    print("предметы песочницы:", state.sandbox.subjects())


if __name__ == "__main__":
    main()
