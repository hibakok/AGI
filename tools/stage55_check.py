# -*- coding: utf-8 -*-
"""Проверки этапа 55 (вывод из 2 фактов): ступень R3 — шаг 1.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage54_check.py. Способность этапа: вопрос «X это Y», которому
никто не учил, отвечается комбинацией двух выученных фактов — «X это M»
+ «M это Y» → «X это Y» с честным показом пути «вывод из 2 фактов»
(«москва это столица россии» + «столица россии это город» → «москва
это город»). Уверенность «не уверен», пометка «Вывод, не факт»,
фраза остаётся слепой зоной до научения. Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, mind_reply, run_program


def _state():
    """Состояние примера: два факта, соединённые серединой."""
    from agi.core import triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "кит", "млекопитающее")
    triples.set_triple(state.memory, "млекопитающее", "животное")
    return state


def check_about_brick() -> None:
    """Кирпичик about: все факты о субъекте — пары и тройки."""
    from agi.core import triples

    state = _state()
    # Старая пара — тот же факт о слове, что и тройка (from_pair один
    # для всех): обе стороны живут в объекте.
    state.memory.set_fact("кит", "морской гигант")
    found = triples.about(state.memory, "кит")
    expect("о слове: пара и тройка — оба факты о слове",
           ("кит", "морской гигант", "морской гигант") in found
           and ("кит это млекопитающее", "млекопитающее",
                "млекопитающее") in found, str(found))
    # Многословный субъект — сторона тройки ищется целиком.
    multi = _state()
    triples.set_triple(multi.memory, "столица россии", "город")
    found = triples.about(multi.memory, "столица россии")
    expect("о слове: многословный субъект находится",
           found == [("столица россии это город", "город", "город")],
           str(found))
    empty = _state()
    expect("о слове: чужое слово — пустой список",
           triples.about(empty.memory, "париж") == [], "")
    expect("о слове: пустой субъект — пустой список",
           triples.about(empty.memory, "  ") == [], "")


def check_derive_brick() -> None:
    """Кирпичик derive: два факта соединяются, границы честны."""
    from agi.core import triples

    state = _state()
    found = triples.derive(state.memory, "кит", "животное")
    expect("вывод: два факта соединяются серединой",
           found == ("кит это млекопитающее", "млекопитающее",
                     "млекопитающее",
                     "млекопитающее это животное", "животное"),
           str(found))
    # Старая пара работает стороной вывода наравне с тройкой.
    paired = _state()
    paired.memory.set_fact("млекопитающее", "дышит")
    found = triples.derive(paired.memory, "кит", "дышит")
    expect("вывод: старая пара — тоже сторона вывода",
           found is not None and found[2] == "млекопитающее"
           and found[3] == "млекопитающее", str(found))
    # Многословная середина: «москва это столица россии» + «столица
    # россии это город» → «москва это город».
    multi = _state()
    triples.set_triple(multi.memory, "москва", "столица россии")
    triples.set_triple(multi.memory, "столица россии", "город")
    found = triples.derive(multi.memory, "москва", "город")
    expect("вывод: многословная середина работает",
           found is not None and found[2] == "столица россии", str(found))
    # Честные границы: у X нет фактов, ни одна середина не ведёт к Y.
    expect("вывод: чужой субъект — None",
           triples.derive(state.memory, "париж", "животное") is None, "")
    expect("вывод: середина не ведёт к чужому Y — None",
           triples.derive(state.memory, "кит", "камень") is None, "")
    expect("вывод: пустая сторона — None",
           triples.derive(state.memory, "", "животное") is None, "")
    # Прямой факт «X это Y» — не дело вывода: мышление отвечает им раньше
    # (fact_lookup), а серединой прямой факт себя не доказывает («X это
    # Y» + «Y это Y» — не цепочка): выводу нужны ДВА факта. Если рядом
    # есть и прямой факт, и честная двухфактная цепочка, прямой отвечает
    # главный (проверено ниже в мышлении и сквозной).
    from agi.core.state import AppState
    solo = AppState(ram=True)
    triples.set_triple(solo.memory, "кит", "животное")
    expect("вывод: прямой факт сам себя не выводит",
           triples.derive(solo.memory, "кит", "животное") is None, "")


def check_derive_reply() -> None:
    """Кирпичик derive_reply: путь показан честно, границы узнавания."""
    from agi.core import triples

    state = _state()
    reply, reason, confidence = triples.derive_reply(
        state.memory, "кит это животное?")
    expect("ответ: заголовок «мой вывод из 2 фактов»",
           reply.startswith("«кит» — это — «животное» — "
                            "мой вывод из 2 фактов:"), reply[:80])
    expect("ответ: путь показан обоими фактами",
           "— «кит» — это — «млекопитающее»" in reply
           and "— «млекопитающее» — это — «животное»" in reply, reply)
    expect("ответ: пометка вывода и зов научить",
           "Вывод, не факт" in reply
           and "запомни кит это животное»" in reply, reply)
    expect("ответ: причина называет оба факта",
           reason == "вывод из 2 фактов: «кит» — это — «млекопитающее» "
                     "+ «млекопитающее» — это — «животное»", reason)
    expect("ответ: уверенность «не уверен»",
           confidence == "не уверен", confidence)
    # Границы узнавания вопроса: «это» — слово в середине.
    expect("ответ: без связи «это» — None",
           triples.derive_reply(state.memory, "что такое кит") is None, "")
    expect("ответ: связь в начале — None",
           triples.derive_reply(state.memory, "это город") is None, "")
    expect("ответ: связь в конце — None",
           triples.derive_reply(state.memory, "кит это") is None, "")
    expect("ответ: без вывода — None",
           triples.derive_reply(state.memory, "кит это камень") is None, "")


def check_thinking() -> None:
    """Мышление: вопрос, которому не учили, отвечает вывод из 2 фактов."""
    from agi.core import mind

    state = _state()
    reply, reason, confidence = mind.think_with_source(
        "кит это животное", state)
    expect("мышление: ответ выводом из 2 фактов",
           "мой вывод из 2 фактов" in reply
           and "«кит» — это — «животное»" in reply, reply)
    expect("мышление: причина — вывод из 2 фактов",
           reason.startswith("вывод из 2 фактов"), reason)
    expect("мышление: уверенность «не уверен»",
           confidence == "не уверен", confidence)
    # Вывод не закрывает фразу: зона живёт до научения (как у аналогии
    # и наследования) — знание ещё не факт.
    expect("мышление: фраза не закрыта (no_answer)",
           mind.no_answer(reason), reason)
    # Научение закрывает: прямой факт отвечает сам, вывод молчит.
    from agi.core import triples
    triples.set_triple(state.memory, "кит", "животное")
    taught, taught_reason, _confidence = mind.think_with_source(
        "кит это животное", state)
    expect("мышление: после научения отвечает своя тройка",
           "Я это помню: «кит» — это — «животное»." in taught, taught)
    expect("мышление: после научения вывод молчит",
           "вывод из 2 фактов" not in taught_reason, taught_reason)


def check_priority() -> None:
    """Вывод отвечает раньше оглядки и знакомых слов."""
    state = _state()
    state.memory.set_fact("животное", "дышит")  # оглядка нашла бы слово
    reply = mind_reply(state, "кит это животное")
    expect("приоритет: вывод отвечает, а не оглядывается",
           "вывод из 2 фактов" in reply
           and "встречается в памяти" not in reply
           and "Про «кит»" not in reply, reply)


def check_e2e() -> None:
    """Сквозная проверка (этап 55): вывод из 2 фактов живым запуском."""
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage55_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "запомни кит это млекопитающее\n"
            "запомни млекопитающее это животное\n"
            "кит это животное\n"
            "почему\n"
            "запомни кит это животное\n"
            "кит это животное\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: вывод из 2 фактов в живом диалоге",
               "мой вывод из 2 фактов" in live.stdout
               and "«кит» — это — «животное»" in live.stdout,
               live.stdout[-600:])
        expect("сквозная: «почему» называет источник вывода",
               "вывод из 2 фактов: «кит» — это — «млекопитающее»"
               in live.stdout, live.stdout[-600:])
        expect("сквозная: после научения — своя тройка",
               live.stdout.count("мой вывод из 2 фактов") == 1
               and "Я это помню: «кит» — это — «животное»."
               in live.stdout, live.stdout[-600:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 55 — одной строкой для tools/selfcheck.py."""
    check_about_brick()
    check_derive_brick()
    check_derive_reply()
    check_thinking()
    check_priority()
    check_e2e()
