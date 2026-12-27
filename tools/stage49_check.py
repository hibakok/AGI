# -*- coding: utf-8 -*-
"""Проверки этапа 49 (первый собственный факт): ступень R1 — автономное
обучение, шаг 1 (уровень 9 «Глобальных планов»).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage39_check.py. Способность этапа: кандидат-факт с порогом
доказательности (AUTO_COMMIT_PEERS = 3 соседа, строже порога показа
MIN_PEERS = 2) вписывается в память САМ — с видом знания «вывод»
(отдельно от фактов пользователя в data/memory.json), честной пометкой
«Я вывел это сам (не факт)», уверенностью «не уверен» и источником
«мой вывод по аналогии» в «почему». Старые файлы данных без вида
читаются как «факт» — эволюция формата, не слом.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def _peers_state(peers: int):
    """Состояние примера: список городов и peers-1 фактов «столица …».

    Список «города = москва париж берлин …»: берлин — слово без факта,
    у соседей признак «столица». peers = 2 — только показ кандидата
    (два соседа), peers = 3 — порог вписывания вывода (три соседа).
    Дополнительные соседи — «рим» и «мадрид» со своими фактами.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    cities = ["москва", "париж", "берлин"]
    capitals = {
        "москва": "столица россии",
        "париж": "столица франции",
        "рим": "столица италии",
        "мадрид": "столица испании",
    }
    # Каждый дополнительный сосед — ещё один факт «столица …»: для peers=3
    # в списке три соседа берлина с признаком (москва, париж, рим).
    for extra in ("рим", "мадрид")[:max(0, peers - 2)]:
        cities.append(extra)
    state.memory.set_fact("города", " ".join(cities))
    for city in cities:
        if city != "берлин":
            state.memory.set_fact(city, capitals[city])
    return state


def check_threshold_brick() -> None:
    """Кирпичики порога и вписывания: AUTO_COMMIT_PEERS = 3, не 2."""
    from agi.core import analogy

    expect("порог: вписывание строже показа (3 > 2)",
           analogy.AUTO_COMMIT_PEERS == 3
           and analogy.AUTO_COMMIT_PEERS > analogy.MIN_PEERS, "")

    two = _peers_state(2)
    expect("порог: 2 соседа — вывода нет (только показ)",
           analogy.commit_word(two.memory, "берлин") is None, "")

    three = _peers_state(3)
    found = analogy.commit_word(three.memory, "берлин")
    expect("порог: 3 соседа — слово готово к выводу",
           found == ("берлин", "столица", 3), str(found))

    committed = analogy.commit(three.memory, "берлин")
    expect("вписывание: вывод в памяти",
           committed == ("берлин", "столица", 3)
           and three.memory.get_fact("берлин") == "столица", str(committed))
    expect("вписывание: вид знания — вывод",
           three.memory.kind("берлин") == "вывод", "")
    expect("вписывание: слово с фактом больше не выводится",
           analogy.commit_word(three.memory, "берлин") is None, "")


def check_kind_storage() -> None:
    """Вид знания в данных: вывод помечен, факт — строка, старое читается."""
    import json
    import os
    import shutil
    import tempfile

    from agi.core import factkind
    from agi.core.memory import Memory

    folder = tempfile.mkdtemp(prefix="agi_stage49k_")
    path = os.path.join(folder, "memory.json")
    try:
        memory = Memory(path=path)
        memory.set_fact("берлин", "столица", factkind.INFERENCE)
        memory.set_fact("москва", "столица россии")
        raw = json.loads(open(path, encoding="utf-8").read())
        # ЭТАП 451 (перегон за фактом, прецедент 424): не-факт запись
        # несёт и номер встречи «порядок» (хронология эпизодов) —
        # окно ждало до-этапный формат без номера.
        expect("данные: вывод помечен видом",
               raw["берлин"] == {"вид": "вывод", "значение": "столица",
                                 "порядок": 1},
               str(raw.get("берлин")))
        expect("данные: факт пользователя — строка, как раньше",
               raw["москва"] == "столица россии", str(raw.get("москва")))
        # Перезапуск: вывод читается выводом, факт — фактом.
        again = Memory(path=path)
        expect("данные: вывод пережил перезапуск",
               again.get_fact("берлин") == "столица"
               and again.kind("берлин") == "вывод", "")
        expect("данные: счётчик выводов считает по виду",
               again.count_kind(factkind.INFERENCE) == 1
               and again.count_kind(factkind.FACT) == 1, "")
        # Старый файл без вида: всё — факты пользователя.
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(json.dumps({"берлин": "столица"},
                                    ensure_ascii=False))
        legacy = Memory(path=path)
        expect("данные: старый файл без вида — все факты",
               legacy.kind("берлин") == factkind.FACT
               and legacy.count_kind(factkind.INFERENCE) == 0, "")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_reply_and_why() -> None:
    """Ответ по выводу: пометка «не факт», уверенность и «почему»."""
    from checklib import mind_reply
    from agi.core.state import AppState

    state = _peers_state(3)
    reply = mind_reply(state, "что такое берлин")
    expect("ответ: вывод отвечает с пометкой",
           "Я вывел это сам (не факт): берлин = столица" in reply, reply)
    from agi.core import mind
    reply, reason, confidence = mind.think_with_source("что такое берлин", state)
    expect("ответ: причина — мой вывод по аналогии",
           reason.startswith("мой вывод по аналогии"), reason)
    expect("ответ: уверенность вывода — не уверен",
           confidence == "не уверен", confidence)
    # Порог не достигнут — прежнее поведение: показ кандидата, не вывод.
    two = _peers_state(2)
    reply_two, reason_two, _ = mind.think_with_source("что такое берлин", two)
    expect("ответ: 2 соседа — показ кандидата, не вписывание",
           two.memory.get_fact("берлин") is None
           and "Возможно" in reply_two, reply_two)


def check_fresh_meeting_banner() -> None:
    """Баннер новой встречи: вписывание при старте (рефлексия между встречами)."""
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage49b_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        first = run_program(
            "запомни города = москва париж берлин рим\n"
            "запомни москва = столица россии\n"
            "запомни париж = столица франции\n"
            "запомни рим = столица италии\n"
            "выход\n")
        expect("баннер: первая встреча прошла чисто",
               first.returncode == 0, first.stderr.strip()[:200])
        second = run_program("выход\n")
        expect("баннер: при старте Агни сам вписал вывод",
               "Я сделал собственный вывод" in second.stdout
               and "берлин = столица" in second.stdout,
               second.stdout[:600])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def check_commit_e2e() -> None:
    """Сквозная проверка (этап 49): живой диалог с собственным выводом.

    Живой запуск: три соседа одного признака — «что такое берлин»
    получает вывод с пометкой, «почему» называет источник, вывод
    переживает перезапуск и отвечает помеченным фактом.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage49_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "запомни города = москва париж берлин рим\n"
            "запомни москва = столица россии\n"
            "запомни париж = столица франции\n"
            "запомни рим = столица италии\n"
            "что такое берлин\n"
            "почему\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: вывод отвечает с пометкой «не факт»",
               "Я вывел это сам (не факт): берлин = столица" in live.stdout,
               live.stdout[-500:])
        expect("сквозная: «почему» называет мой вывод",
               "мой вывод по аналогии" in live.stdout, live.stdout[-500:])
        again = run_program("что такое берлин\nвыход\n")
        expect("сквозная: вывод пережил перезапуск",
               "Я вывел это сам (не факт): берлин = столица" in again.stdout,
               again.stdout[-500:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 49 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_threshold_brick()
    check_kind_storage()
    check_reply_and_why()
    check_fresh_meeting_banner()
    check_commit_e2e()
