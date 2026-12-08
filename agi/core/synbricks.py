# -*- coding: utf-8 -*-
"""Словарь кирпичей синтеза: одна операция — один кирпич (этапы 156–157).

Синтез программ из примеров (synthesis.py) собирает новые способности
поиском композиций маленьких кирпичей-примитивов. Этот модуль — сам
СЛОВАРЬ: данные, а не логика; один кирпень — одна строка в BRICKS
(как предмет у позиционных систем — параметр, не копия кода). Этап 157
(зонт уровня 9 «Глобальных планов», разрыв 4 разбора: «словарь
кирпичей мал») вырос из 8 строковых операций до трёх семейств:

- строки: переворот, регистр, первый, последний, по алфавиту,
  без повторов;
- числа: длина, сумма цифр, номер буквы (числа ходят строками —
  та же валюта, что у примеров «мир = 3»);
- списки и сравнения: слова по алфавиту, гласные, согласные,
  большее, меньшее.

Честные правила словаря (одно на всё):

- функция кирпича принимает str и возвращает str / None — None
  значит «кирпич неприменим к входу» (сумма цифр без цифр,
  номер буквы без буквы), композиция с None не складывается
  и не выдумывает результат;
- код кирпича (лямбда для сборки модуля) обязан совпадать
  с живой функцией ДО БУКВЫ — проверка песочницы гоняется
  на собранном модуле, и расхождение честно краснеет (находка
  отладки этапа 156);
- новый кирпень — одна строка данных с парой «функция + код»:
  поиск, сборка и проверки подхватывают сами (правило методики:
  одно изменение — минимум мест правки).
"""
from __future__ import annotations

from typing import Callable, Dict, Optional, Tuple

# Гласные и согласные русского языка (кирпичи «гласные»/«согласные»).
VOWELS = "аеёиоуыэюя"
CONSONANTS = "бвгджзйклмнпрстфхцчшщ"

# Алфавит для кирпича «номер буквы»: а — 1 … я — 33 (33 буквы).
ALPHABET = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"


def _len_brick(value: str) -> Optional[str]:
    """Кирпич счёта: длина входа числом-строкой («мир» -> «3»)."""
    return str(len(value))


def _rev_brick(value: str) -> Optional[str]:
    """Кирпич переворота: вход задом наперёд («мир» -> «рим»)."""
    return value[::-1]


def _upper_brick(value: str) -> Optional[str]:
    """Кирпич регистра: вход заглавными («мир» -> «МИР»)."""
    return value.upper()


def _lower_brick(value: str) -> Optional[str]:
    """Кирпич регистра: вход строчными («МИР» -> «мир»)."""
    return value.lower()


def _first_brick(value: str) -> Optional[str]:
    """Кирпич начала: первый символ входа («мир» -> «м»)."""
    return value[:1] if value else None


def _last_brick(value: str) -> Optional[str]:
    """Кирпич конца: последний символ входа («мир» -> «р»)."""
    return value[-1:] if value else None


def _sort_brick(value: str) -> Optional[str]:
    """Кирпич порядка: символы входа по алфавиту («мир» -> «имир»)."""
    return "".join(sorted(value))


def _uniq_brick(value: str) -> Optional[str]:
    """Кирпич повтора: символы входа без повторов («ааб» -> «аб»)."""
    return "".join(dict.fromkeys(value))


def _digitsum_brick(value: str) -> Optional[str]:
    """Кирпич цифр: сумма цифр входа («12» -> «3», «45» -> «9»)."""
    digits = [int(ch) for ch in value if ch.isdigit()]
    return str(sum(digits)) if digits else None


def _letterindex_brick(value: str) -> Optional[str]:
    """Кирпич алфавита: номер первой буквы («а» -> «1», «я» -> «33»)."""
    first = value[:1].lower()
    return str(ALPHABET.index(first) + 1) if first in ALPHABET else None


def _vowels_brick(value: str) -> Optional[str]:
    """Кирпич гласных: гласные входа по порядку («мир» -> «и»)."""
    found = "".join(ch for ch in value.lower() if ch in VOWELS)
    return found or None


def _cons_brick(value: str) -> Optional[str]:
    """Кирпич согласных: согласные входа по порядку («мир» -> «мр»)."""
    found = "".join(ch for ch in value.lower() if ch in CONSONANTS)
    return found or None


def _words_brick(value: str) -> Optional[str]:
    """Кирпич списка: слова входа по алфавиту («зоя аня» -> «аня зоя»)."""
    return " ".join(sorted(value.split())) or None


def _max_brick(value: str) -> Optional[str]:
    """Кирпич сравнения: большее из чисел входа («3 5» -> «5»)."""
    numbers = [int(word) for word in value.split() if word.isdigit()]
    return str(max(numbers)) if numbers else None


def _min_brick(value: str) -> Optional[str]:
    """Кирпич сравнения: меньшее из чисел входа («3 5» -> «3»)."""
    numbers = [int(word) for word in value.split() if word.isdigit()]
    return str(min(numbers)) if numbers else None


# Словарь кирпичей: имя -> (живая функция, код лямбды для сборки).
# Новый кирпень — одна строка здесь (данные, не логика). Код и живая
# функция обязаны совпадать до буквы (паритет проверяет мастерская;
# находка отладки этапа 156: код «без повторов» sorted(set(...))
# менял порядок — «ммии» давал «им», а не «ми»).
BRICKS: Dict[str, Tuple[Callable[[str], Optional[str]], str]] = {
    "длина": (_len_brick, "lambda value: str(len(value))"),
    "переворот": (_rev_brick, "lambda value: value[::-1]"),
    "заглавными": (_upper_brick, "lambda value: value.upper()"),
    "строчными": (_lower_brick, "lambda value: value.lower()"),
    "первый": (_first_brick, "lambda value: value[:1] if value else None"),
    "последний": (_last_brick, "lambda value: value[-1:] if value else None"),
    "по алфавиту": (_sort_brick, 'lambda value: "".join(sorted(value))'),
    # Код «без повторов» — dict.fromkeys: сохраняет порядок первых
    # вхождений (sorted(set(...)) менял порядок — проверка песочницы
    # честно краснела; находка отладки этапа 156).
    "без повторов": (_uniq_brick, 'lambda value: "".join(dict.fromkeys(value))'),
    # Этап 157 — числа, списки, сравнения (зонт уровня 9).
    "сумма цифр": (
        _digitsum_brick,
        "lambda value: str(sum(int(ch) for ch in value if ch.isdigit())) "
        "if any(ch.isdigit() for ch in value) else None"),
    "номер буквы": (
        _letterindex_brick,
        'lambda value: str("абвгдеёжзийклмнопрстуфхцчшщъыьэюя"'
        ".index(value[:1].lower()) + 1) "
        'if value[:1].lower() in "абвгдеёжзийклмнопрстуфхцчшщъыьэюя" '
        "else None"),
    "гласные": (
        _vowels_brick,
        'lambda value: "".join(ch for ch in value.lower() '
        'if ch in "аеёиоуыэюя") or None'),
    "согласные": (
        _cons_brick,
        'lambda value: "".join(ch for ch in value.lower() '
        'if ch in "бвгджзйклмнпрстфхцчшщ") or None'),
    "слова по алфавиту": (
        _words_brick,
        'lambda value: " ".join(sorted(value.split())) or None'),
    "большее": (
        _max_brick,
        "lambda value: str(max(int(word) for word in value.split() "
        "if word.isdigit())) if any(word.isdigit() "
        "for word in value.split()) else None"),
    "меньшее": (
        _min_brick,
        "lambda value: str(min(int(word) for word in value.split() "
        "if word.isdigit())) if any(word.isdigit() "
        "for word in value.split()) else None"),
}
