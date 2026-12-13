# -*- coding: utf-8 -*-
"""Проверки этапа 248: умножение и деление словами.

Что проверяем (живые сценарии —AppState, настоящий разбор numbers):

1. РАЗБОР: «умножь 4 на 3» / «умножить 4 на 3» / «сколько будет
   4 умножить на 3» -> (4, «×», 3); «подели 10 на 2» /
   «раздели 10 на 5» / «сколько будет 10 поделить на 2» ->
   (10, «÷», 2); числа словами — та же форма.
2. ЧЕСТНЫЕ ГРАНИЦЫ: «умножь 4» (нет второго числа) — None;
   «умножь на 3» (нет первого) — None; «4 умножить на 3» без
   просьбы — запись, а не речь (None); «2+2» без оборота — None.
3. ДЕЛЕНИЕ: «подели 10 на 3» — остаток честен; «подели 10 на 0» —
   честный отказ «на ноль делить нельзя» (уверенность та же:
   это знание арифметики, не догадка).
4. ЖИВОЙ ПУТЬ: реплика проходит настоящий оборот диалога
   (repl_learn) — вычисление закрывает фразу (не слепая зона),
   причина «вычислено: …», уверенность «уверен».
5. РЕГРЕССИЯ: прежние формы живы — «сколько будет 2+2»,
   «дважды два», «посчитай 5 плюс 3».

Запуск: python tools/stage248_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def check_parsing() -> None:
    """Разбор просьб своей операции: глагол называет знак."""
    from agi.core import numbers

    cases = (
        ("умножь 4 на 3", (4, "×", 3)),
        ("умножить 4 на 3", (4, "×", 3)),
        ("умножь четыре на три", (4, "×", 3)),
        ("сколько будет 4 умножить на 3", (4, "×", 3)),
        ("четыре умножить на три", (4, "×", 3)),
        ("подели 10 на 2", (10, "÷", 2)),
        ("поделить 10 на 2", (10, "÷", 2)),
        ("раздели 10 на 5", (10, "÷", 5)),
        ("разделить 10 на 5", (10, "÷", 5)),
        ("сколько будет 10 поделить на 2", (10, "÷", 2)),
        ("десять разделить на два", (10, "÷", 2)),
        ("подели десять на пять", (10, "÷", 5)),
    )
    for phrase, want in cases:
        got = numbers.expression(phrase)
        expect("248: разбор «{}» -> {}".format(phrase, want),
               got == want, str(got))


def check_honesty() -> None:
    """Честные границы: не выдумывать выражения, которых нет."""
    from agi.core import numbers

    for phrase in ("умножь 4", "умножь на 3", "подели 10",
                   "4 умножить на 3", "умножь кофе на чай",
                   "умножь 4 на 3 и на 5"):
        expect("248: «{}» — честное молчание".format(phrase),
               numbers.expression(phrase) is None,
               str(numbers.expression(phrase)))


def check_division() -> None:
    """Деление: остаток честен, ноль — честный отказ."""
    from agi.core import numbers

    expect("248: 10 ÷ 2 нацело",
           numbers.reply("подели 10 на 2") ==
           ("Я вычислил: 10 ÷ 2 = 5.", "вычислено: 10 ÷ 2 = 5", "уверен"),
           str(numbers.reply("подели 10 на 2")))
    expect("248: 10 ÷ 3 с остатком",
           "остаток 1" in numbers.reply("подели 10 на 3")[0],
           str(numbers.reply("подели 10 на 3")))
    zero = numbers.reply("подели 10 на 0")
    expect("248: деление на ноль — честный отказ",
           zero[0] == "Я не могу: на ноль делить нельзя."
           and zero[2] == "уверен", str(zero))
    expect("248: умножение — прежний канал",
           numbers.reply("умножь 4 на 3") ==
           ("Я вычислил: 4 × 3 = 12.", "вычислено: 4 × 3 = 12", "уверен"),
           str(numbers.reply("умножь 4 на 3")))


def check_live() -> None:
    """Живой оборот: просьба закрывает фразу, причина видна в «почему»."""
    state = _fresh()
    reply, reason, confidence = repl_learn("умножь 4 на 3", state)
    expect("248: живая реплика «умножь 4 на 3» — ответ",
           reply.split("\n")[0] == "Я вычислил: 4 × 3 = 12.", reply[:60])
    expect("248: причина — вычислено", reason == "вычислено: 4 × 3 = 12",
           reason)
    expect("248: вычисление уверено", confidence == "уверен", confidence)
    expect("248: фраза закрыта (не слепая зона)",
           state.counters.value("без ответа") == 0,
           str(state.counters.value("без ответа")))


def check_regression() -> None:
    """Прежние формы арифметики живы (этапы 56+61+122)."""
    from agi.core import numbers

    expect("248: «сколько будет 2+2» прежний",
           numbers.expression("сколько будет 2+2") == (2, "+", 2))
    expect("248: «дважды два» прежний",
           numbers.expression("дважды два") == (2, "×", 2))
    expect("248: «посчитай 5 плюс 3» прежний",
           numbers.expression("посчитай 5 плюс 3") == (5, "+", 3))
    expect("248: «2+2» без оборота — запись",
           numbers.expression("2+2") is None)


def run_all() -> None:
    check_parsing()
    check_honesty()
    check_division()
    check_live()
    check_regression()


if __name__ == "__main__":
    run_all()
