# -*- coding: utf-8 -*-
"""Проверки этапа 57 (знание без команды: ступень R5 — шаг 1).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage66_check.py. Способность этапа: обычное высказывание
(«москва это столица россии», сказанное без всякой команды) само
становится знанием с источником «из разговора», уверенностью ниже
факта команды; подтверждение честно звучит сразу; спор с готовым
знанием называется спором; факт команды главнее услышанного; услышанное
подтверждает вывод; вопрос по услышанному честно называет источник;
знание переживает перезапуск. Сюда же: границы честности («X это что» —
вопрос, не определение; фраза без «это» — не разбирается), скорость
и живой запуск с перезапуском. Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
import time

from checklib import expect, run_program


def check_statement_brick() -> None:
    """Кирпичик statement: определение из фразы и его границы."""
    from agi.core import stated

    expect("разбор: определение даёт стороны",
           stated.statement("москва это столица россии")
           == ("москва", "столица россии"), "")
    expect("разбор: регистр и знаки не мешают",
           stated.statement("Москва — это столица России!")
           == ("москва", "столица россии"), "")
    expect("разбор: многословные стороны",
           stated.statement("столица франции это главный город страны")
           == ("столица франции", "главный город страны"), "")
    # Границы честности: не определения.
    expect("разбор: «X это что» — вопрос, не определение",
           stated.statement("москва это что") is None, "")
    expect("разбор: «X это какой» — вопрос, не определение",
           stated.statement("москва это какой") is None, "")
    expect("разбор: без «это» — не разбирается",
           stated.statement("москва столица россии") is None, "")
    expect("разбор: «это» в начале — не тройка",
           stated.statement("это город") is None, "")
    expect("разбор: пустая сторона — не определение",
           stated.statement("москва это") is None, "")


def check_hearing_brick() -> None:
    """Выслушивание: первое услышанное — знание «из разговора»."""
    from agi.core import stated
    from agi.core.state import AppState

    state = AppState(ram=True)
    heard = stated.reply("москва это столица россии", state)
    expect("выслушал: подтверждение звучит сразу",
           heard is not None
           and "Услышал и запомнил" in heard[0]
           and "«москва» — это — «столица россии»" in heard[0], str(heard))
    expect("выслушал: причина называет источник",
           heard[1].startswith("из разговора"), heard[1])
    expect("выслушал: уверенность ниже факта команды",
           heard[2] == "скорее уверен", heard[2])
    expect("выслушал: знание вписано видом «из разговора»",
           state.memory.get_fact("москва это столица россии")
           == "столица россии"
           and state.memory.kind("москва это столица россии") == "из разговора",
           str(state.memory.items()))
    expect("выслушал: не определение — None",
           stated.reply("москва это что", AppState(ram=True)) is None, "")


def check_priority_fact() -> None:
    """Приоритет: факт команды главнее услышанного — не перезаписывается."""
    from agi.core import mind, stated, triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "кит", "млекопитающее")
    reply = stated.reply("кит это млекопитающее", state)
    expect("приоритет: факт команды — выслушивание молчит",
           reply is None, str(reply))
    expect("приоритет: факт не перезаписан",
           state.memory.kind("кит это млекопитающее") == "факт",
           str(state.memory.kind("кит это млекопитающее")))
    # Выученный факт отвечает сам — как раньше.
    answer = mind.think_with_source("кит это млекопитающее", state)
    expect("приоритет: выученный факт отвечает сам",
           "Я это помню" in answer[0], answer[0][:120])


def check_confirming_inference() -> None:
    """Услышанное подтверждает вывод: знание становится фактом."""
    from agi.core import stated, triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "берлин", "столица", kind="вывод")
    reply = stated.reply("берлин это столица", state)
    expect("подтверждение: вывод стал фактом от слов человека",
           reply is not None and "мой вывод стал фактом" in reply[0]
           and state.memory.kind("берлин это столица") == "факт",
           str(reply))


def check_dispute_honesty() -> None:
    """Спор: услышанное против готового — спор назван сразу (этап 61 жив)."""
    from agi.core import stated, triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "кит", "млекопитающее")
    reply = stated.reply("кит это рыба", state)
    expect("спор: услышанное против факта — спор назван",
           reply is not None and "Мои факты спорят" in reply[0]
           and "«рыба»" in reply[0] and "«млекопитающее»" in reply[0],
           str(reply)[:200])
    expect("спор: обе записи в памяти",
           state.memory.get_fact("кит это рыба") == "рыба"
           and state.memory.kind("кит это рыба") == "из разговора",
           str(state.memory.items()))


def check_thinking() -> None:
    """Мышление: высказывание без команды — знание через живой путь."""
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply, reason, confidence = mind.think_with_source(
        "москва это столица россии", state)
    expect("мышление: фраза без команды — знание",
           "Услышал и запомнил" in reply, reply[:120])
    expect("мышление: причина — из разговора",
           reason.startswith("из разговора"), reason)
    expect("мышление: уверенность «скорее уверен»",
           confidence == "скорее уверен", confidence)
    expect("мышление: фразу не записывает в зоны",
           state.gaps.count() == 0, str(state.gaps.items()))
    # Вопрос по услышанному честно называет источник.
    answer, why, _confidence = mind.think_with_source(
        "что такое москва", state)
    expect("мышление: вопрос называет источник «из разговора»",
           "Вы сказали в разговоре" in answer and why.startswith("из разговора"),
           answer[:150] + " / " + why[:80])
    # Повторное высказывание — то же знание, без перезаписи вида.
    again = mind.think_with_source("москва это столица россии", state)
    expect("мышление: повторное высказывание — то же знание",
           "Вы сказали в разговоре" in again[0]
           and state.memory.kind("москва это столица россии") == "из разговора",
           again[0][:120])
    # Вопрос-утверждение по чужому слову — не трогает выслушивание.
    stranger = mind.think_with_source("незнакомец это кто", state)
    expect("мышление: «X это кто» — вопрос, не знание",
           "Услышал и запомнил" not in stranger[0], stranger[0][:100])


def check_command_priority_e2e_unit() -> None:
    """Команда и выслушивание: «запомни» пишет факт, фраза — «из разговора»."""
    from agi.console import commands
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    commands.try_handle("запомни париж это столица франции", state)
    expect("команда: «запомни» пишет факт",
           state.memory.kind("париж это столица франции") == "факт", "")
    mind.think_with_source("москва это столица россии", state)
    expect("команда: фраза без команды пишет «из разговора»",
           state.memory.kind("москва это столица россии") == "из разговора",
           str(state.memory.items()))


def check_scenario_r5_step1() -> None:
    """Сценарий R5 — шаг 1: сказать без команды → вопрос отвечает знанием."""
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply = mind.think("москва это столица россии", state)
    expect("сценарий: высказывание услышано",
           "Услышал и запомнил" in reply, reply[:100])
    for question in ("что такое москва", "москву опиши", "назови столицу россии"):
        answer = mind.think(question, state)
        expect("сценарий: «{}» — знанием из разговора".format(question),
               "столица россии" in answer, answer[:100])


def check_speed() -> None:
    """Скорость: выслушивание не замедляет мышление."""
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    started = time.monotonic()
    for number in range(20):
        mind.think_with_source(
            "город{} это страна{}".format(number, number), state)
    elapsed = time.monotonic() - started
    expect("скорость: 20 высказываний — быстрее 0.5 с", elapsed < 0.5,
           "{:.3f} с".format(elapsed))


def check_e2e() -> None:
    """Сквозная проверка (этап 57): знание из разговора живым запуском."""
    folder = tempfile.mkdtemp(prefix="agi_stage57_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "москва это столица россии\n"
            "что такое москва\n"
            "почему\n"
            "статус\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: высказывание услышано без команды",
               "Услышал и запомнил: «москва» — это — «столица россии»."
               in live.stdout, live.stdout[-500:])
        expect("сквозная: вопрос отвечает знанием из разговора",
               "Вы сказали в разговоре: «москва» — это — «столица россии»."
               in live.stdout, live.stdout[-500:])
        expect("сквозная: «почему» называет источник",
               "из разговора" in live.stdout, live.stdout[-500:])
        # Перезапуск: знание «из разговора» живёт в data/memory.json.
        again = run_program(
            "что такое москва\n"
            "тройки\n"
            "выход\n")
        expect("сквозная: знание пережило перезапуск",
               "Вы сказали в разговоре: «москва» — это — «столица россии»."
               in again.stdout, again.stdout[-500:])
        expect("сквозная: вид «из разговора» пережил перезапуск",
               again.stdout.count("Вы сказали в разговоре") >= 1
               and "«москва» — это — «столица россии»" in again.stdout,
               again.stdout[-300:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def check_status() -> None:
    """«Статус» честно показывает знания «из разговора» (самонаблюдение)."""
    from agi.console import commands
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    empty = commands.try_handle("статус", state)
    expect("статус: ноль знаний из разговора честно виден",
           "из разговора: 0" in empty, empty[:300])
    mind.think_with_source("москва это столица россии", state)
    mind.think_with_source("париж это столица франции", state)
    grown = commands.try_handle("статус", state)
    expect("статус: два знания из разговора посчитаны",
           "из разговора: 2" in grown, grown[:300])


def run_all() -> None:
    """Все проверки этапа 57 — одной строкой для tools/selfcheck.py."""
    check_statement_brick()
    check_hearing_brick()
    check_priority_fact()
    check_confirming_inference()
    check_dispute_honesty()
    check_thinking()
    check_command_priority_e2e_unit()
    check_scenario_r5_step1()
    check_speed()
    check_status()
    check_e2e()
