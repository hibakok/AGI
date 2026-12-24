# -*- coding: utf-8 -*-
"""Зонд этапа 420: батарея раны 420-А выродилась этапом 422 —
новая семья «слова длиннее {N}» проходит её честно (истинная
семантика просьбы). Чтобы сохранить смысл проверки (подгонка
МНОГОЗНАЧНА — ДВЕ буквы), пара «дк дк = 2» убивает семью
(слов длиннее 3 — ноль) и бутстрап-дерево «если одинаковые
первые → число заглавных» (первые «д», «д» одинаковые —
заглавных ноль != 2), не трогая обе буквы (д = 2, к = 2).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from agi.core import synfamilygate, synparam, syngate
from checklib import repl_turn


def main() -> None:
    wound = [("дом кот бегемот", "1"), ("а бб", "0"),
             ("еж далеко", "1")]
    fixed = wound + [("дк дк", "2")]
    discriminated = fixed + [("кот", "0")]

    print("— fit_all (fixed):", synparam.fit_all(fixed))
    print("— family_candidates (fixed):", synfamilygate.family_candidates(
        "посчитай слова длиннее трёх букв", fixed))
    print("— syngate.candidates (fixed):", syngate.candidates(fixed))
    print("— syngate.candidates (discriminated):",
          syngate.candidates(discriminated))
    print("— family_candidates (discriminated):",
          synfamilygate.family_candidates(
              "посчитай слова длиннее трёх букв", discriminated))

    print("— живой оборот:")
    from agi.core.state import AppState

    state = AppState(ram=True)
    first = repl_turn("посчитай слова длиннее трёх букв: "
                      "дом кот бегемот = 1, а бб = 0, еж далеко = 1, "
                      "дк дк = 2", state)
    print("РЕПЛИКА 1:", first.splitlines()[0][:150])
    taught = repl_turn("посчитай слова длиннее трёх букв: "
                       "дом кот бегемот = 1, а бб = 0, еж далеко = 1, "
                       "дк дк = 2, кот = 0", state)
    print("РЕПЛИКА 2:", taught.splitlines()[0][:150])
    for fresh, truth in (("кот далеко море лес", "1"),
                         ("дом кот", "1"),
                         ("мама папа", "0")):
        answer = repl_turn("посчитай слова длиннее трёх букв: "
                           + fresh, state)
        print("ПРИМЕНЕНИЕ {!r}: {!r} (нужно {!r})".format(
            fresh, answer.strip(), truth))
    print("СУБЪЕКТЫ:", list(state.sandbox.subjects()))


if __name__ == "__main__":
    main()
