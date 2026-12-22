# -*- coding: utf-8 -*-
r"""РАЗВЕДКА 377 — где рвётся цепочка лжи скелета (живой оборот).

Проба 377 (сцены А/Б) показала: ветвь объяснения МОЛЧИТ на вопросах
о предметах вне примеров, а отвечают роли/догадка. Диагноз по шагам:

1. пары склада (state.explain.items) — дошли ли примеры;
2. property_of по предметам — слышатся ли свойства;
3. fit — собирается ли программа (какой гейт отказал);
4. apply(щука) — что вернуло бы применение.

Запуск: python tools/explore377_skeleton.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import explainmake, explainquery, predanswer  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402

WORLD = (
    "москва это город", "москва красивая",
    "берлин это город", "берлин старый",
    "щука это рыба", "щука хищная",
)
EXAMPLES = ("объясни москва = город который красивая",
            "объясни берлин = город который старый")


def main() -> None:
    state = AppState(ram=True)
    for _ in range(4):
        for phrase in WORLD:
            repl_turn(phrase, state)
    for phrase in EXAMPLES:
        repl_turn(phrase, state)
    print("= склад примеров =")
    for pair in state.explain.items():
        print("   ", pair)
    print("= ключи памяти (первые 25) =")
    for key, value in list(state.memory.items())[:25]:
        print("    {!r} -> {!r}".format(key, value))
    print("= свойства =")
    for word in ("москва", "берлин", "щука"):
        print("    property_of({!r}) = {!r}".format(
            word, explainquery.property_of(word, state)))
    print("= классы =")
    for word in ("москва", "берлин", "щука"):
        print("    class_of({!r}) = {!r}".format(
            word, explainquery.class_of(word, state)))
    print("= fit =")
    program = explainmake.fit(list(state.explain.items()), state)
    print("    программа: {!r}".format(program))
    if program is not None:
        for word in ("москва", "берлин", "щука", "робот"):
            print("    apply({!r}) = {!r}".format(
                word, explainmake.apply(program, word, state)))
    # прямой замер: что бы ответила программа, будь свойства живы
    print("= хвост свойства у predanswer =")
    for key, _value in list(state.memory.items()):
        tail = predanswer._predicate_tail(key, "москва", state)
        if tail is not None:
            print("    москва: хвост {!r} из {!r}".format(tail, key))
            break
    else:
        print("    москва: хвоста НЕТ — свойства не слышны вовсе")
    sys.exit(0)


if __name__ == "__main__":
    main()
