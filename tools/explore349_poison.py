# -*- coding: utf-8 -*-
"""Проверка двух гипотез границы 349 (живым оборотом, ДО кода):

Г1. Отравление корня: «растяни частями» (орудная форма, знак)
    выучивает пару («част», «,») словарём знаков 341 — и ТОТ ЖЕ
    корень в «повтори части» (винительная форма, единица) потом
    называет запятую в ЛЮБОЙ просьбе с «част...» — отказ-в-пустоту.

Г2. Молчаливая смена смысла единицы (главный кандидат планов):
    «повтори части дважды» учится разрезу «-», затем тот же
    предмет с буквами/словами/точкой молча переучивается.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from agi.core import mind  # noqa: E402


def main() -> None:
    print("Г1. Отравление корня знаком (живой оборот, одна память)\n")
    one = AppState(ram=True)
    first = mind.think("растяни частями: дом = д,о,м, лес = л,е,с", one)
    print("урок (частями = запятая):")
    print("АГНИ> {}".format(first.replace("\n", " | ")[:150]))
    print("signwords после урока: {}".format(one.signwords.entries()))
    print()
    second = mind.think(
        "повтори части дважды: дом-кот = дом-дом-кот-кот, "
        "сад-лес = сад-сад-лес-лес", one)
    print("та же память, «повтори части» (единица, НЕ знак):")
    print("АГНИ> {}".format(second.replace("\n", " | ")[:230]))
    print()
    print("signwords теперь: {}".format(one.signwords.entries()))

    print("\nГ2. Молчаливая смена смысла единицы — см. explore349_units.py,"
          " сцены 1-4: тот же предмет «повтори части дважды» переучился"
          " на символы (удвой), слова (двойник слов) и точку БЕЗ отказа.")


if __name__ == "__main__":
    main()
