#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Диагностика 459: где физически живёт знание «акула дышит жабрами».

Проба ДО кода показала: вопрос выбора «кот или акула дышит жабрами»
проглатывается выслушиванием как фантом-связь. Для шага проверки
петли нужен READ-ONLY кирпичик чтения этого знания (нельзя звать
think_with_source: ложная гипотеза «кот дышит жабрами» обучит
выслушивание и нейро-модель). Замеряет, каким хранилищем и ключом
живёт выученная связь, и какие готовые функции читают её без записи.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import repl_turn  # noqa: E402


def main() -> int:
    state = None
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("акула дышит жабрами", state)
    repl_turn("кот дышит лёгкими", state)

    print("=== memory facts (первые 10) ===")
    for key in list(state.memory._facts)[:10] if hasattr(state.memory, "_facts") else []:
        print("  {!r} -> {!r} ({})".format(
            key, state.memory.get_fact(key), state.memory.kind(key)))

    print("=== triples.about('акула') ===")
    from agi.core import triples
    for row in triples.about(state.memory, "акула"):
        print("  ", row)

    print("=== relations store ===")
    rel = state.relations
    for name in dir(rel):
        if name.startswith("_"):
            continue
        attr = getattr(rel, name)
        if not callable(attr):
            print("  атрибут {} = {!r}".format(name, attr))
    # пробуем типичные читатели
    for probe in ("акула", "кот"):
        print("=== readers для {!r} ===".format(probe))
        for fname, args in (
            ("pairs_of", (probe,)),
            ("values_of", (probe, "дышит")),
            ("links_of", (probe,)),
            ("about", (probe,)),
        ):
            fn = getattr(rel, fname, None)
            if fn is None:
                continue
            try:
                print("  {}{} = {!r}".format(fname, args, fn(*args)))
            except Exception as exc:  # диагностика: любые формы годятся
                print("  {}{} !! {}".format(fname, args, exc))

    print("=== facts.fact_lookup('акула дышит жабрами') ===")
    from agi.core import facts
    print("  ", facts.fact_lookup("акула дышит жабрами", state))

    print("=== relforms.question('акула дышит жабрами') ===")
    from agi.core import relforms
    for nm in ("question", "reply", "link_reply"):
        fn = getattr(relforms, nm, None)
        if fn is None:
            continue
        try:
            print("  {} = {!r}".format(nm, fn("акула дышит жабрами", state)))
        except Exception as exc:
            print("  {} !! {}".format(nm, exc))

    print("=== state.relations внутренности ===")
    for name in ("_pairs", "_store", "_links"):
        attr = getattr(rel, name, None)
        if attr is not None:
            items = list(attr.items())[:10] if hasattr(attr, "items") else attr[:10]
            print("  {}: {!r}".format(name, items))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
