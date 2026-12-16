#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Диагностика этапа 294 (ревизия 92): валидность дистанции до конца.

Живой замер ДО выбора механизма: проход двойника (walk_state)
на 27-й встрече «помощи» — расхождения, длина прохода против
длины ответа, первое расхождение в процентах ответа. Заморожен
сессией этапа 294 как доказательство выбора: развязка
«знаком близости конца» и «дистанцией до конца» НЕНАБЛЮДАЕМА
проходу — он не знает длину ответа заранее (маршрут поглощения
идёт БЕЗ ответа ветви); абсолютная позиция нечестна к живому
опыту «статуса». Выбран НОМЕР ВСТРЕЧИ ОКНА
(embedq3.window_repeat) — наблюдаемый и честный сигнал.

Запуск: python tools/debug294_signal.py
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
    print("ЗАМЕР 294 — валюта прохода против дистанции до конца\n")
    state = _fresh()
    for _ in range(MEETS):
        repl_turn("помощь", state)
    from agi.core import twinwalk

    model = state.embed
    reply = repl_turn("помощь", state)
    words = twinwalk.reply_words(model, reply)
    tail = state.twin.tail("команда «помощь»")
    ask = model.own.ask_words()
    walked, complete = twinwalk.walk_state(model, tail, ask)
    diffs = sum(1 for w, t in zip(walked, words) if w != t)
    print("расхождений: {} из {} (замер ДО кода этапа: 2)".format(
        diffs, len(words)))
    print("длина ответа: {}, длина прохода: {}, завершён: {}".format(
        len(words), len(walked), complete))
    return 0


if __name__ == "__main__":
    sys.exit(main())
