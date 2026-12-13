#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Живая проба ДО кода: интонация вопроса и отрицание тройки (этапы 250–251).

Разрывы, названные ревизией 51 (по КОДУ и живой пробе, не по докам):

1. ЗНАК ВОПРОСА — КАНАЛ УТВЕРЖДЕНИЯ. Фраза с «?» ФАКТИЧЕСКИ
   выслушивалась как утверждение и писала знание: text.normalize
   режет знаки ДО всех разборов, ни один писатель знания не видит,
   был ли вопрос. Пути мусора по коду (все измерены пробой):
   (а) «москва это столица россии?» — выслушивание троек пишет
       факт «из разговора»;
   (б) «лондон находится в британии?» при выученной связи —
       relationlisten.heard пишет факт «из разговора».
   Человек, спросивший «москва это столица россии?», не утверждал
   этого — а программа ЗАПОМНИЛА.

2. ОТРИЦАНИЕ ТРОЙКИ НЕПРАВИМО. «кит это рыба» (неверное знание)
   + «кит это не рыба» (поправка живой речи) = поправка ИГНОРИ-
   РУЕТСЯ: ветвь спора отвечает «знание одно — скажите новое
   определение», но ЛЮБОЕ определение с «не» попадает в ту же
   ветвь — петля обучения ЗАМКНУТА В ТУПИКЕ, неверный факт живёт
   в памяти навсегда.

Проба — измерение, не экзамен: печатает ФАКТИЧЕСКОЕ поведение
программы на этих фразах (как оно есть сейчас).
Запуск: python tools/probe250_before.py
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import isolated_data_dir  # noqa: E402

from agi.core.state import AppState  # noqa: E402
from agi.console import repl  # noqa: E402


def _say(phrase: str, state: AppState) -> str:
    """Одна реплика живого диалога."""
    return repl.turn(phrase, state)


def probe_question_mark() -> None:
    """Разрыв 1: знак вопроса — канал утверждения (измерение)."""
    # (а) тройка со «?»
    state = AppState(ram=True)
    first = _say("москва это столица россии?", state)
    wrote = state.memory.get_fact("москва это столица россии")
    print("1а) «москва это столица россии?» -> {}".format(first[:90]))
    print("    в памяти: {} = {!r} {}".format(
        "москва это столица россии", wrote,
        "(НАПИСАЛОСЬ как факт)" if wrote is not None else "(не написалось)"))

    # (б) связь со «?»
    state2 = AppState(ram=True)
    _say("париж находится в франции", state2)
    _say("москва находится в россии", state2)  # связь «находится в» рождена
    second = _say("лондон находится в британии?", state2)
    wrote2 = state2.memory.get_fact("лондон находится в британии")
    print("1б) «лондон находится в британии?» (связь выучена) -> {}"
          .format(second[:90]))
    print("    в памяти: {} = {!r} {}".format(
        "лондон находится в британии", wrote2,
        "(НАПИСАЛОСЬ как факт)" if wrote2 is not None else "(не написалось)"))

    # (в) контроль: утверждение без «?»
    state3 = AppState(ram=True)
    third = _say("париж это столица франции", state3)
    wrote3 = state3.memory.get_fact("париж это столица франции")
    print("1в) контроль «париж это столица франции» (без «?») -> {}"
          .format(third[:90]))
    print("    в памяти: {} = {!r} {}".format(
        "париж это столица франции", wrote3,
        "(НАПИСАЛОСЬ — путь знания жив)" if wrote3 is not None
        else "(не написалось — ПУТЬ ЗНАНИЯ СЛОМАН!)"))


def probe_negation() -> None:
    """Разрыв 2: поправка отрицанием — тупик (измерение)."""
    # (а) поправка неверного факта
    state = AppState(ram=True)
    first = _say("кит это рыба", state)
    wrote = state.memory.get_fact("кит это рыба")
    print("2а) «кит это рыба» -> {}; в памяти: {!r}".format(
        first[:70], wrote))
    second = _say("кит это не рыба", state)
    still = state.memory.get_fact("кит это рыба")
    print("    «кит это не рыба» (поправка) -> {}".format(second[:110]))
    print("    неверный факт после поправки: {!r} {}".format(
        still, "(ЖИВ — тупик)" if still is not None else "(убран — поправка)"))

    # (б) повтор поправки
    third = _say("кит это не рыба", state)
    still2 = state.memory.get_fact("кит это рыба")
    print("2б) повтор поправки -> {}; факт: {!r}".format(
        third[:70], still2))

    # (в) контроль: чистое отрицание без знания
    state2 = AppState(ram=True)
    fourth = _say("пингвин не летает", state2)
    print("2в) контроль «пингвин не летает» (без «это», без знания) -> {}"
          .format(fourth[:90]))


def main() -> int:
    """Запуск пробы: печатает измеренное поведение (выход 0 всегда)."""
    folder = isolated_data_dir()
    try:
        probe_question_mark()
        probe_negation()
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("\nПРОБА ДО: поведение измерено (см. выше).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
