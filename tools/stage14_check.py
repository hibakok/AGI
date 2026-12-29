"""Проверки этапа 14 (зоны под рукой): фильтр, готовое правило, прогресс.

Отдельный модуль мастерской (не часть программы): tools/stage_check.py
с проверками этапов 10–13 упёрся в лимит 500 строк — новые проверки
этапа 14 живут здесь по тому же прецеденту (как core/checks_think.py).
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, repl_learn


def check_zones_filter() -> None:
    """Фильтр зон по слову (этап 14): «чему научиться <слова>» через команды.

    Список зон не нужно просматривать глазами: фильтр показывает только
    зоны со всеми словами запроса (в порядке «чему научиться», со
    счётчиками вопросов), честно сообщает, когда таких нет, несколько
    слов сужают точнее, а когда зон больше TOP_LIMIT — список сам
    подсказывает фильтр.
    """
    from agi.console import commands, learn
    from agi.core.state import AppState

    state = AppState(ram=True)
    for phrase in ("сколько стоит кофе", "где купить кофе", "абракадабра"):
        repl_learn(phrase, state)
    filtered = commands.try_handle("чему научиться кофе", state)
    expect("фильтр: показывает только зоны со словом",
           "сколько стоит кофе" in filtered and "где купить кофе" in filtered
           and "абракадабра" not in filtered, filtered[:200])
    expect("фильтр: счётчик вопросов на месте",
           "спрашивали" in filtered, filtered[:200])
    # Слово не встречается ни в одной зоне — честное сообщение.
    missing = commands.try_handle("чему научиться чай", state)
    expect("фильтр: без попаданий — честно и с подсказкой",
           "нет" in missing and "чему научиться" in missing, missing)
    # Несколько слов: зона должна содержать их все.
    two = commands.try_handle("чему научиться кофе стоит", state)
    expect("фильтр: несколько слов сужают точнее",
           "сколько стоит кофе" in two and "где купить кофе" not in two,
           two[:200])
    # Когда зон больше TOP_LIMIT, список сам подсказывает фильтр.
    # Этап 177 (гигиена фикстуры): фразы без повторяющейся СЕРЕДИНЫ —
    # «загадка номер N» теперь выучивается связью «номер» (повтор
    # структуры, relationlisten) и зонами не становится; проверка
    # фильтра — про зоны, а не про фразу, поэтому материал — короткие
    # фразы вне досягаемости выучивания связей.
    many = AppState(ram=True)
    for index in range(learn.TOP_LIMIT + 1):
        repl_learn("что такое загадка {}".format(index), many)   # этап 483: зона — вопрос без ответа
    report = commands.try_handle("чему научиться", many)
    expect("фильтр: подсказка при большом списке",
           "Зон много" in report and "чему научиться <слово>" in report,
           report[:300])


def check_zone_rule_hint() -> None:
    """Готовое правило в деталях зоны (этап 14): «чему научиться N».

    Раскрытие зоны предлагает условие правила из её осмысленных слов
    (стоп-слова и короткие слова в условие не идут) и честно называет,
    сколько зон это правило закроет; слово-группа подсказывает широкое
    правило на всю группу. Подсказанное правило правда закрывает обещанные
    зоны. Зона без осмысленных слов — без блока правила.
    """
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("сколько стоит кофе", state)
    repl_learn("сколько стоит кофе", state)  # часто спрашиваемая — первая
    repl_learn("где купить кофе", state)
    details = commands.try_handle("чему научиться 1", state)
    expect("правило: условие из осмысленных слов зоны",
           "«когда стоит кофе = ваш ответ»" in details, details[:300])
    expect("правило: стоп-слова в условие не идут",
           "когда сколько" not in details, details[:300])
    expect("правило: честно называет число зон",
           "сейчас таких: 1" in details, details[:300])
    expect("правило: слово-группа подсказывает широкое правило",
           "Слово «кофе» объединяет 2 зоны" in details
           and "«когда кофе = ваш ответ»" in details, details[:300])
    # Подсказанное широкое правило правда закрывает всю группу.
    reply = commands.try_handle("когда кофе = напиток из зёрен", state)
    expect("правило: подсказанное правило закрывает группу",
           "Оно закрыло 2 слепые зоны." in reply, reply)
    # Зона из коротких слов — без блока правила (условие нечему собираться).
    clean = AppState(ram=True)
    repl_learn("ыыы", clean)
    details = commands.try_handle("чему научиться 1", clean)
    expect("правило: без осмысленных слов — без блока",
           "Готовое правило" not in details, details[:200])


def check_zones_progress() -> None:
    """Счётчик закрытых зон (этап 14): прогресс встречи виден.

    Каждое закрытие зоны — уроком «научи», по номеру «чему научиться
    N = ответ», правилом «когда», знанием «запомни» — считается
    в счётчике встречи одним путём (note_closed) и показывается
    в «чему научиться» и «дневнике».
    """
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("абракадабра", state)
    repl_learn("сколько стоит кофе", state)
    repl_learn("где купить кофе", state)
    expect("прогресс: изначально ноль",
           state.counters.value("закрыто зон") == 0)
    commands.try_handle("научи абракадабра = есть ответ", state)
    expect("прогресс: «научи» считается",
           state.counters.value("закрыто зон") == 1)
    # Правило закрывает сразу две зоны — обе приплюсовываются разом.
    commands.try_handle("когда кофе = напиток", state)
    expect("прогресс: «когда» считает все закрытые",
           state.counters.value("закрыто зон") == 3)
    report = commands.try_handle("чему научиться", state)
    expect("прогресс: «чему научиться» показывает число",
           "закрыто зон: 3" in report, report[:200])
    diary = commands.try_handle("дневник", state)
    expect("прогресс: «дневник» показывает число",
           "закрыто за эту встречу: 3" in diary, diary[:300])
    # Закрытие по номеру и знанием — тот же путь, тот же счётчик.
    numbered = AppState(ram=True)
    repl_learn("что такое полярное сияние", numbered)
    commands.try_handle("чему научиться 1 = свечение неба", numbered)
    expect("прогресс: закрытие по номеру считается",
           numbered.counters.value("закрыто зон") == 1)
    known = AppState(ram=True)
    repl_learn("что такое марс", known)
    commands.try_handle("запомни марс = планета", known)
    expect("прогресс: «запомни» считается",
           known.counters.value("закрыто зон") == 1)
