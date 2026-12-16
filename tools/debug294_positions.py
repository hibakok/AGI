#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Диагностика этапа 294 (ревизия 92): ЧЕМ различаются идентичные фразы.

Живой замер ДО выбора механизма позиционной развязки: находит
ОБА вхождения 4-словного окна «определение москва столица
россии» в ответе «помощи» (26 встреч, живой оборот repl_turn)
и печатает: позиции, продолжения, слова вокруг (контекст 12 слов
слева), дистанцию до конца ответа, число повторяющихся окон.
Заморожен сессией этапа 294 как доказательство выбора:

- пятый-шестой слоты слева ОДИНАКОВЫ («скажите»/«команд») —
  контекст до 6 слов НЕ различает позиции;
- контекст 12 слов слева совпадает наполовину (5 из 12) —
  пятое+ слоты дали бы грязный смешанный сигнал;
- дистанция до конца (157 против 6 слов) НЕНАБЛЮДАЕМА проходу:
  он не знает длину ответа заранее;
- АБСОЛЮТНАЯ позиция (60 против 211) нечестна к меняющимся
  числам «статуса» (сдвигается между встречами).

Выбран НОМЕР ВСТРЕЧИ ОКНА (embedq3.window_repeat) — валюта,
честная к живому опыту.

Запуск: python tools/debug294_positions.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import repl_turn  # noqa: E402

MEETS = 26


def _fresh():
    from agi.core.state import AppState
    return AppState(ram=True)


def main() -> int:
    print("ЗАМЕР 294 — позиции идентичных окон в «помощи»\n")
    state = _fresh()
    for _ in range(MEETS):
        repl_turn("помощь", state)
    from agi.core import twinwalk

    model = state.embed
    reply = repl_turn("помощь", state)
    words = twinwalk.reply_words(model, reply)
    window = ["определение", "москва", "столица", "россии"]
    positions = [i for i in range(len(words))
                 if words[i:i + 4] == window]
    for pos in positions:
        print("поз {}: продолжение «{}», контекст -12: {}, "
              "до конца {} слов".format(
                  pos, words[pos + 4], words[pos - 12:pos],
                  len(words) - pos))
    print("пятый слот слева обеих позиций: «{}»/«{}»".format(
        words[positions[0] - 5] if positions[0] >= 5 else "-",
        words[positions[1] - 5] if positions[1] >= 5 else "-"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
