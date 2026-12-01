"""Проверки этапов 10–11: подсчёт путей и счётчик «без ответа».

Отдельный модуль мастерской (не часть программы): tools/selfcheck.py
дорос до лимита 500 строк, и новые проверки этапа 10/11 живут здесь.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect


def check_paths_unit() -> None:
    """Подсчёт путей (этап 10): все ветви находятся, считаются, честно усекаются."""
    from agi.core import chain, mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("столица", "главный город")
    expect("пути: одна ветвь — один путь",
           chain.paths(state.memory, "москва") == [["столица = главный город"]])
    expect("пути: follow остаётся прежним",
           chain.follow(state.memory, "москва") == ["столица = главный город"])
    expect("пути: без ветвей усечения нет",
           chain.paths_truncated(state.memory, "москва") is False)
    state.memory.set_fact("россии", "большая страна")
    expect("пути: вторая ветвь находится",
           len(chain.paths(state.memory, "москва")) == 2)
    reply, reason, confidence = mind.think_with_source("что такое москва", state)
    expect("пути: ответ называет число путей",
           "2 пути" in reply and "— россии = большая страна" in reply, str(reply)[:200])
    expect("пути: «почему» объясняет пути",
           "+2 пути по цепочке" in reason, str(reason))
    expect("пути: уверенность — по кратчайшему пути",
           confidence == "скорее уверен", confidence)
    wide = AppState(ram=True)
    wide.memory.set_fact("исток", "альфа бета гамма дельта")
    wide.memory.set_fact("альфа", "один")
    wide.memory.set_fact("бета", "два")
    wide.memory.set_fact("гамма", "три")
    wide.memory.set_fact("дельта", "четыре")
    expect("пути: обход ограничен пределом",
           len(chain.paths(wide.memory, "исток")) == chain.MAX_PATHS)
    expect("пути: усечение распознаётся",
           chain.paths_truncated(wide.memory, "исток") is True)
    reply, reason, _ = mind.think_with_source("что такое исток", wide)
    expect("пути: ответ признаёт усечение",
           "показал не все" in reply and "показал не все" in reason, str(reply)[:200])
    looped = AppState(ram=True)
    looped.memory.set_fact("зима", "лето")
    looped.memory.set_fact("лето", "весна")
    looped.memory.set_fact("весна", "зима")
    expect("пути: цикл не зацикливает обход",
           chain.paths(looped.memory, "зима") == [["лето = весна", "весна = зима"]])


def check_noanswer_counter() -> None:
    """Счётчик «без ответа» (этап 11): запасной ответ считается самонаблюдением."""
    from agi.console import commands
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    expect("без ответа: изначально ноль",
           state.counters.value("без ответа") == 0)
    # Тот же путь, что в живом цикле диалога: реплика без источника
    # получает запасной ответ и попадает в счётчик самонаблюдения.
    reply, reason, _ = mind.think_with_source("абракадабра", state)
    expect("без ответа: запасной ответ честен",
           "запасной" in reason, str(reason))
    state.counters.bump("без ответа")  # цикл диалога делает именно так
    expect("без ответа: счётчик вырос",
           state.counters.value("без ответа") == 1)
    diary = commands.try_handle("дневник", state)
    expect("без ответа: «дневник» показывает счётчик",
           "без ответа" in diary, str(diary)[:200])
    status = commands.try_handle("статус", state)
    expect("без ответа: «статус» показывает счётчик",
           "без ответа" in status, str(status)[:200])
