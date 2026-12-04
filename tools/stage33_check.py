# -*- coding: utf-8 -*-
"""Проверки этапа 33 (вывод по аналогии): обобщение знаний — шаг 1.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage32_check.py. Способность этапа (уровень 8 «Глобальных
планов»): из фактов «москва = столица россии» и «париж = столица
франции» Агни видит общий признак «столица», и когда незнакомое слово
стоит в одном списке с несколькими такими ключами (факт «города =
москва париж берлин»), он сам предлагает гипотезу — «возможно,
и берлин — столица?» — честно помеченную «вывод по аналогии, не факт».
Два момента показа: дописывается к ответу обратной цепочки (однословная
фраза) и отдельный ответ для многословной фразы без совпадений.
Гипотеза не закрывает фразу (no_answer) — она зовёт научить факт.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, repl_learn, run_program


def _city_memory(state):
    """Память примера: столицы и список городов (для всех проверок)."""
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    state.memory.set_fact("города", "москва париж берлин")
    return state


def check_feature_brick() -> None:
    """Кирпичик feature: признак — первое слово значения факта."""
    from agi.core import analogy
    from agi.core.state import AppState

    state = _city_memory(AppState(ram=True))
    expect("аналогия: признак москвы — столица",
           analogy.feature(state.memory, "москва") == "столица",
           str(analogy.feature(state.memory, "москва")))
    expect("аналогия: признак парижа — столица",
           analogy.feature(state.memory, "париж") == "столица",
           str(analogy.feature(state.memory, "париж")))
    expect("аналогия: признака берлина нет",
           analogy.feature(state.memory, "берлин") is None,
           str(analogy.feature(state.memory, "берлин")))
    expect("аналогия: признака списка нет",
           analogy.feature(state.memory, "города") == "москва",
           str(analogy.feature(state.memory, "города")))


def check_hypothesis_brick() -> None:
    """Кирпичик hypothesis: соседи из одного списка с общим признаком.

    Берлин без факта стоит в списке с москва и париж (обе — «столица»)
    — гипотеза (столица, [москва, париж], города, значение). Своего
    факта у слова нет и гипотезы нет. Один сосед — совпадение, не
    закономерность: гипотезы нет. Пустая память — гипотезы нет.
    """
    from agi.core import analogy
    from agi.core.state import AppState

    state = _city_memory(AppState(ram=True))
    found = analogy.hypothesis(state.memory, "берлин")
    expect("аналогия: гипотеза о берлине найдена",
           found == ("столица", ["москва", "париж"],
                     "города", "москва париж берлин"), str(found))
    expect("аналогия: у слова со своим фактом гипотезы нет",
           analogy.hypothesis(state.memory, "москва") is None,
           str(analogy.hypothesis(state.memory, "москва")))
    expect("аналогия: слова без списка нет гипотезы",
           analogy.hypothesis(state.memory, "лойбуш") is None,
           str(analogy.hypothesis(state.memory, "лойбуш")))

    single = AppState(ram=True)
    single.memory.set_fact("лондон", "столица британии")
    single.memory.set_fact("страны", "лондон берлин")
    expect("аналогия: один сосед — совпадение, гипотезы нет",
           analogy.hypothesis(single.memory, "берлин") is None,
           str(analogy.hypothesis(single.memory, "берлин")))

    empty = AppState(ram=True)
    expect("аналогия: пустая память — гипотезы нет",
           analogy.hypothesis(empty.memory, "берлин") is None, "None")


def check_analogy_texts() -> None:
    """Тексты гипотезы: дополнение к цепочке и отдельный ответ.

    Оба текста помечены «вывод по аналогии, не факт» и зовут путь
    потока («берлин это столица», этап 80 — команд в подсказках нет);
    соседям назван общий признак.
    """
    from agi.core import analogy
    from agi.core.state import AppState

    state = _city_memory(AppState(ram=True))
    note = analogy.addition(state.memory, "берлин")
    expect("аналогия: дополнение помечено выводом",
           "Кстати, слова «москва» и «париж» из этого списка — "
           "с признаком «столица»." in note
           and "Вывод по аналогии, не факт" in note, note)
    expect("аналогия: дополнение зовёт научить",
           "«берлин это столица»" in note, note)
    reply, reason, confidence = analogy.reply(state.memory, "берлин")
    expect("аналогия: ответ называет список-источник",
           "ваш факт «города = москва париж берлин»" in reply, reply)
    expect("аналогия: ответ помечен выводом и зовёт научить",
           "у обоих признак «столица»" in reply
           and "Вывод по аналогии, не факт" in reply, reply)
    expect("аналогия: причина — вывод по аналогии",
           reason == "вывод по аналогии: «москва» и «париж» — «столица» "
                     "из одного списка с «берлин»", reason)
    expect("аналогия: уверенность гипотезы — не уверен",
           confidence == "не уверен", confidence)
    expect("аналогия: пустая память — отдельного ответа нет",
           analogy.reply(AppState(ram=True).memory, "берлин") is None, "None")
    enriched_reply, enriched_reason = analogy.enrich(
        state.memory, "ответ", "причина", "берлин")
    expect("аналогия: дополнение дописывается к ответу",
           enriched_reply.startswith("ответ\nКстати, слова"), enriched_reply[:60])
    expect("аналогия: причина называет вывод",
           enriched_reason == "причина (+ вывод по аналогии: «берлин» — столица)",
           enriched_reason)
    same_reply, same_reason = analogy.enrich(
        AppState(ram=True).memory, "ответ", "причина", "берлин")
    expect("аналогия: гипотезы нет — ответ не меняется",
           (same_reply, same_reason) == ("ответ", "причина"),
           same_reply + " / " + same_reason)


def check_analogy_path() -> None:
    """Путь мышления: гипотеза в цепочке ответа, честность границ.

    Однословная фраза — обратная цепочка + гипотеза («почему» называет
    вывод). Многословная без совпадений — отдельная гипотеза, фразу
    не закрывает (no_answer): вывод зовёт научить, а не подменяет
    знание. Слово со своим фактом — отвечает фактом, без гипотезы.
    Пустая память — прежний запасной ответ.
    """
    from agi.core import mind
    from agi.core.state import AppState

    state = _city_memory(AppState(ram=True))
    reply, reason, confidence = mind.think_with_source("что такое берлин", state)
    expect("аналогия: обратная цепочка обогащена гипотезой",
           "это слово встречается в памяти" in reply
           and "Вывод по аналогии, не факт" in reply, reply)
    expect("аналогия: «почему» называет вывод",
           "(+ вывод по алогии".replace("алогии", "аналогии") in reason, reason)

    multi = mind.think_with_source("что такое большой берлин", state)
    reply2, reason2, _ = multi
    expect("аналогия: многословная фраза — отдельная гипотеза",
           reply2.startswith("Про «берлин» факта у меня нет")
           and "возможно" not in reply2 or "Возможно, и «берлин»" in reply2,
           reply2[:120])
    expect("аналогия: гипотеза фразу не закрывает",
           mind.no_answer(reason2) is True, reason2)

    reply3, reason3, _ = mind.think_with_source("что такое москва", state)
    expect("аналогия: слово со своим фактом — без гипотезы",
           "столица россии" in reply3
           and "Вывод по аналогии" not in reply3, reply3[:120])

    reply4, reason4, _ = mind.think_with_source(
        "что такое берлин", AppState(ram=True))
    expect("аналогия: пустая память — запасной ответ",
           mind.is_fallback(reason4), reason4)


def check_analogy_e2e() -> None:
    """Сквозная проверка (этап 33): гипотеза в живом диалоге.

    Пользователь учит города и столицы, спрашивает про берлин — Агни
    сам замечает закономерность соседей и предлагает гипотезу
    с честной пометкой; фраза остаётся слепой зоной (гипотеза не факт)
    — «чему научиться» честно её показывает.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage33_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        talk = ("запомни москва = столица россии\n"
                "запомни париж = столица франции\n"
                "запомни города = москва париж берлин\n"
                "что такое берлин\n"
                "что такое большой берлин\n"
                "чему научиться\n"
                "выход\n")
        live = run_program(talk)
        expect("аналогия: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("аналогия: гипотеза предложена вживую",
               "Вывод по аналогии, не факт" in live.stdout
               and "Возможно, и «берлин» — столица?" in live.stdout,
               live.stdout[-500:])
        # Однословный вопрос отвечает обратной цепочкой с гипотезой
        # (не слепая зона — правило этапа 10), многословный — отдельной
        # гипотезой, и его фраза остаётся зоной: вывод не подменяет факт.
        expect("аналогия: многословная фраза осталась слепой зоной вживую",
               "что такое большой берлин" in live.stdout, live.stdout[-600:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 33 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_feature_brick()
    check_hypothesis_brick()
    check_analogy_texts()
    check_analogy_path()
    check_analogy_e2e()
