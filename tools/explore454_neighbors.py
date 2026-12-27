#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""РАЗВЕДКА 454 (ДО кода) — «что было до/после события»: кандидат
яруса 5 экзамена и следующая ступень фронта длинной речи (АКТ10
сессии 245).

Субстрат ЖИВ с этапа 451 (номера встреч), вопросы начала/конца
взяты этапом 452. Следующая ступень хронологии — ВОПРОС О СОСЕДНЕМ
СОБЫТИИ: «что было после того как юки улеглась» / «что было до
того как…». Замер показывает, разбирается ли оборот живой речи
сегодня (ожидание: мета-разбор — ветви нет), и снимает карту для
следующего этапа: какие формы вопросов живы в русском языке
и как они звучат в живом обороте.

Замер живым оборотом (repl_turn, изоляция): история из этапа 453
(найра/жорф), три вопроса-кандидата. Валюта: названо ли событие-
сосед (правильное), есть ли мета-разбор.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # место в tools/
if not (ROOT / "agi").is_dir():  # черновик лежит в Наработках/СЕССИЯ_N/
    ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import repl_turn  # noqa: E402

STORY = [
    "найра это лисёнок",
    "найра улеглась",
    "найра замёрзла",
    "найра проснулась",
    "найра вышла из норы",
    "найра встретила жорфа",
    "жорф это птица",
    "жорф мудрый",
    "жорф жил на дубе",
    "найра вернулась домой",
]

META_WORDS = ("я знаю", "не знаю", "нейро-модель", "встреча",
              "вывод, не факт", "похоже на форму", "догадка")


def _flat(reply) -> str:
    return " ".join(str(reply).split())


def _is_meta(reply_lower: str) -> bool:
    return any(word in reply_lower for word in META_WORDS)


def _run(ask: str) -> str:
    from agi.core.state import AppState

    state = AppState(ram=True)
    for phrase in STORY:
        repl_turn(phrase, state)
    return _flat(repl_turn(ask, state))


def main() -> None:
    print("=== РАЗВЕДКА 454 (ДО кода, живой оборот) — соседи события ===\n")
    asks = [
        ("что было после того как найра улеглась", "замёрзла"),
        ("что было до того как найра встретила жорфа", "вышла"),
        ("что было перед тем как найра вернулась домой", "встретила"),
    ]
    green = 0
    for ask, expected in asks:
        reply = _run(ask)
        low = reply.lower()
        ok = expected in low and not _is_meta(low)
        green += ok
        print("«{}»:".format(ask))
        print("  ответ: {}".format(reply[:200]))
        print("  ждали «{}»: {} — вердикт: {}\n".format(
            expected, "есть" if expected in low else "нет",
            "зелёный" if ok else "КРАСНЫЙ (ветви нет — карта)"))
    print("=== ИТОГ: {}/3 — материал этапа 454 ===".format(green))


if __name__ == "__main__":
    main()
