# -*- coding: utf-8 -*-
"""Зонд батареи этапа 412 (v2 — проверка ГИБРИДНЫХ кандидатов).

Аналитика (регистр .count чувствителен; арифметика кодом):
- пара обязана быть ТОЖДЕСТВОМ Q «число заглавных» (capitals==ответ);
- «сколько букв м» живёт на [("Мама","1"),("Дом","1")] (обе по 1 м);
- «слова длиннее 2» живёт на [("Мама","1"),("Кот","1"),("а бб","0")].
Кандидат [("Мама","1"),("Кот","1"),("кот","0")]: контраст регистра
(Кот/кот) убивает счёт букв (М/м дают 0 на «Кот»), «кот» убивает
N=1 (слов длиннее 1), «Кот» убивает N>=2, «Мама» убивает N>=3.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agi.core import synfit
from agi.core.synbricks import BRICKS

CAPITALS = "сколько заглавных букв в слове"
CAPITALS_Q = "число заглавных"

CANDIDATES = [
    # «Мама Папа = 2» (тождество Q) убивает дверь ПЕРЕД через новый
    # кирпич 421 «заглавные или строчные» -> «сколько букв в»
    # (вердикт «заглавные» несёт одну «в»: Мама Папа -> 1 != 2).
    [("Мама", "1"), ("Кот", "1"), ("кот", "0"), ("Мама Папа", "2")],
]


def main() -> None:
    q = BRICKS[CAPITALS_Q][0]
    for battery in CANDIDATES:
        for given, answer in battery:
            real = q(given)
            if real != answer:
                print("НЕ ТОЖДЕСТВО:", given, real, "!=", answer)
                continue
        moved = synfit._moved_front(CAPITALS_Q, battery)
        found = synfit.fit_subject(CAPITALS, battery)
        print(battery, "->", "moved:", moved, "| fit:", found)


if __name__ == "__main__":
    main()
