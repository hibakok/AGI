# -*- coding: utf-8 -*-
"""Проверки этапа 56 (простые количества): ступень R3 — шаг 2.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage54_check.py. Способность этапа: «сколько будет 2+2» —
вычислить, а не выдумать: источник «вычислено», уверенность «уверен»,
фраза закрывается (не слепая зона). Первый шаг — целые числа,
сложение и вычитание, одна операция. Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, mind_reply, run_program


def check_expression_brick() -> None:
    """Кирпичик expression: разбор вопроса-вычисления и честные границы."""
    from agi.core import numbers

    expect("разбор: знак слитно",
           numbers.expression("сколько будет 2+2") == (2, "+", 2), "")
    expect("разбор: знак с пробелами и регистр",
           numbers.expression("Сколько будет 10 - 4?") == (10, "-", 4), "")
    expect("разбор: слово-операция",
           numbers.expression("сколько будет 2 плюс 2") == (2, "+", 2), "")
    expect("разбор: слово-операция вычитания",
           numbers.expression("сколько будет 5 минус 3") == (5, "-", 3), "")
    expect("разбор: многозначные числа",
           numbers.expression("сколько будет 100+1") == (100, "+", 1), "")
    # Честные границы: не выдумывать.
    expect("разбор: две операции — None",
           numbers.expression("сколько будет 2+2+2") is None, "")
    expect("разбор: буква вместо числа — None",
           numbers.expression("сколько будет 2+x") is None, "")
    expect("разбор: не число — None",
           numbers.expression("сколько будет кофе") is None, "")
    expect("разбор: без вопросного оборота — None",
           numbers.expression("2+2") is None, "")
    expect("разбор: пустой вопрос — None",
           numbers.expression("сколько будет?") is None, "")
    expect("разбор: союз вместо операции — None",
           numbers.expression("сколько будет 2 и 2") is None, "")


def check_compute_brick() -> None:
    """Кирпичик compute: одна операция, результат честен и отрицательным."""
    from agi.core import numbers

    expect("вычисление: сложение", numbers.compute(2, "+", 2) == 4, "")
    expect("вычисление: вычитание", numbers.compute(10, "-", 4) == 6, "")
    expect("вычисление: отрицательный результат честен",
           numbers.compute(2, "-", 5) == -3, "")


def check_reply_brick() -> None:
    """Кирпичик reply: текст, причина «вычислено», уверенность «уверен»."""
    from agi.core import numbers

    reply, reason, confidence = numbers.reply("Сколько будет 2+2?")
    expect("ответ: текст вычисления",
           reply == "Я вычислил: 2 + 2 = 4.", reply)
    expect("ответ: причина называет источник",
           reason == "вычислено: 2 + 2 = 4", reason)
    expect("ответ: уверенность «уверен»",
           confidence == "уверен", confidence)
    expect("ответ: не вопрос-вычисление — None",
           numbers.reply("сколько будет кофе") is None, "")


def check_thinking() -> None:
    """Мышление: вопрос без обучения вычисляется, фраза закрывается."""
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply, reason, confidence = mind.think_with_source(
        "Сколько будет 2+2?", state)
    expect("мышление: вычисленный ответ",
           reply == "Я вычислил: 2 + 2 = 4.", reply)
    expect("мышление: причина «вычислено»",
           reason == "вычислено: 2 + 2 = 4", reason)
    expect("мышление: уверенность «уверен»",
           confidence == "уверен", confidence)
    # Вычисленный ответ — настоящий ответ: фраза закрывается
    # (не слепая зона), в отличие от выводов.
    expect("мышление: фраза закрыта (не no_answer)",
           not mind.no_answer(reason), reason)
    # Наученное пользователем главнее вычисления: урок отвечает раньше.
    state.lessons.teach("сколько будет 3+3", "шесть, как учили")
    taught = mind_reply(state, "сколько будет 3+3")
    expect("мышление: урок главнее вычисления",
           taught == "шесть, как учили", taught)
    # Честная граница: мусор не вычисляется — запасной ответ, зона.
    strange, strange_reason, _ = mind.think_with_source(
        "сколько будет 2+2+2", state)
    expect("мышление: мусор честно не вычисляется",
           "Я вычислил" not in strange
           and mind.no_answer(strange_reason), strange)


def check_e2e() -> None:
    """Сквозная проверка (этап 56): вычисление живым запуском."""
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage56_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "сколько будет 2+2\n"
            "почему\n"
            "сколько будет 5 минус 3\n"
            "сколько будет 2+2+2\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: вычисление в живом диалоге",
               "Я вычислил: 2 + 2 = 4." in live.stdout,
               live.stdout[-500:])
        expect("сквозная: «почему» называет источник «вычислено»",
               "вычислено: 2 + 2 = 4" in live.stdout, live.stdout[-500:])
        expect("сквозная: слово-операция вычисляется",
               "Я вычислил: 5 - 3 = 2." in live.stdout, live.stdout[-500:])
        expect("сквозная: две операции честно не вычисляются",
               "2 + 2 + 2" not in live.stdout, live.stdout[-500:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 56 — одной строкой для tools/selfcheck.py."""
    check_expression_brick()
    check_compute_brick()
    check_reply_brick()
    check_thinking()
    check_e2e()
