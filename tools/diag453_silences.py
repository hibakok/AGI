#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ДИАГНОСТИКА 453 — почему история «найра» умирает (0/4 пробы).

Проба 453 показала 0/4: рассказа нет, сводки совы нет, начала нет,
порядка нет — при этом нейро-модель ВИДИТ слова («проснулась норы
туру тура») и «найра» знакома встречаемостью. Значит фразы НЕ
записались знанием. Диагноз по коду и живому прогону: реплика за
репликой — кто ответил, что осталось в памяти, что в складе
кандидатов; затем прямой вызов кирпичиков (episode_sides,
storylisten.heard, actionhear) на каждой фразе.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import repl_turn  # noqa: E402

STORY = [
    "найра это лисёнок",
    "найра проснулась",
    "найра вышла из норы",
    "найра встретила жорфа",
    "жорф мудрый",
    "жорф жил на дубе",
    "найра вернулась домой",
]


def main() -> None:
    from agi.core.state import AppState
    from agi.core import storylisten, actionhear, text

    state = AppState(ram=True)
    print("=== ПОРЕПЛИЧНЫЙ ПРОГОН ===")
    for phrase in STORY:
        reply = " ".join(str(repl_turn(phrase, state)).split())
        # прямой вызов кирпичиков на СВЕЖЕМ месте потока
        sides = storylisten.episode_sides(phrase)
        act = actionhear.action_sides(
            phrase, state.nounwords.entries())
        print("\nРЕПЛИКА: {}".format(phrase))
        print("  ответ программы: {}".format(reply[:150]))
        print("  episode_sides: {}".format(sides))
        print("  action_sides: {}".format(act))
    print("\n=== ПАМЯТЬ ПОСЛЕ ИСТОРИИ ===")
    for key, value in state.memory.items():
        print("  «{}» = {} (вид: {}, порядок: {})".format(
            key, value, state.memory.kind(key),
            state.memory.order_of(key)))
    print("\n=== КАНДИДАТЫ СВЯЗЕЙ ===")
    for candidate in state.relations.candidates():
        print("  «{}»".format(candidate))
    print("\n=== ЭПИЗОДЫ ГЕРОЯ (storylisten.episodes) ===")
    print("  найра:", storylisten.episodes("найра", state))
    print("  тура:", storylisten.episodes("тура", state))
    print("\n=== РАЗБОР ФОРМ ГЕРОЯ ===")
    from agi.core import morph
    for word in ("найра", "найра.", "туру", "тура"):
        print("  stem({!r}) = {!r}".format(word, morph.stem(word)))
    print("\n=== same_hero ===")
    print("  найра/найра:", storylisten.same_hero("найра", "найра"))
    print("  найра/найра.:", storylisten.same_hero("найра", "найра."))


if __name__ == "__main__":
    main()
