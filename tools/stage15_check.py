"""Проверки этапа 15 (метазнание о слове): сводка о слове.

Отдельный модуль мастерской (не часть программы) по прецеденту stage14_
check.py: новый этап кладёт свои проверки в свой модуль stage<N>_check.py
(см. docs/METHODOLOGY.md, раздел 9). Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, repl_learn, run_program


def check_summary_word_unit() -> None:
    """Оборот вопроса-сводки: слово извлекается, не сводка — None."""
    from agi.core import wordsummary

    expect("сводка: оборот «про» извлекает слово",
           wordsummary.summary_word("Что ты знаешь про кофе?") == "кофе")
    expect("сводка: оборот «о» извлекает слово",
           wordsummary.summary_word("что ты знаешь о марс") == "марс")
    expect("сводка: многословный запрос извлекается целиком",
           wordsummary.summary_word("Что ты знаешь про главный город?")
           == "главный город")
    expect("сводка: чужой вопрос — не сводка",
           wordsummary.summary_word("что такое кофе?") is None)
    expect("сводка: оборот без слова — не сводка",
           wordsummary.summary_word("что ты знаешь про") is None)


def check_summary_map() -> None:
    """Сводка со знанием: факты, синонимы, правила и зоны в одном ответе."""
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("кофе", "напиток из зёрен")
    state.memory.set_fact("напиток", "то, что пьют")
    state.synonyms.add("кофе", "кофейный напиток")
    # Условие правила длиннее слова: правило видно в сводке слова, но не
    # перехватывает сам вопрос-сводку (наученное пользователем главнее —
    # но пусть карту видно, а не прячется за правилом).
    state.scripts.add("кофе бодрит", "да, бодрит")
    # Урок со словом — тоже знание о слове (фраза урока не равна
    # вопросу-сводке, поэтому урок карту не перехватывает).
    state.lessons.teach("кофе утром", "беру чашечку")
    repl_learn("сколько стоит кофе", state)  # фраза без ответа — слепая зона
    reply, reason, confidence = mind.think_with_source("что ты знаешь про кофе", state)
    expect("сводка: заголовок карты знания",
           reply.startswith("Всё, что я знаю про «кофе»:"), reply[:120])
    expect("сводка: прямой факт с продолжением цепочки",
           "— Я это помню: кофе = напиток из зёрен." in reply
           and "Ещё по цепочке: напиток = то, что пьют." in reply, reply[:200])
    expect("сводка: пара синонимов со словом",
           "— кофе = кофейный напиток" in reply, reply[:200])
    expect("сводка: правило со словом в условии",
           "— когда кофе бодрит -> да, бодрит" in reply, reply[:200])
    expect("сводка: урок со словом в карте",
           "— кофе утром -> беру чашечку" in reply, reply[:200])
    expect("сводка: слепая зона со словом",
           "— сколько стоит кофе" in reply, reply[:200])
    expect("сводка: подсказка фильтра зон (этап 14)",
           "чему научиться кофе» покажет зоны со счётчиками" in reply,
           reply[:200])
    expect("сводка: «почему» называет источники карты",
           reason == "сводка о слове «кофе» "
                     "(факты + синонимы + правила + уроки + зоны)",
           reason)
    expect("сводка: слово с фактом — уверенность «уверен»",
           confidence == "уверен", confidence)


def check_summary_indirect() -> None:
    """Сводка без прямого факта: синонимы, упоминания, честная уверенность."""
    from agi.core import mind
    from agi.core.state import AppState

    # Только пара синонимов — знание есть, прямого факта нет.
    paired = AppState(ram=True)
    paired.synonyms.add("чай", "напиток растений")
    reply, reason, confidence = mind.think_with_source("что ты знаешь про чай", paired)
    expect("сводка: только синоним — карта без факта",
           "Всё, что я знаю про «чай»:" in reply
           and "— чай = напиток растений" in reply, reply[:150])
    expect("сводка: источник карты — синонимы",
           reason == "сводка о слове «чай» (синонимы)", reason)
    expect("сводка: без факта — «скорее уверен»",
           confidence == "скорее уверен", confidence)
    # Слово в чужих значениях — упоминания вместо факта (карта не теряет
    # того, что раньше находил ответ по обратной цепочке).
    values = AppState(ram=True)
    values.memory.set_fact("столица", "главный город")
    reply, reason, confidence = mind.think_with_source(
        "что ты знаешь про главный город", values)
    expect("сводка: слово в значениях — раздел упоминаний",
           "Слово встречается в значениях:" in reply
           and "— столица = главный город" in reply, reply[:200])
    expect("сводка: источник карты — упоминания",
           reason == "сводка о слове «главный город» (упоминания)", reason)
    expect("сводка: упоминания — «скорее уверен»",
           confidence == "скорее уверен", confidence)
    # Синоним слова ведёт к чужому факту — факт честно помечен в карте.
    via = AppState(ram=True)
    via.memory.set_fact("напиток", "то, что пьют")
    via.synonyms.add("чай", "напиток")
    reply = mind.think_with_source("что ты знаешь про чай", via)[0]
    expect("сводка: факт через синоним помечен честно",
           "«чай» — синоним «напиток» по вашему словарю." in reply
           and "напиток = то, что пьют" in reply, reply[:200])


def check_summary_empty() -> None:
    """Сводка без знания: честное «не знаю» и подсказки."""
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply, reason, confidence = mind.think_with_source(
        "что ты знаешь про фотон", state)
    expect("сводка: без знания — честное «не знаю»",
           reply.startswith("Про «фотон» я пока ничего не знаю."), reply[:120])
    expect("сводка: подсказка научить на месте (этап 93 — путь потока)",
           "Просто скажите мне: «фотон это значение»" in reply, reply[:150])
    expect("сводка: причина честна — знания нет",
           reason == "сводка о слове «фотон» — знания нет", reason)
    expect("сводка: без знания — «не уверен»",
           confidence == "не уверен", confidence)
    # Знания нет, но слепые зоны со словом есть — честно показать их:
    # это не знание, а карта пробелов (обе подсказки на месте).
    zoned = AppState(ram=True)
    repl_learn("сколько стоит кофе", zoned)
    reply, reason, confidence = mind.think_with_source(
        "что ты знаешь про кофе", zoned)
    expect("сводка: зоны без знания показаны",
           "— сколько стоит кофе" in reply
           and "чему научиться кофе» покажет зоны со счётчиками" in reply,
           reply[:200])
    expect("сводка: зоны без знания — честное «не знаю»",
           reply.startswith("Про «кофе» я пока ничего не знаю"), reply[:120])
    expect("сводка: подсказка научить рядом с зонами (этап 93)",
           "Просто скажите мне: «кофе это значение»" in reply, reply[:200])
    expect("сводка: причина называет зоны",
           reason == "сводка о слове «кофе» (зоны)", reason)


def check_summary_lifecycle() -> None:
    """Сводка — настоящий ответ: не зона; старая зона закрывается сама."""
    from agi.console import remind
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("что ты знаешь про марс", state)
    expect("сводка: ответ сводки — не слепая зона",
           state.gaps.count() == 0, str(state.gaps.items()))
    # Зона из данных до этапа 15: тогда вопрос-сводка был без ответа.
    # Теперь фраза отвечает сводкой — гигиена закрывает зону сама.
    state.gaps.note("что ты знаешь про венера")
    closed = remind.close_answered(state)
    expect("сводка: старая зона с вопросом-сводкой закрывается",
           closed == 1, str(closed))
    # Составной вопрос: две карты в одном ответе (как «что такое X и Y»).
    both = AppState(ram=True)
    both.memory.set_fact("москва", "столица россии")
    both.memory.set_fact("париж", "столица франции")
    reply = mind.think("что ты знаешь про москва и что ты знаешь про париж", both)
    expect("сводка: составной вопрос — две карты",
           "Всё, что я знаю про «москва»:" in reply
           and "Всё, что я знаю про «париж»:" in reply, reply[:200])


def check_summary_e2e() -> None:
    """Сквозная проверка (этап 15): сводка в живом диалоге и «почему»."""
    run = run_program(
        "запомни компас = прибор для ориентирования\n"
        "синоним компас = навигационный прибор\n"
        "что ты знаешь про компас\n"
        "что ты знаешь про фотон\n"
        "почему\n"
        "выход\n"
    )
    expect("сквозная сводка: программа завершилась чисто",
           run.returncode == 0, run.stderr.strip()[:200])
    expect("сквозная сводка: карта знания в живом диалоге",
           "Всё, что я знаю про «компас»:" in run.stdout
           and "компас = прибор для ориентирования" in run.stdout,
           run.stdout[:300])
    expect("сквозная сводка: синоним в карте знания",
           "компас = навигационный прибор" in run.stdout, run.stdout[:300])
    expect("сквозная сводка: без знания — честно и с подсказкой",
           "Про «фотон» я пока ничего не знаю." in run.stdout, run.stdout[:300])
    expect("сквозная сводка: «почему» объясняет сводку",
           "сводка о слове «фотон»" in run.stdout, run.stdout[:300])


def run_all() -> None:
    """Все проверки этапа 15 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в main()
    добавляются только две строки — импорт и вызов.
    """
    check_summary_word_unit()
    check_summary_map()
    check_summary_indirect()
    check_summary_empty()
    check_summary_lifecycle()
    check_summary_e2e()
