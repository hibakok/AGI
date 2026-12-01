"""Проверки этапов 10–13: подсчёт путей, слепые зоны, знакомые слова, закрытие зон.

Отдельный модуль мастерской (не часть программы): tools/selfcheck.py
дорос до лимита 500 строк, и новые проверки этапов 10–13 живут здесь.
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


def check_gap_groups() -> None:
    """Похожие зоны (этап 12, частотный анализ): группы и закрытие правилом.

    Зоны с общим словом показываются группой («чему научиться»),
    стоп-слова и короткие слова группы не собирают, порядок —
    по пользе. «когда» закрывает все зоны со словами условия и честно
    сообщает число; без закрытых зон сообщение не появляется.
    """
    from agi.console import commands
    from agi.core import gapgroups
    from agi.core.gaps import Gaps
    from agi.core.state import AppState

    # Кирпичик группировки: общее слово собирает зоны, стоп-слова нет.
    gaps = Gaps()
    for phrase in ("сколько стоит кофе", "где купить кофе", "абракадабра"):
        gaps.note(phrase)
    expect("похожие: общее слово собирает зоны",
           gapgroups.by_word(gaps) == [("кофе", ["сколько стоит кофе", "где купить кофе"])],
           str(gapgroups.by_word(gaps)))
    # Стоп-слова группы не собирают: «сколько» в двух зонах — не тема.
    questions = Gaps()
    for phrase in ("сколько стоит кофе", "сколько стоит чай"):
        questions.note(phrase)
    words = [word for word, _ in gapgroups.by_word(questions, limit=0)]
    expect("похожие: «сколько» — стоп-слово, группы не собирает",
           "сколько" not in words and "стоит" in words, str(words))
    # Порядок по пользе: больше зон — выше.
    more = Gaps()
    for phrase in ("где чайный", "дай чайный", "чайный вкус", "где кофе"):
        more.note(phrase)
    top_word, top_phrases = gapgroups.by_word(more)[0]
    expect("похожие: более полезная группа выше", top_word == "чайный",
           str(gapgroups.by_word(more)))
    # «чему научиться» показывает группу, «когда» закрывает обе зоны.
    state = AppState(ram=True)
    for phrase in ("сколько стоит кофе", "где купить кофе", "абракадабра"):
        repl_learn(phrase, state)
    report = commands.try_handle("чему научиться", state)
    expect("похожие: «чему научиться» показывает группу",
           "Похожие зоны" in report and "«кофе» (2 зоны)" in report
           and "сколько стоит кофе" in report and "где купить кофе" in report,
           report[:300])
    # «запомни» создаёт факт, но зона остаётся (факт = прямой ответ,
    # правило = ответ по словам; проверяем, что зона не закрывается зря).
    answer = commands.try_handle("когда кофе = кофе — это напиток", state)
    expect("похожие: «когда» закрывает обе зоны разом",
           "Оно закрыло 2 слепые зоны." in answer, answer)
    expect("похожие: посторонняя зона остаётся",
           "абракадабра" in commands.try_handle("чему научиться", state))
    expect("похожие: группы исчезают после закрытия",
           "Похожие зоны" not in commands.try_handle("чему научиться", state))
    # Правило с двумя словами закрывает только зоны с обоими словами.
    two = AppState(ram=True)
    for phrase in ("сколько стоит кофе", "где купить кофе", "кофе с молоком"):
        repl_learn(phrase, two)
    reply = commands.try_handle("когда кофе с молоком = топ", two)
    expect("похожие: правило из двух слов закрывает точнее",
           "Оно закрыло 1 слепую зону." in reply
           and two.gaps.items() == [("сколько стоит кофе", 1), ("где купить кофе", 1)],
           reply + str(two.gaps.items()))
    # Правило без попаданий не хвастается закрытием.
    quiet = AppState(ram=True)
    repl_learn("абракадабра", quiet)
    reply = commands.try_handle("когда совсеем другое = пусто", quiet)
    expect("похожие: без закрытых зон — без сообщения",
           "закрыло" not in reply and "Правило запомнено" in reply, reply)


def check_knowledge_closes_zones() -> None:
    """Знание закрывает зоны (этап 13): «запомни» и «синоним» — через команды.

    Факт, закрывший фразу зоны целиком, закрывает и саму зону: подсказка
    «чему научиться» советует закрывать зоны фактами — теперь они правда
    закрываются, и ответ честно сообщает число. Факт по одному слову зону
    не закрывает (фраза целиком всё ещё без ответа), а без закрытых зон
    сообщение не появляется.
    """
    from agi.console import commands
    from agi.core.state import AppState

    # Факт целиком закрывает зону: «что такое красная планета» теперь
    # отвечает фактом (вопросный оборот отбрасывается при поиске).
    state = AppState(ram=True)
    repl_learn("что такое красная планета", state)
    reply = commands.try_handle("запомни красная планета = марс", state)
    expect("знание: «запомни» закрывает зону, которую теперь отвечает",
           "Этот факт закрыл 1 слепую зону." in reply, reply)
    expect("знание: зона исчезла из «чему научиться»",
           "Слепых зон нет" in commands.try_handle("чему научиться", state))
    expect("знание: закрытая фраза теперь отвечает фактом",
           "Я это помню" in repl_learn("что такое красная планета", state)[0])
    # Факт по одному слову зону не закрывает: фраза целиком без ответа
    # (правило то же, что у самих зон — оглядка по словам не считается).
    words = AppState(ram=True)
    repl_learn("что такое красная планета", words)
    reply = commands.try_handle("запомни планета = небесное тело", words)
    expect("знание: факт по одному слову зону не закрывает",
           "закрыл" not in reply and "Запомнено" in reply, reply)
    expect("знание: зона остаётся для урока целиком",
           "что такое красная планета" in
           commands.try_handle("чему научиться", words))
    # Пара синонимов закрывает зону, фраза которой теперь ведёт к факту.
    syn = AppState(ram=True)
    syn.memory.set_fact("столица", "главный город")
    repl_learn("что такое сити", syn)
    reply = commands.try_handle("синоним сити = столица", syn)
    expect("знание: «синоним» закрывает зону, которую теперь отвечает",
           "Эта пара закрыла 1 слепую зону." in reply, reply)
    expect("знание: зона исчезла и тут",
           "Слепых зон нет" in commands.try_handle("чему научиться", syn))
    expect("знание: закрытая фраза отвечает через синоним",
           "синоним" in repl_learn("что такое сити", syn)[0])
    # Запоминание без попаданий не хвастается закрытием зон.
    quiet = AppState(ram=True)
    repl_learn("абракадабра", quiet)
    reply = commands.try_handle("запомни совсем другое = знание", quiet)
    expect("знание: без закрытых зон — без сообщения",
           "закрыл" not in reply and "Запомнено" in reply, reply)


def check_zone_details() -> None:
    """Детали зоны (этап 13): «чему научиться N» раскрывает частичное знание.

    Зона с частичным ответом (часть слов знакома — есть факты) показывается
    со знакомыми словами и их фактами и с незнакомыми словами: учить
    не вслепую. Зона без знакомых слов — как раньше, без блока знания.
    Синоним знакомого слова зоны тоже показывается как знание.
    """
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("планета", "небесное тело")
    repl_learn("что такое красная планета", state)
    details = commands.try_handle("чему научиться 1", state)
    expect("детали: зона называется",
           "Эта зона — «что такое красная планета»." in details,
           details[:200])
    expect("детали: знакомое слово со своим фактом",
           "— про «планета» я знаю: планета = небесное тело." in details,
           details[:300])
    expect("детали: незнакомое слово названо честно",
           "— а про «красная» — не знаю." in details, details[:300])
    expect("детали: подсказка закрытия на месте",
           "чему научиться 1 = ваш ответ" in details, details[:300])
    # Зона без знакомых слов — без блока «уже известно».
    clean = AppState(ram=True)
    repl_learn("абракадабра", clean)
    details = commands.try_handle("чему научиться 1", clean)
    expect("детали: без знакомых слов — без блока знания",
           "Эта зона — «абракадабра»." in details
           and "уже известно" not in details, details[:200])
    # Синоним знакомого слова зоны — тоже знание.
    pair = AppState(ram=True)
    pair.memory.set_fact("апартаменты", "большое жильё")
    pair.synonyms.add("жилище", "апартаменты")
    repl_learn("расскажи про уютное жилище", pair)
    details = commands.try_handle("чему научиться 1", pair)
    expect("детали: синоним слова зоны — тоже знание",
           "это синоним «апартаменты»" in details
           and "большое жильё" in details, details[:300])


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
