#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАМЕР 462 (ПОСЛЕ кода) — форма «знание»: орган роста читает знание.

Лечение — ЭТАП 462 (0.447.0): ПЯТАЯ форма языка кузницы
«знание» (отбор слов материала по классу из ЖИВОЙ таблицы
знания). Та же валюта замера, что у пробы ДО (tools/
probe462_before.py, все три раны КРАСНЫЕ):

СЦЕНА А (контроль): знание живо — «что такое нарв» -> «флем».
СЦЕНА Б (рана 1 — слепота, лечится ЗНАНИЕМ в диалоге): та же
  память; вопрос «какие флем из нарв тольм веск» — после того
  как человек научил предмет ДВУМЯ правками (живой корм),
  способность смонтировалась и отвечает знанием. Проверка
  ПОСЛЕ МОНТАЖА: вопрос отвечает «нарв веск» (выбор по классу).
СЦЕНА В (рана 2 — фантом, лечится ПРИОРИТЕТОМ знания): тот же
  материал, что растил суррогат сортировки; теперь монтируется
  форма «знание» (не строки), и СВЕЖИЙ материал с новым кроном
  «веск борн нарв» отвечает правдой «веск нарв» — борн (крон)
  не surviving.
СЦЕНА Г (рана 3 — немота): разнообразный корм (крон-герои
  меняются) — правда знания теперь ВЫРАЗИМА: кузница находит её
  и монтирует (STEPS формы «знание», не сортировка).

Маркеры: выдуманные герои нарв/тольм/веск/борн/флем/крон
(те же, что в пробе ДО — одна валюта материала).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach(state) -> None:
    """Живая память: определения выдуманных героев."""
    repl_turn("нарв это флем", state)
    repl_turn("тольм это крон", state)
    repl_turn("веск это флем", state)
    repl_turn("борн это крон", state)


def scene_a() -> None:
    """Контроль: знание живо и читается ветвью фактов."""
    state = _state()
    _teach(state)
    reply = repl_turn("что такое нарв", state)
    print("СЦЕНА А: ответ: {!r}".format(reply))
    ok = "флем" in reply.lower()
    print("  {} (знание живо: нарв = флем)".format(
        "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ"))


def _result_of(reply: str) -> str:
    """Результат применения из ответа: хвост после последнего «:».

    Урок 252 (проба проверяет результат СТРОГО): полный ответ
    цитирует и материал («применён к «нарв тольм веск»»), и слово
    «тольм» в цитате — НЕ ложь результата. Судим только результат.
    """
    return reply.rsplit(":", 1)[-1] if ":" in reply else reply


def scene_b() -> None:
    """Рана 1 излечена: живой корм рождает способность знания."""
    state = _state()
    _teach(state)
    # Живой корм: честное незнание + правки человека (минимум
    # примеров кузницы) — кузница монтирует способность.
    repl_turn("какие флем из нарв тольм веск", state)
    repl_turn("нарв веск", state)
    repl_turn("какие флем из веск тольм", state)
    reply = repl_turn("веск", state)
    mounted = "какие флем из" in state.sandbox.subjects()
    module = state.sandbox.mounted_module("какие флем из")
    steps = getattr(module, "STEPS", None) if module else None
    after = repl_turn("какие флем из нарв тольм веск", state)
    print("СЦЕНА Б: смонтировано: {}; STEPS: {}".format(mounted, steps))
    print("  ответ после монтажа: {!r}".format(after.splitlines()[0][:90]))
    result = _result_of(after).lower()
    ok = (mounted and steps and steps[0] == "знание"
          and "нарв" in result and "веск" in result
          and "тольм" not in result)
    print("  {} (выбор по классу из знания: нарв И веск, БЕЗ тольм)".format(
        "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ"))


def scene_c() -> None:
    """Рана 2 излечена: свежий материал — правдой знания, не фантом."""
    state = _state()
    _teach(state)
    repl_turn("какие флем из нарв тольм веск", state)
    repl_turn("нарв веск", state)
    repl_turn("какие флем из веск тольм", state)
    repl_turn("веск", state)
    # Свежий материал: борн определён в памяти (крон), но НЕ был
    # в примерах учения. Фантом сортировки врал бы «веск борн».
    reply = repl_turn("какие флем из веск борн нарв", state)
    print("СЦЕНА В: ответ: {!r}".format(reply.splitlines()[0][:90]))
    result = _result_of(reply).lower()
    ok = ("веск" in result and "нарв" in result
          and "борн" not in result)
    print("  {} (правда по знанию: веск И нарв, БЕЗ борн)".format(
        "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ"))


def scene_d() -> None:
    """Рана 3 излечена: разнообразный корм — правда знания выразима."""
    state = _state()
    _teach(state)
    # Крон-герой меняется, флем-герой то раньше, то позже по
    # алфавиту — строковые суррогаты не сходятся; правда знания
    # (одна на весь материал) — теперь выразима формой.
    for question, answer in [
            ("какие флем из нарв тольм веск", "нарв веск"),
            ("какие флем из веск тольм", "веск"),
            ("какие флем из борн веск", "веск")]:
        repl_turn(question, state)
        repl_turn(answer, state)
    mounted = "какие флем из" in state.sandbox.subjects()
    module = state.sandbox.mounted_module("какие флем из")
    steps = getattr(module, "STEPS", None) if module else None
    print("СЦЕНА Г: смонтировано: {}; STEPS: {}".format(mounted, steps))
    ok = mounted and steps and steps[0] == "знание"
    print("  {} (правда знания монтируется на разнообразном материале)".format(
        "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ"))


def main() -> None:
    print("=== ЗАМЕР 462 (ПОСЛЕ кода): орган роста читает знание ===")
    scene_a()
    scene_b()
    scene_c()
    scene_d()


if __name__ == "__main__":
    main()
