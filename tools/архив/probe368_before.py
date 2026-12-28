# -*- coding: utf-8 -*-
r"""ЖИВАЯ ПРОБА 368 ДО КОДА — «ЗАПРОСЫ СЛОТОВ: КЛАСС И ОБЪЕКТ
СВЯЗИ» (шаги 3–4 задачи Наработки/ЗАДАЧА_новый_род_программы_
над_знанием.md; шаги 1–2 — этапы 366–367).

КОНТЕКСТ ПО КОДУ (не по документации). С этапа 367 склад держит
пары примеров и выравнивание даёт скелет+слоты (чистая комбинаторика).
Рождение программы требует ЗАПРОСОВ к знанию: каждый слот обязан
наполняться запросом, воспроизводящим его значения на ВСЕХ примерах
(кандидаты v1: класс предмета — тройка «X это Y»; объект связи —
«X <глагол> <объект>»). Эта проба меряет, что материал запросов
ЖИВ, а подгонки НЕТ:

- СЦЕНА А: два примера ОДНОСЛОТОВОГО материала («зверь» / «рыба» —
  классы разные, слот один) — что отвечает «объясни X» сегодня
  (роли — только классом, без программы);
- СЦЕНА Б: материал запросов в состоянии: класс каждого предмета
  (тройка), объект связи каждого предмета (факт «X <глагол> Y»)
  — всё, что нужно запросам, живо;
- СЦЕНА В: материал ДВУХСЛОТОВОГО случая (класс + объект связи:
  «зверь который дышит лёгкими» / «рыба которая дышит жабрами»)
  — слот-верб общий, слот-объект разный: меряет, что программа
  «<класс> который дышит <объект>» сегодня не собирается НИГДЕ.

Проба — измерение, не экзамен: выходной код всегда 0.
Запуск: python tools/probe368_before.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core import triples  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402

# Материал А (однослотовый): классы двух предметов + примеры.
TEACH_CLASSES = ("кит это зверь", "акула это рыба")
EXAMPLE_KIT = "объясни кит = зверь"
EXAMPLE_SHARK = "объясни акула = рыба"

# Материал В (двухслотовый: класс + объект связи).
TEACH_FULL = ("кит это зверь", "кит дышит лёгкими",
              "акула это рыба", "акула дышит жабрами")
EXAMPLE_FULL_KIT = "объясни кит = зверь который дышит лёгкими"
EXAMPLE_FULL_SHARK = "объясни акула = рыба которая дышит жабрами"


def scene_a() -> None:
    """А: однослотовый материал — что отвечает вопрос сегодня."""
    print("Сцена А: ОДНОСЛОТОВЫЙ МАТЕРИАЛ (класс)")
    state = AppState(ram=True)
    for phrase in TEACH_CLASSES:
        repl_turn(phrase, state)
    repl_turn(EXAMPLE_KIT, state)
    repl_turn(EXAMPLE_SHARK, state)
    answer = repl_turn("объясни кит", state)
    print("  «объясни кит» -> «{}»".format(answer[:110]))
    print("  примеров в складе: {}".format(
        state.explain.count() if hasattr(state, "explain") else "?"))
    print("  (после кода: программа «<класс предмета>» рождается "
          "из двух примеров и отвечает «объясни X» составленным)")


def scene_b() -> None:
    """Б: материал запросов — класс и объект связи живы."""
    print("Сцена Б: МАТЕРИАЛ ЗАПРОСОВ (знание в состоянии)")
    state = AppState(ram=True)
    for phrase in TEACH_FULL:
        repl_turn(phrase, state)
    for word in ("кит", "акула"):
        found = triples.lookup(state.memory, word)
        print("  класс «{}»: {}".format(
            word, found[1] if found else None))
    for key, _value in state.memory.items():
        if key.startswith("кит ") or key.startswith("акула "):
            print("  факт связи: «{}» = «{}»".format(key, _value))


def scene_c() -> None:
    """В: двухслотовый материал — программы нет нигде."""
    print("Сцена В: ДВУХСЛОТОВЫЙ МАТЕРИАЛ (класс + объект)")
    state = AppState(ram=True)
    for phrase in TEACH_FULL:
        repl_turn(phrase, state)
    repl_turn(EXAMPLE_FULL_KIT, state)
    repl_turn(EXAMPLE_FULL_SHARK, state)
    answer = repl_turn("объясни кит", state)
    print("  «объясни кит» -> «{}»".format(answer[:110]))
    answer = repl_turn("объясни дельфин", state)
    print("  «объясни дельфин» (перенос) -> «{}»".format(
        answer[:110]))
    print("  (после кода: перенос отвечает классом дельфина, "
          "если он известен)")


def main() -> int:
    scene_a()
    print()
    scene_b()
    print()
    scene_c()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
