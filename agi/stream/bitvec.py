# -*- coding: utf-8 -*-
"""Двоичные векторы Потока-Б: три представления одной последовательности знаков.

Знак +1 — единица, знак −1 — ноль. Одна и та же последовательность знаков
живёт в трёх видах, и все переходы между ними делают функции C, а не цикл
Python:

- текст (str из '0'/'1'): строится из чисел одним проходом и транспонируется
  по токенам функцией zip (C);
- широкое целое (int, по байту на знак): байт j равен 1 для +1 и 0 для −1;
  сложение таких целых считает голоса по каждому знаку отдельно (поле байта
  не переполняется до 255 голосов), а порог берётся одной операцией;
- биты (int, по биту на знак): бит j равен 1 для +1; скалярное произведение
  двух знаковых векторов = длина − 2·подсчёт_битов(a ^ b).

Кирпичики: ones (маска единиц), tops (маска старших битов), text_of (числа
и порог -> текст), wide_of (текст -> широкое), bits_of (текст -> биты),
text_of_wide (широкое из 0/1 -> текст), text_of_top (широкое -> текст по
старшему биту поля), text_of_bits (биты -> текст), columns (тексты по
токенам -> тексты по номерам знака), dot_bits (два целых и длина -> сумма
произведений знаков), majority (широкая сумма голосов, порог, длина ->
широкое знаков решения), over_half (голоса «за», всего, длина -> широкое
знаков: «за» больше «против»), half_of (широкая сумма -> половина каждого
поля).
"""
from __future__ import annotations

from array import array
from typing import Iterable, List

_TO_BYTE = bytes.maketrans(b"01", b"\x00\x01")     # '0'/'1' -> 0/1
_TO_CHAR = bytes.maketrans(b"\x00\x01", b"01")     # 0/1 -> '0'/'1'


def ones(n: int) -> int:
    """Широкая маска: единица в младшем бите каждого из n байтов."""
    return int.from_bytes(b"\x01" * n, "little")


def tops(n: int) -> int:
    """Широкая маска: единица в старшем бите каждого из n байтов."""
    return int.from_bytes(b"\x80" * n, "little")


_SIGN = bytes(49 if b < 128 else 48 for b in range(256))   # знак числа -> '1'/'0'


def text_of(values: List[float], half: float = 0.0) -> str:
    """Текст знаков: '1', где число положительно, иначе '0'.

    Знак читается прямо из байтов float32 функциями C (array, срез,
    translate) — без цикла Python. Нуль считается положительным; порог
    half отличен от нуля — обычный цикл (редкий случай).
    """
    if half != 0.0 or not isinstance(values, list):
        return "".join("1" if v > half else "0" for v in values)
    return array("f", values).tobytes()[3::4].translate(_SIGN).decode("ascii")


def wide_of(text: str) -> int:
    """Текст -> широкое целое (байт на знак)."""
    return int.from_bytes(text.encode().translate(_TO_BYTE), "little")


def bits_of(text: str) -> int:
    """Текст -> биты (бит j равен j-му знаку)."""
    return int(text[::-1], 2)


def text_of_wide(value: int, n: int) -> str:
    """Широкое целое из байтов 0/1 -> текст знаков длины n."""
    return value.to_bytes(n, "little").translate(_TO_CHAR).decode("ascii")


def text_of_top(value: int, n: int) -> str:
    """Широе целое -> текст: '1', где старший бит байта поднят."""
    return ((value >> 7) & ones(n)).to_bytes(n, "little").translate(
        _TO_CHAR).decode("ascii")


def text_of_bits(value: int, n: int) -> str:
    """Биты -> текст знаков длины n."""
    return format(value, "0{}b".format(n))[::-1]


def columns(texts: List[str]) -> List[str]:
    """Тексты по токенам -> тексты по номерам знака (транспонирование)."""
    return ["".join(column) for column in zip(*texts)]


def dot_bits(a: int, b: int, n: int) -> int:
    """Сумма произведений знаков двух векторов длины n."""
    return n - 2 * (a ^ b).bit_count()


def majority(votes: int, threshold: int, n: int) -> int:
    """Широкое знаков решения: байт 1, где голосов не меньше порога.

    votes — широкая сумма (голос = 1 в байте), голосов не больше 127.
    Приём: к каждому полю прибавляется 128 − порог; старший бит поля
    поднимается ровно тогда, когда голосов ≥ порога. Переноса между
    полями нет: сумма в поле не больше 255.
    """
    fill = int.from_bytes(bytes([128 - threshold]) * n, "little")
    return ((votes + fill) >> 7) & ones(n)


def half_of(total: int, n: int) -> int:
    """Половина каждого поля (округление вниз) широкой суммы."""
    return (total & ~ones(n)) >> 1


def over_half(for_votes: int, total: int, n: int) -> int:
    """Широкое знаков разности «за» − «против»: 1, где «за» больше.

    total = «за» + «против» (широкая сумма). Порог свой у каждого поля,
    поэтому заполняющая константа считается широким вычитанием (без
    займа: половина не больше 63, сумма голосов не больше 128).
    """
    base = int.from_bytes(b"\x7f" * n, "little")
    fill = base - half_of(total, n)
    return ((for_votes + fill) >> 7) & ones(n)


def over_each(p: int, q: int, n: int, tie: int) -> int:
    """Широкое решение «p больше q»: 1, где p > q; при p == q — бит tie.

    Сравнение беззнаковых полей: больше ⇔ больше половины суммы.
    Сумма p + q не должна превышать 128 (иначе заполняющая константа
    перенесётся в соседнее поле).
    """
    total = p + q
    greater = over_half(p, total, n)
    less = over_half(q, total, n)
    undecided = ones(n) & ~(greater | less)
    return greater | (undecided & tie)
