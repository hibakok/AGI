# -*- coding: utf-8 -*-
r"""ЖИВАЯ ПРОБА 366 ДО КОДА — «ВХОДНАЯ ЩЕЛЬ НОВОГО РОДА»
(материал шага 1 задачи Наработки/ЗАДАЧА_новый_род_программы_
над_знанием.md; разведка — tools/explore366_rodstvo.py).

КОНТЕКСТ ПО КОДУ (не по документации). Род «программы над
знанием» учится примерами-объяснениями «объясни X = <слова>».
Разведка 366 замерила: один такой урок сегодня УМИРАЕТ мнением
(«Услышал ваше мнение: «объясни кит зверь который дышит —
лёгкими»») — входная щель: род не может УЧИТЬСЯ на своих
примерах. Эта проба меряет щель ПОЛНОСТЬЮ:

- СЦЕНА А: один пример «объясни X = …» — какой ветвью живёт,
  куда записывается (мнение? урок? склад связей?), что отвечает
  повторный вопрос «объясни X»;
- СЦЕНА Б: ДВА примера разных предметов («объясни кит = …»,
  «объясни тюлень = …») — рождает ли вторая пара синтез-путь
  (MIN_EXAMPLES), или оба умирают одинаково;
- СЦЕНА В: где пример теряется — какие слова фразы парсит
  мнение (разбор «объясни кит зверь который дышит — лёгкими»),
  видит ли деление «голова объясни + предмет + = + ответ»
  вообще;
- СЦЕНА Г: контрольные формы — «X = Y» без головы (примеры
  синтеза узнаются?), «объясни X» без «=» (вопрос по ролям?),
  чтобы назвать ГРАНИЦУ: что именно должна узнать входная
  щель.

Проба — измерение, не экзамен: выходной код всегда 0.
Запуск: python tools/probe366_before.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402

# Материал: два предмета с живым знанием (тройка + действие),
# примеры-объяснения для них, контрольные формы.
TEACH_KNOWN = ("кит это зверь", "кит дышит лёгкими",
               "тюлень это зверь", "тюлень питается рыбой")
EXAMPLE_KIT = "объясни кит = зверь который дышит лёгкими"
EXAMPLE_SEAL = "объясни тюлень = зверь который питается рыбой"


def teach(state: AppState) -> None:
    """Живое знание о двух предметах."""
    for phrase in TEACH_KNOWN:
        repl_turn(phrase, state)


def scene_a() -> None:
    """А: один пример — какой ветвью живёт, куда пишется."""
    print("Сцена А: ОДИН пример «объясни X = …»")
    state = AppState(ram=True)
    teach(state)
    reply = repl_turn(EXAMPLE_KIT, state)
    print("  урок-пример -> «{}»".format(reply))
    again = repl_turn("объясни кит", state)
    print("  повторный вопрос -> «{}»".format(again))
    lessons = [pair for pair in state.lessons.items()]
    print("  уроков записано: {}".format(len(lessons)))
    views = [key for key in state.views.keys()] if hasattr(
        state.views, "keys") else []
    print("  мнений записано: {}".format(len(views)))


def scene_b() -> None:
    """Б: два примера — рождает ли пара синтез-путь."""
    print("Сцена Б: ДВА примера разных предметов")
    state = AppState(ram=True)
    teach(state)
    first = repl_turn(EXAMPLE_KIT, state)
    second = repl_turn(EXAMPLE_SEAL, state)
    print("  пример «кит»    -> «{}»".format(first[:100]))
    print("  пример «тюлень» -> «{}»".format(second[:100]))
    third = repl_turn("объясни кит", state)
    print("  вопрос «объясни кит» -> «{}»".format(third[:100]))


def scene_c() -> None:
    """В: где пример теряется — разбор мнения."""
    print("Сцена В: РАЗБОР примера (где теряется)")
    from agi.core import text
    words = text.normalize(EXAMPLE_KIT).split()
    print("  слова фразы: {}".format(words))
    state = AppState(ram=True)
    teach(state)
    reply = repl_turn(EXAMPLE_KIT, state)
    # Мнение пишет предмет+хвост — смотрим склад мнений.
    print("  ответ ветви: «{}»".format(reply[:120]))
    marker = "=" in EXAMPLE_KIT
    print("  «=» в примере: {}; MIN_EXAMPLES синтеза — пары вида "
          "«вход = ответ» (голова «объясни» — повеление)".format(marker))


def scene_d() -> None:
    """Г: контрольные формы — граница того, что узнаётся."""
    print("Сцена Г: КОНТРОЛЬНЫЕ ФОРМЫ")
    state = AppState(ram=True)
    teach(state)
    bare = repl_turn("кит = зверь который дышит лёгкими", state)
    print("  «X = Y» без головы -> «{}»".format(bare[:100]))
    ask = repl_turn("объясни кит", state)
    print("  «объясни кит» без «=» -> «{}»".format(ask[:100]))
    plain = repl_turn("зверь который дышит лёгкими", state)
    print("  голый ответ-текст -> «{}»".format(plain[:100]))


def main() -> int:
    scene_a()
    print()
    scene_b()
    print()
    scene_c()
    print()
    scene_d()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
