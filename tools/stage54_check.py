# -*- coding: utf-8 -*-
"""Проверки этапа 54 (наследование признаков): ступень R2 — шаг 2.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage53_check.py. Способность этапа: списки + тройки элементов
дают наследование — необученный элемент списка получает признак
соседей с пометкой «по наследованию» и уверенностью «не уверен».
Это первый вывод по самой связи «это» (структура знания), а не по
первым словам значений (как у аналогии этапов 33–49). Сценарий R2
лестницы («научить список и часть элементов → вопрос о необученном
элементе получает унаследованный признак») проходит целиком.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, mind_reply, run_program


def _state():
    """Состояние примера: список и тройки двух его элементов."""
    from agi.core import triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("города", "москва париж берлин")
    triples.set_triple(state.memory, "москва", "город")
    triples.set_triple(state.memory, "париж", "город")
    return state


def check_inherit_brick() -> None:
    """Кирпичик inherit: признак наследуется от двух соседей-свидетелей."""
    from agi.core import triples

    state = _state()
    found = triples.inherit(state.memory, "берлин")
    expect("наследование: признак от двух соседей",
           found == ("город", "города", "москва париж берлин",
                     ["москва", "париж"]), str(found))
    expect("наследование: слово с фактом не наследует",
           triples.inherit(state.memory, "москва") is None, "")
    expect("наследование: слова без списка нет",
           triples.inherit(state.memory, "рим") is None, "")
    # Один свидетель — совпадение, не закономерность (порог 2).
    single = _state()
    triples.set_triple(single.memory, "берлин", "не город")  # берлин — не сосед
    single.memory.set_fact("страны", "москва германия")
    triples.set_triple(single.memory, "москва", "страна")
    expect("наследование: один свидетель не наследует",
           triples.inherit(single.memory, "германия") is None, "")
    # Разные признаки соседей — честное «не угадывать» (тройка парижа
    # перезаписывается: старый ключ забыт, новая — «столица»).
    mixed = _state()
    mixed.memory.forget("париж это город")
    triples.set_triple(mixed.memory, "париж", "столица")
    expect("наследование: разные признаки — не угадывает",
           triples.inherit(mixed.memory, "берлин") is None, "")


def check_inherit_reply() -> None:
    """Кирпичик ответа: пометка «по наследованию» и зов научить."""
    from agi.core import triples

    state = _state()
    reply, reason, confidence = triples.inherit_reply(state.memory, "берлин")
    expect("ответ: пометка «по наследованию»",
           reply.startswith("«берлин» — это город — по наследованию:"),
           reply[:80])
    expect("ответ: соседи-свидетели названы",
           "«москва» и «париж»" in reply, reply)
    expect("ответ: честная пометка вывода",
           "Вывод, не факт" in reply
           and "просто скажите мне" in reply, reply)
    expect("ответ: причина называет структуру",
           reason.startswith("наследование по структуре"), reason)
    expect("ответ: уверенность «не уверен»",
           confidence == "не уверен", confidence)
    expect("ответ: без наследования — None",
           triples.inherit_reply(state.memory, "москва") is None, "")


def check_thinking() -> None:
    """Мышление: вопрос о необученном элементе получает наследование."""
    from agi.core import mind

    state = _state()
    reply, reason, confidence = mind.think_with_source(
        "что такое берлин", state)
    expect("мышление: ответ по наследованию",
           "«берлин» — это город — по наследованию" in reply, reply)
    expect("мышление: причина — наследование по структуре",
           reason.startswith("наследование по структуре"), reason)
    expect("мышление: уверенность «не уверен»",
           confidence == "не уверен", confidence)
    # Гипотеза не закрывает фразу: зона живёт до научения (как у аналогии).
    expect("мышление: фраза не закрыта (no_answer)",
           mind.no_answer(reason), reason)
    # Научение закрывает: факт отвечает сам, наследование молчит.
    state.memory.set_fact("берлин", "столица германии")
    taught, _reason, _confidence = mind.think_with_source(
        "что такое берлин", state)
    expect("мышление: после научения отвечает факт",
           "Я это помню: берлин = столица германии." in taught, taught)


def check_priority() -> None:
    """Наследование раньше обратной цепочки: ответ важнее оглядки."""
    state = _state()
    reply = mind_reply(state, "что такой берлин")  # опечатка — не мешает
    reply = mind_reply(state, "что такое берлин")
    expect("приоритет: наследование отвечает, а не оглядывается",
           "по наследованию" in reply
           and "встречается в памяти" not in reply, reply)


def check_e2e() -> None:
    """Сквозная проверка (этап 54): сценарий R2 живым запуском."""
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage54_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "запомни города = москва париж берлин\n"
            "запомни москва это город\n"
            "запомни париж это город\n"
            "что такое берлин\n"
            "почему\n"
            "запомни берлин это город\n"
            "что такое берлин\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: наследование в живом диалоге",
               "«берлин» — это город — по наследованию" in live.stdout,
               live.stdout[-500:])
        expect("сквозная: «почему» называет наследование",
               "наследование по структуре" in live.stdout,
               live.stdout[-500:])
        expect("сквозная: после научения — своя тройка",
               live.stdout.count("по наследованию") == 1
               and "Я это помню: «берлин» — это — «город»." in live.stdout,
               live.stdout[-500:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 54 — одной строкой для tools/selfcheck.py."""
    check_inherit_brick()
    check_inherit_reply()
    check_thinking()
    check_priority()
    check_e2e()
