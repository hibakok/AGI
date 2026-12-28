# -*- coding: utf-8 -*-
r"""ЖИВАЯ ПРОБА 367 ДО КОДА — «СКЛАД ПРИМЕРОВ + ВЫРАВНИВАНИЕ»
(шаг 2 задачи Наработки/ЗАДАЧА_новый_род_программы_над_знанием.md;
шаг 1 — этап 366, tools/probe366_before.py).

КОНТЕКСТ ПО КОДУ (не по документации). Род «программы над знанием»
учится примерами-объяснениями «объясни X = <слова>»: с этапа 366
голова прячется и ТЕЛО учит дороги знания (связи/тройки) — но сама
ПАРА ПРИМЕРА (предмет, слова) НЕ ПОМНИТСЯ НИГДЕ: род не может
ни собрать примеры двух предметов, ни выровнять их в скелет+слоты
(замер разведки 366: материал выравнивания живёт — общий скелет
[«зверь», «который»] и слоты [«дышит» «лёгкими»] / [«питается»
«рыбой»] выводимы из самих примеров). Эта проба меряет щель:

- СЦЕНА А: два примера разных предметов живым оборотом — есть ли
  в состоянии склад примеров (state.explain), переживает ли он
  перезапуск;
- СЦЕНА Б: слова двух примеров — что честно выводимо комбинаторикой
  выравнивания (в лоб, одной длины): общие слова — скелет,
  различия — слоты; замер печатает материал руками (то, что
  кирпичик выравнивания обязан собрать сам);
- СЦЕНА В: границы выравнивания — примеры РАЗНОЙ длины («зверь
  который дышит» / «рыба»), полностью одинаковые слова при разных
  предметах (слотов нет — программа не о знании), предмет в своём
  же ответе («объясни кит = зверь который дышит как кит» — слово
  предмета обязано стать placeholder'ом, не мусором слота).

Проба — измерение, не экзамен: выходной код всегда 0.
Запуск: python tools/probe367_before.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402

# Живое знание о двух предметах (материал задачи) + примеры.
TEACH_KNOWN = ("кит это зверь", "кит дышит лёгкими",
               "тюлень это зверь", "тюлень питается рыбой")
EXAMPLE_KIT = "объясни кит = зверь который дышит лёгкими"
EXAMPLE_SEAL = "объясни тюлень = зверь который питается рыбой"


def scene_a() -> None:
    """А: склад примеров — есть ли, переживает ли перезапуск."""
    print("Сцена А: СКЛАД ПРИМЕРОВ")
    state = AppState(ram=True)
    for phrase in TEACH_KNOWN:
        repl_turn(phrase, state)
    repl_turn(EXAMPLE_KIT, state)
    repl_turn(EXAMPLE_SEAL, state)
    has_store = hasattr(state, "explain")
    print("  state.explain есть: {}".format(has_store))
    if has_store:
        print("  примеров в складе: {}".format(state.explain.count()))
    print("  (после кода: склад живой оборотом, перезапуск — файл)")
    fresh = AppState(ram=True)
    for phrase in TEACH_KNOWN:
        repl_turn(phrase, fresh)
    repl_turn(EXAMPLE_KIT, fresh)
    has_fresh = hasattr(fresh, "explain")
    print("  перезапуск (новое состояние): склад {}".format(
        "жив" if has_fresh and fresh.explain.count() else "пуст"))


def scene_b() -> None:
    """Б: материал выравнивания — скелет и слоты руками."""
    print("Сцена Б: МАТЕРИАЛ ВЫРАВНИВАНИЯ (комбинаторика в лоб)")
    first = "зверь который дышит лёгкими".split()
    second = "зверь который питается рыбой".split()
    print("  пример «кит»:    {}".format(first))
    print("  пример «тюлень»: {}".format(second))
    common = [one if one == two else None
              for one, two in zip(first, second)]
    slots = [index for index, word in enumerate(common)
             if word is None]
    print("  скелет (общие слова): {}".format(common))
    print("  позиции слотов: {}".format(slots))
    print("  значения слотов: кит -> {}, тюлень -> {}".format(
        [first[index] for index in slots],
        [second[index] for index in slots]))


def scene_c() -> None:
    """В: границы выравнивания (одна длина, слот есть, предмет)."""
    print("Сцена В: ГРАНИЦЫ ВЫРАВНИВАНИЯ")
    state = AppState(ram=True)
    for phrase in TEACH_KNOWN:
        repl_turn(phrase, state)
    reply = repl_turn("объясни кит = зверь который дышит", state)
    print("  пример другой длины («зверь который дышит») -> «{}»"
          .format(reply[:80]))
    same = AppState(ram=True)
    for phrase in ("кит это зверь", "тюлень это зверь"):
        repl_turn(phrase, same)
    reply = repl_turn("объясни кит = зверь", same)
    reply = repl_turn("объясни тюлень = зверь", same)
    print("  одинаковые слова при разных предметах -> склад {}"
          .format("молчит" if not hasattr(same, "explain") else "?"))
    state = AppState(ram=True)
    for phrase in TEACH_KNOWN:
        repl_turn(phrase, state)
    reply = repl_turn("объясни кит = зверь который дышит как кит",
                      state)
    print("  предмет в своём ответе -> «{}»".format(reply[:80]))
    print("  (слово предмета обязано стать placeholder'ом — не мусор)")


def main() -> int:
    scene_a()
    print()
    scene_b()
    print()
    scene_c()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
