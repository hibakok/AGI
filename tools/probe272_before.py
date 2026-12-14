# -*- coding: utf-8 -*-
"""Живая проба ДО кода этапа 272 (ревизия 71 «Критического разбора»,
сто двенадцатая сессия; запуск — ДО правок, результат — в истории
этапа). НЕЗАВИСИМЫЙ анализ по коду: документации не доверяем, меряем
ФАКТИЧЕСКОЕ поведение живой программы (checklib.repl_learn — тот же
оборот, что у пользователя).

Разрыв ревизии 71 № 1 — «ОНИ»-КЛАСС. Живая речь знакомит КЛАСС
и говорит о нём местоимением: «кит это зверь. они живут в океане»
— «они» = ЗВЕРИ (класс из факта), а нить разрешает «они» последним
множественным ПРЕДМЕТОМ нити. Если предмет нити один и единственный
(«кит»), «они» разрешается «китом» — единственным числом вместо
класса: фраза «они живут в океане» превращается в «кит живут
в океане» и урок гибнет (грамматика разъехалась с фактом).

Измеряем честно, ДО всяких правок:
1. «кит это зверь. они живут в океане» — находят ли уроки знание
   про зверей («кит это зверь» пишет класс)? Разрешается ли «они»
   в ЕДИНСТВЕННЫЙ предмет «кит» (ложь морфологии)?
2. «кит это зверь. он живёт в океане» — классика этапа 258 жива?
3. «киты это звери. они живут в океане» — множественная классика
   этапа 268 жива (последний множественный предмет — «киты»)?
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import flat, repl_learn  # noqa: E402

FAILS = []


def _check(name, ok, detail=""):
    mark = "[ OK ]" if ok else "[FAIL]"
    print("{} {} {}".format(mark, name, detail))
    if not ok:
        FAILS.append(name)


def _fresh():
    from agi.core.state import AppState

    return AppState(ram=True)


def probe_they_class() -> None:
    """Разрыв: «они» после знакомства класса — единственный предмет."""
    state = _fresh()
    repl_learn("кит это зверь", state)
    reply = repl_learn("они живут в океане", state)
    print("    реплика 2 ответ: {}".format(flat(reply[0])[:100]))
    # ДО правки: «они» не разрешалось вовсе (мн. в нити нет), фраза
    # жила фантомным кандидатом «они живут в океане» и ждала пару,
    # которая писала бы факт с субъектом «они» — мусор в память.
    # ПОСЛЕ правки: «они» разрешается КЛАССОМ «зверь», нить держит
    # «зверь» (предмет класса), фантома «они» нет.
    thread_items = state.thread._items
    _check("72-нить: нить без фантома «они»",
           "они" not in thread_items and len(thread_items) >= 1,
           repr(thread_items))
    _check("72-класс: «они»-уроки не пишут мусор в память",
           all("они" not in key for key, _v in state.memory.items()),
           str([k for k, _v in state.memory.items()])[:90])


def probe_singular_classic() -> None:
    """Классика этапа 258: единственная анафора жива."""
    state = _fresh()
    repl_learn("акула дышит жабрами", state)
    repl_learn("кит это зверь", state)
    reply = repl_learn("он дышит лёгкими", state)
    _check("72-классика 258: «он» учит после определения",
           "нечего ответить" not in flat(reply[0]),
           flat(reply[0])[:80])
    answer = repl_learn("он дышит чем", state)
    _check("72-классика 258: знание про кита найдено",
           "лёгкими" in flat(answer[0]), flat(answer[0])[:80])


def probe_plural_classic() -> None:
    """Классика этапа 268: множественная анафора жива."""
    state = _fresh()
    repl_learn("киты это звери", state)
    repl_learn("дельфины живут в море", state)
    reply = repl_learn("они живут в океане", state)
    _check("72-классика 268: «они» после множественного учит",
           "нечего ответить" not in flat(reply[0]),
           flat(reply[0])[:80])
    answer = repl_learn("они живут где", state)
    _check("72-классика 268: знание про них найдено",
           "океане" in flat(answer[0]) or "море" in flat(answer[0]),
           flat(answer[0])[:80])


def main() -> int:
    probe_they_class()
    probe_singular_classic()
    probe_plural_classic()
    print()
    if FAILS:
        print("ПАДЕНИЙ ДО ПРАВОК: {}".format(len(FAILS)))
        return 1
    print("Пробы зелёные — правка уже жива.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
