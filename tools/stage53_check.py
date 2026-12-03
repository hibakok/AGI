# -*- coding: utf-8 -*-
"""Проверки этапа 53 (тройки «X — это — Y»): ступень R2 — шаг 1.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage51_check.py. Способность этапа: факт обретает структуру —
тройку с ролями и связью «это». Утверждение «запомни столица это
город» пишет тройку (не пару), вопрос по субъекту находит её, команда
«тройки» показывает список с видом знания, «статус» считает тройки.
Обратная совместимость тотальна: старые пары — те же тройки со связью
«это», старые файлы данных и ответы не меняются.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, mind_reply, run_program


def _state():
    """Состояние примера: одна тройка и старые пары рядом."""
    from agi.core import triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "столица", "главный город")
    state.memory.set_fact("москва", "столица россии")
    return state


def check_bricks() -> None:
    """Кирпичики троек: ключ, разбор, обратная совместимость."""
    from agi.core import triples

    expect("тройки: ключ «x это y»",
           triples.triple_key("Столица", "Главный Город!")
           == "столица это главный город",
           triples.triple_key("Столица", "Главный Город!"))
    expect("тройки: разбор ключа-тройки",
           triples.parse("столица это главный город", "главный город")
           == ("столица", "главный город"), "")
    expect("тройки: обычный ключ — не тройка",
           triples.parse("москва", "столица россии") is None, "")
    expect("тройки: связь в начале — не тройка",
           triples.parse("это город", "город") is None, "")
    # Старая пара с «это» внутри ключа не перекраивается: значение
    # пары — не Y-сторона, эволюция не трогает старые данные.
    expect("тройки: старая пара с «это» внутри — не тройка",
           triples.parse("жизнь это движение", "правда") is None, "")
    expect("тройки: старая пара читается тройкой «это»",
           triples.from_pair("москва", "столица россии")
           == ("москва", "это", "столица россии"), "")
    expect("тройки: тройка читается своими сторонами",
           triples.from_pair("столица это главный город", "главный город")
           == ("столица", "это", "главный город"), "")
    expect("тройки: строка списка со связью",
           triples.line("столица это главный город", "главный город", "факт")
           == "«столица» — это — «главный город»", "")


def check_write_read() -> None:
    """Запись и чтение: тройка пишется в память и находится."""
    from agi.core import triples

    state = _state()
    expect("тройки: items видит тройку",
           ("столица", "главный город", "главный город", "факт")
           in triples.items(state.memory), "")
    expect("тройки: items не видит старые пары",
           all(x != "москва" for x, _y, _v, _k in triples.items(state.memory)), "")
    expect("тройки: count считает тройки",
           triples.count(state.memory) == 1, "")
    expect("тройки: lookup по субъекту",
           triples.lookup(state.memory, "столица")
           == ("столица", "главный город", "факт"), "")
    expect("тройки: lookup по чужому слову честно пуст",
           triples.lookup(state.memory, "москва") is None, "")


def check_commands() -> None:
    """Команды: «запомни X это Y» пишет тройку, «тройки» показывает."""
    from agi.console import commands
    from agi.core import triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply = commands.try_handle("запомни столица это главный город", state)
    expect("запомни: тройка подтверждается структурой",
           "Запомнено (тройка): «столица» — это — «главный город»."
           in reply, reply)
    expect("запомни: тройка в памяти",
           triples.count(state.memory) == 1, "")
    listing = commands.try_handle("тройки", state)
    expect("тройки: список показывает тройку",
           "— «столица» — это — «главный город»" in listing, listing)
    # Пара пишется как раньше (без «это» в ключе) — обратная совместимость.
    pair = commands.try_handle("запомни москва = столица россии", state)
    expect("запомни: пара пишется как раньше",
           "Запомнено: москва = столица россии." in pair, pair)
    expect("запомни: пара не стала тройкой",
           triples.count(state.memory) == 1, "")
    empty = commands.try_handle("тройки", AppState(ram=True))
    expect("тройки: пустой список честно подсказывает формат",
           "Троек пока нет" in empty and "запомни X это Y" in empty, empty)
    # «забудь» работает и для троек (ключ — обычный факт памяти).
    commands.try_handle("забудь столица это главный город", state)
    expect("запомни: «забудь» удаляет тройку по ключу",
           triples.count(state.memory) == 0, "")


def check_thinking() -> None:
    """Мышление: вопрос по субъекту тройки находит её (без суррогата)."""
    from agi.core import mind

    state = _state()
    reply, reason, confidence = mind.think_with_source(
        "что такое столица", state)
    expect("мышление: тройка отвечает своей строкой",
           "Я это помню: «столица» — это — «главный город»." in reply,
           reply)
    expect("мышление: причина называет тройку фактом памяти",
           reason.startswith("факт из памяти «столица это главный город»"),
           reason)
    expect("мышление: уверенность прямого факта — «уверен»",
           confidence == "уверен", confidence)
    # Старая пара отвечает как раньше — ответы не изменились.
    pair_reply = mind_reply(state, "что такое москва")
    expect("мышление: старая пара отвечает как раньше",
           "Я это помню: москва = столица россии." in pair_reply, pair_reply)
    # Тройка-вывод честно помечается (наследие этапа 49).
    from agi.core import factkind, triples
    from agi.core.state import AppState

    inferred = AppState(ram=True)
    triples.set_triple(inferred.memory, "берлин", "город",
                       kind=factkind.INFERENCE)
    reply, reason, _ = mind.think_with_source("что такое берлин", inferred)
    expect("мышление: тройка-вывод помечена честно",
           "Я вывел это сам (не факт): «берлин» — это — «город»." in reply,
           reply)
    expect("мышление: причина тройки-вывода — мой вывод",
           reason.startswith("мой вывод по аналогии"), reason)


def check_status_line() -> None:
    """«Статус» показывает число троек."""
    from agi.console import commands

    state = _state()
    reply = commands.try_handle("статус", state)
    # Этап 57 (ступень R5): строка статуса выросла — «из разговора: N»
    # между выводами и тройками (третий вид знания); проверка честно
    # обновлена под новую строку. Этап 67 (R5 — шаг 2): ещё один вид —
    # «из текста: N» (определения из вставленного абзаца). Этап 70
    # (R6 — шаг 1): вид «из файлов: N» (файлы из папки опыта).
    expect("статус: тройки считаются",
           "фактов в памяти: 2 (моих выводов: 0; из разговора: 0; "
           "из текста: 0; из файлов: 0; троек: 1)" in reply,
           reply[:200])


def check_chains_still_work() -> None:
    """Цепочки и обратный поиск работают с тройками (тот же механизм)."""
    from agi.core import mind

    state = _state()
    state.memory.set_fact("главный город", "крупный населённый пункт")
    reply = mind_reply(state, "что такой главный город")
    # Форма слова («такой» — опечатка-шутка не нужна; честный вопрос):
    reply = mind_reply(state, "что такое главный город")
    expect("цепочки: значение тройки — обычный ключ памяти",
           "На «главный город» ссылаются" in reply, reply)
    listing = mind_reply(state, "что такое столица")
    expect("цепочки: тройка отвечает со ссылкой вверх",
           "«столица» — это — «главный город»" in listing, listing)


def check_triples_e2e() -> None:
    """Сквозная проверка (этап 53): тройка живёт между запусками."""
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage53_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        first = run_program(
            "запомни столица это главный город\n"
            "запомни москва = столица россии\n"
            "выход\n")
        expect("сквозная: первый запуск прошёл чисто",
               first.returncode == 0, first.stderr.strip()[:200])
        expect("сквозная: тройка подтверждена",
               "Запомнено (тройка): «столица» — это — «главный город»."
               in first.stdout, first.stdout[-300:])
        second = run_program(
            "что такое столица\n"
            "тройки\n"
            "статус\n"
            "выход\n")
        expect("сквозная: перезапуск прошёл чисто",
               second.returncode == 0, second.stderr.strip()[:200])
        expect("сквозная: тройка пережила перезапуск",
               "«столица» — это — «главный город»" in second.stdout,
               second.stdout[-400:])
        expect("сквозная: статус считает тройки",
               "троек: 1" in second.stdout, second.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 53 — одной строкой для tools/selfcheck.py."""
    check_bricks()
    check_write_read()
    check_commands()
    check_thinking()
    check_status_line()
    check_chains_still_work()
    check_triples_e2e()
