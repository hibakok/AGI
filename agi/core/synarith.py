# -*- coding: utf-8 -*-
"""Семейство арифметики: числа — действия, не только признаки (этап 159).

Гигиена потолка 500 строк (этап 400, прецедент — synwords):
функции семейства арифметики (сумма/разность/произведение/
частное/остаток, общий разбор _numbers_of) живут здесь,
строки данных — в synbricks.BRICKS (словарь один, данные рядом
с данными; функции — рядом с функциями).

Честные правила словаря (как у synbricks): str -> str / None —
None «неприменим» (без чисел, без пары, деление на ноль).
"""
from __future__ import annotations

from typing import List, Optional


# ---- семейство арифметики (этап 159: числа — ДЕЙСТВИЯ, не только ----
# ---- признаки; вход — числа-слова, ответ — число-строка)        ----

# Общий кирпичик разбора: числа входа одним выражением (для лямбд
# сборки — тот же список в каждом коде; живые функции зовут
# _numbers_of, коды повторяют выражение — паритет до буквы на пробах
# держит проверка этапа).
_NUMBERS_EXPR = "[int(w) for w in value.split() if w.isdigit()]"


def _numbers_of(value: str) -> Optional[List[int]]:
    """Числа входа как список: [2, 3] / None (этап 159).

    Общий кирпичик семейства арифметики (как VOWELS у гласных):
    «2 3» -> [2, 3], «кот 7» -> [7], «мир» -> None. Каждое число —
    целое слово из цифр; нецелые и отрицательные записи честно
    неприменимы (не выдумывать результат).
    """
    numbers = [int(word) for word in value.split() if word.isdigit()]
    return numbers or None


def _add_brick(value: str) -> Optional[str]:
    """Кирпич суммы: сложить все числа входа («2 3» -> «5»)."""
    numbers = _numbers_of(value)
    return str(sum(numbers)) if numbers else None


def _sub_brick(value: str) -> Optional[str]:
    """Кирпич разности: из первого вычесть сумму остальных («10 4» -> «6»)."""
    numbers = _numbers_of(value)
    return str(numbers[0] - sum(numbers[1:])) if numbers else None


def _mul_brick(value: str) -> Optional[str]:
    """Кирпич произведения: перемножить все числа входа («2 3» -> «6»)."""
    numbers = _numbers_of(value)
    if not numbers:
        return None
    result = 1
    for one in numbers:
        result *= one
    return str(result)


def _div_brick(value: str) -> Optional[str]:
    """Кирпич частного: первое число нацело на второе («12 3» -> «4»).

    Деление на ноль и одно число без пары — неприменимость (None):
    кирпич не выдумывает результат. Целочисленное деление — та же
    валюта, что у примеров «12 3 = 4» (не «4.0»).
    """
    numbers = _numbers_of(value)
    if not numbers or len(numbers) < 2 or numbers[1] == 0:
        return None
    return str(numbers[0] // numbers[1])


def _mod_brick(value: str) -> Optional[str]:
    """Кирпич остатка: первое по модулю второго («7 3» -> «1»)."""
    numbers = _numbers_of(value)
    if not numbers or len(numbers) < 2 or numbers[1] == 0:
        return None
    return str(numbers[0] % numbers[1])
