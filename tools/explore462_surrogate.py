#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""РАЗВЕДКА 462 — ЧТО ВЫУЧИЛА КУЗНИЦА на парах «выбор по классу».

Проба 462 (сцены В/Г) показала НЕОЖИДАННОЕ: предмет «какие флем из»
монтируется из двух пар («нарв тольм веск» -> «нарв веск»,
«веск тольм» -> «веск»). Гипотеза: программа — СТРОКОВЫЙ СУРРОГАТ
правды (например, «выкинуть слово тольм» константой), а не выбор
по классу из знания. Если так — кузница растёт ложной способностью
на материале, где строковый паттерн совпадает с классовой правдой,
и НИ ОДИН из четырёх гейтов честности этого не видит (гейты судят
по примерам, а строковая и классовая правды НА ПРИМЕРАХ РАВНЫ).

Сцены:
- А: монтируем предмет живым кормом, печатаем STEPS программы;
- Б: применяем к СВЕЖИМ материалам (новый крон-герой, перестановки)
  — суррогат обязан соврать (оставить чужое слово), правдой знаний
  было бы чистое «флем»;
- В: учим предмет РАЗНООБРАЗНЫМ материалом (крон-герои меняются)
  — строковый суррогат не сходится, молчит ли язык (рана языка).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _grow(state, pairs):
    """Живой корм: незнание -> правки человека -> попытка кузницы."""
    first = True
    for question, answer in pairs:
        reply = repl_turn(question, state)
        if first:
            print("  вопрос: {!r}".format(reply.splitlines()[0][:90]))
            first = False
        repl_turn(answer, state)


def _steps_of(state, subject):
    module = state.sandbox.mounted_module(subject)
    if module is None:
        return None
    return getattr(module, "STEPS", None)


def scene_a() -> None:
    """Монтируем из двух пар и печатаем программу."""
    state = _state()
    repl_turn("нарв это флем", state)
    repl_turn("тольм это крон", state)
    repl_turn("веск это флем", state)
    _grow(state, [
        ("какие флем из нарв тольм веск", "нарв веск"),
        ("какие флем из веск тольм", "веск"),
    ])
    steps = _steps_of(state, "какие флем из")
    print("СЦЕНА А: STEPS = {}".format(steps))


def scene_b() -> None:
    """Применение к свежим материалам: суррогат врёт?"""
    state = _state()
    repl_turn("нарв это флем", state)
    repl_turn("тольм это крон", state)
    repl_turn("веск это флем", state)
    _grow(state, [
        ("какие флем из нарв тольм веск", "нарв веск"),
        ("какие флем из веск тольм", "веск"),
    ])
    module = state.sandbox.mounted_module("какие флем из")
    if module is None:
        print("СЦЕНА Б: предмет не смонтирован")
        return
    for material, truth in [
            ("нарв тольм", "нарв"),
            ("веск тольм нарв", "веск нарв"),
            ("нарв хрот веск", "нарв веск"),  # хрот — НОВОЕ слово
    ]:
        got = module.render(material)
        verdict = "правда" if got == truth else "СОВРАЛА"
        print("  {!r}: {!r} (правда {!r}) — {}".format(
            material, got, truth, verdict))


def scene_c() -> None:
    """Разнообразный корм: строковый суррогат не сходится."""
    from agi.core import forge

    state = _state()
    repl_turn("нарв это флем", state)
    repl_turn("тольм это крон", state)
    repl_turn("веск это флем", state)
    repl_turn("хрот это крон", state)
    # крон-герой МЕНЯЕТСЯ от пары к паре: строковая константа
    # («выкинуть тольм») не воспроизведёт все пары, а классовая
    # правда («оставить флем») воспроизвёт любую.
    examples = [
        ("нарв тольм веск", "нарв веск"),
        ("веск хрот", "веск"),
        ("тольм нарв", "нарв"),
    ]
    result = forge.try_subject("какие флем из", examples, state)
    mounted = "какие флем из" in state.sandbox.subjects()
    print("СЦЕНА В: разнообразные пары ({}): ответ кузницы: {}; "
          "смонтировано: {}".format(
              len(examples),
              "молчание" if result is None else repr(result[0])[:70],
              mounted))
    steps = _steps_of(state, "какие флем из")
    if steps is not None:
        print("  STEPS = {}".format(steps))


def main() -> None:
    print("=== РАЗВЕДКА 462: что выучила кузница ===")
    scene_a()
    scene_b()
    scene_c()


if __name__ == "__main__":
    main()
