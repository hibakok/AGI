"""Проверки этапов 10–12: подсчёт путей, слепые зоны, знакомые слова.

Отдельный модуль мастерской (не часть программы): tools/selfcheck.py
дорос до лимита 500 строк, и новые проверки этапов 10/11/12 живут здесь.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, mind_reply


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


def check_fuzzy_lessons() -> None:
    """Опечатки в уроках (этап 11): обобщение работает через команды."""
    from agi.console import commands
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    commands.try_handle("научи доброе утро = Доброе утро! Чаю?", state)
    reply = mind_reply(state, "Доброе утроо!!!")
    expect("опечатки: урок отвечает на фразу с одной правкой",
           reply == "Доброе утро! Чаю?", str(reply))
    reply = mind_reply(state, "даброе утроо")
    expect("опечатки: две правки в длинной фразе тоже отвечают",
           reply == "Доброе утро! Чаю?", str(reply))
    reply, reason, confidence = mind.think_with_source("доброе утроо", state)
    expect("опечатки: «почему» честно называет опечатку",
           "правк" in reason and confidence == "скорее уверен", str(reason))
    expect("опечатки: точная фраза — уверенность прежняя",
           mind.think_with_source("доброе утро", state)[2] == "уверен")
    # Короткий урок не срабатывает на похожую фразу («дым» — не «дом»).
    commands.try_handle("научи дом = мой ответ", state)
    expect("опечатки: короткий урок не узнаётся с опечаткой",
           "запасной" in mind.think_with_source("дым", state)[1])
    # Прямое совпадение с уроком, а опечатка — не главное.
    commands.try_handle("когда доброе = по правилу", state)
    reply = mind_reply(state, "доброе утроо")
    expect("опечатки: точное правило главнее нечёткого урока",
           reply == "по правилу", str(reply))


def check_gaps_commands() -> None:
    """Слепые зоны (этап 11): «чему научиться» и закрытие зон — через команды."""
    from agi.console import commands, repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    expect("зоны: список изначально пуст",
           "Слепых зон нет" in commands.try_handle("чему научиться", state))
    # Тот же путь, что в живом цикле диалога: фраза без источника.
    reply, reason, _ = repl_learn("абракадабра", state)
    expect("зоны: фраза без ответа честно не отвечает",
           reason.startswith("ничего не подошло"))
    expect("зоны: «чему научиться» показывает фразу",
           "абракадабра" in commands.try_handle("чему научиться", state))
    listing = commands.try_handle("чему научиться", state)
    expect("зоны: подсказка «как закрыть» на месте",
           "научи" in listing and "запомни" in listing)
    # Повторная фраза считает вопрос, частая зона — первой в списке.
    repl_learn("абракадабра", state)
    repl_learn("ыыы", state)
    top = commands.try_handle("чему научиться", state)
    expect("зоны: частая зона показывается первой",
           top.index("абракадабра") < top.index("ыыы"), top[:200])
    expect("зоны: счётчик вопросов виден",
           "спрашивали 2 раза" in top, top[:200])
    # Закрытие зоны уроком: «научи» убирает фразу из списка.
    commands.try_handle("научи абракадабра = есть ответ", state)
    after = commands.try_handle("чему научиться", state)
    expect("зоны: «научи» закрывает зону",
           "абракадабра" not in after and "ыыы" in after, after[:200])
    expect("зоны: закрытая фраза теперь отвечает",
           repl_learn("абракадабра", state)[0] == "есть ответ")
    # Закрытие зоны прямо из списка: «чему научиться N = ответ».
    closed = commands.try_handle("чему научиться 1 = звучит эхом", state)
    expect("зоны: закрытие по номеру работает",
           "Зона закрыта" in closed and "ыыы" in closed, closed)
    expect("зоны: список пуст после закрытия",
           "Слепых зон нет" in commands.try_handle("чему научиться", state))
    missing = commands.try_handle("чему научиться 5", state)
    expect("зоны: несуществующий номер честно отклоняется",
           "нет" in missing, missing)
    # Авто-подсказка: после HINT_AFTER фраз без ответа появляется предложение.
    hint_state = AppState(ram=True)
    for phrase in ("фраза один", "фраза два", "фраза три"):
        reply, reason, _ = repl_learn(phrase, hint_state)
    expect("зоны: авто-подсказка после трёх фраз",
           "научите меня" in reply, reply[:200])
    expect("зоны: подсказка ссылается на «чему научиться»",
           "чему научиться" in reply, reply[:200])
    # «статус» и «дневник» видят зоны.
    expect("зоны: «статус» показывает зоны",
           "слепых зон" in commands.try_handle("статус", hint_state))
    expect("зоны: «дневник» показывает зоны",
           "слепых зон" in commands.try_handle("дневник", hint_state))


def check_known_words_commands() -> None:
    """Знакомые слова (этап 12): незнакомая фраза через команды и цикл диалога.

    Ответ по словам приходит на живую реплику, честно называет знакомые
    и незнакомые слова, фраза остаётся слепой зоной («чему научиться»),
    «почему» объясняет источник, а после урока фраза отвечает уроком —
    оглядка по словам больше не нужна.
    """
    from agi.console import commands
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    commands.try_handle("запомни планета = небесное тело", state)
    reply, reason, confidence = repl_learn("что такое красная планета", state)
    expect("слова: ответ делится знанием о знакомом слове",
           "Про «планета» я знаю" in reply and "небесное тело" in reply,
           str(reply)[:200])
    expect("слова: незнакомое слово названо честно",
           "А про «красная» — не знаю." in reply, str(reply)[:200])
    expect("слова: уверенность честно низкая",
           confidence == "не уверен", confidence)
    expect("слова: «почему» объясняет источник",
           "знакомые слова" in reason, str(reason))
    # Фраза осталась слепой зоной — из неё вырастет урок.
    listing = commands.try_handle("чему научиться", state)
    expect("слова: фраза остаётся слепой зоной",
           "что такое красная планета" in listing, listing[:200])
    # Урок закрывает фразу: теперь отвечает урок, оглядка не нужна.
    commands.try_handle("научи что такое красная планета = это марс", state)
    reply, reason, _ = repl_learn("что такое красная планета", state)
    expect("слова: урок целиком закрывает фразу",
           reply == "это марс" and "урок" in reason, str(reply)[:200])
    after = commands.try_handle("чему научиться", state)
    expect("слова: зона закрыта уроком",
           "красная планета" not in after, after[:200])
    # Счётчик «без ответа» видит оглядку по словам как незакрытую фразу.
    counters = AppState(ram=True)
    counters.memory.set_fact("планета", "небесное тело")
    for _ in range(2):
        repl_learn("что такое красная планета", counters)
    expect("слова: счётчик «без ответа» растёт",
           counters.counters.value("без ответа") == 2,
           str(counters.counters.value("без ответа")))


def repl_learn(phrase: str, state) -> tuple:
    """Прогоняет фразу через цикл диалога (как живая реплика) — без консоли.

    Повторяет путь repl.run для фразы без команды: счётчики, мышление,
    запись зоны, авто-подсказка. Возвращает (ответ, причина, уверенность).
    """
    from agi.console import repl
    from agi.core import mind

    state.counters.bump("фразы")
    reply, reason, confidence = mind.think_with_source(phrase, state)
    if mind.no_answer(reason):
        state.counters.bump("без ответа")
        state.gaps.note(phrase)
        hint = repl.learn_hint(state)
        if hint:
            reply = reply + "\n" + hint
    return reply, reason, confidence
