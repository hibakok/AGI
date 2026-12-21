# -*- coding: utf-8 -*-
"""Разведка границы 350: ЗАПЯТАЯ В ПРИМЕРАХ ВХОДА — граница
РАЗБОРА пар (synparse), следующий кандидат остатков планов части 11.

Замер снят пробами 347/348 (сцены З/Е): разрез 327/344 ест запятые
входа, чистка входа хранит только дефис/плюс/точку — до подгонки
знак «,» не доходит вовсе. Здесь — живой оборот ДО кода:
какие просьбы с запятыми ВО ВХОДАХ примеров умирают сегодня
и где именно (разбор, чистка, подгонка).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from agi.core import mind  # noqa: E402
from agi.core import synparse  # noqa: E402


def scene(title: str, phrase: str, state=None):
    """Одна сцена: печать фактического ответа живого оборота."""
    print("--- {} ---".format(title))
    print("ВЫ> {}".format(phrase))
    answer = mind.think(phrase, state if state is not None
                        else AppState(ram=True))
    print("АГНИ> {}".format(answer.replace("\n", " | ")[:230]))
    print()
    return answer


def main() -> None:
    print("РАЗВЕДКА 350: запятая в примерах входа (граница разбора)\n")
    # 1. Сортировка частей, вход с запятыми (замер сцены З пробы 347)
    scene("1. расставь части по алфавиту: вход с запятыми",
          "расставь части по алфавиту: кот,сад,дом = дом,кот,сад, "
          "сад,лес,дом = дом,лес,сад")
    # 2. Повтор частей, вход с запятыми
    scene("2. повтори части дважды: вход с запятыми",
          "повтори части дважды: дом,кот = дом,дом,кот,кот")
    # 3. Контроль: те же просьбы с дефисом (живой путь)
    scene("3. КОНТРОЛЬ: то же с дефисом (живой путь)",
          "повтори части дважды: дом-кот = дом-дом-кот-кот")
    # 4. Прямой вопрос к разбору: что возвращает synparse.parse
    print("--- 4. прямой замер synparse.parse ---")
    for phrase in ("повтори части дважды: дом,кот = дом,дом,кот,кот",
                   "повтори части дважды: дом-кот = дом-дом-кот-кот",
                   "расставь части по алфавиту: кот,сад,дом = дом,кот,сад"):
        parsed = synparse.parse(phrase)
        print("parse({!r}) -> {}".format(phrase[:48], parsed))
    print()
    # 5. Разрез примеров: как режутся запятые (граница 327/344)
    print("--- 5. разрез примеров (внутренний) ---")
    for phrase in ("расставь части по алфавиту: кот,сад,дом = дом,кот,сад, "
                   "сад,лес,дом = дом,лес,сад",):
        parsed = synparse.parse(phrase)
        if parsed is None:
            print("parse -> None (примеры не родились вовсе)")
        else:
            subject, examples = parsed
            print("subject: {!r}".format(subject))
            for given, expected in examples:
                print("  пример: {!r} = {!r}".format(given, expected))


if __name__ == "__main__":
    main()
