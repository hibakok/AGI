# -*- coding: utf-8 -*-
"""Кузница: константы шагов поиска из материала (этап 436).

Вынесены из forge_search гигиеной потолка 500 строк (прецедент —
forge_rank из forge_search, этап 433): сбор констант перебора —
чистые данные по материалу просьбы, свой модуль с той же валютою
потолков.

Кирпичики модуля (по методике: вход, выход, функция):

- consts_of(subject, examples) -> (число, ...) — пул констант
  перебора: цифры предмета и примеров + числа-слова («двух» -> 2)
  + 1, 2, 3; ЭТАП 436: при выросшем языке (forge_vocab) в пул
  подмешиваются СИМВОЛЬНЫЕ константы материала — ord('.') = 46
  для выращенных семейств «счёт_символа» (символьный материал —
  своим срезом MAX_CHAR_CONSTS: цифры не вытесняются).
- _word_number(word) -> число / None — число-слово предмета.

Модуль — чистые данные: ни про фразу, ни про состояние, ни про
консоль он не знает; зовётся forge_search._find_locked (перебор).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

# Потолки пула констант (та же валюта, что BEAM/MAX_DEPTH:
# честные числа, названные в докстринге).
MAX_CONSTS = 8         # числовых констант шага
MAX_CHAR_CONSTS = 8     # символьных констант (свой срез, 436)

# Формы чисел-слов (именительный + падежи; точное совпадение —
# без префиксов: «дверь» не притворяется «двумя»).
_WORD_NUMBERS = {
    "один": 1, "одна": 1, "одно": 1, "одну": 1, "одной": 1,
    "одному": 1, "одним": 1,
    "два": 2, "две": 2, "двух": 2, "двум": 2, "двумя": 2,
    "двоих": 2, "двойка": 2,
    "три": 3, "трёх": 3, "трех": 3, "трем": 3, "трём": 3, "тремя": 3,
    "четыре": 4, "четырёх": 4, "четырех": 4, "четырём": 4,
    "четырем": 4, "четырьмя": 4,
    "пять": 5, "пяти": 5, "пятью": 5,
    "шесть": 6, "шести": 6, "шестью": 6,
    "семь": 7, "семи": 7, "семью": 7,
    "восемь": 8, "восьми": 8, "восемью": 8,
    "девять": 9, "девяти": 9, "девятью": 9,
    "десять": 10, "десяти": 10, "десятью": 10,
}

_Step = Tuple[str, Tuple[int, ...]]
_Example = Tuple[str, str]


def _word_number(word: str) -> Optional[int]:
    """Число-слово предмета: «двух» -> 2 / None (не число-слово)."""
    cleaned = "".join(ch for ch in word.lower() if ch.isalnum())
    return _WORD_NUMBERS.get(cleaned)


def _subject_numbers(subject: str) -> set:
    """Числа самой просьбы: цифры-токены + числа-слова («двух» -> 2)."""
    found = set()
    for token in subject.split():
        if token.isdigit() and len(token) <= 3:
            found.add(int(token))
        number = _word_number(token)
        if number is not None:
            found.add(number)
    return found


def consts_of(subject: str, examples: List[_Example]) -> Tuple[int, ...]:
    """Константы шагов из материала: цифры предмета и примеров +
    числа-слова предмета («слова длиннее ДВУХ букв» — константа 2
    живёт в самой просьбе) + 1, 2, 3 (частые фильтры); потолок
    MAX_CONSTS. Порядок возрастающий — детерминизм.

    ЭТАП 436 (символьный пул): если в живом языке есть ВЫРАЩЕННЫЕ
    примитивы (словарь forge_vocab не пуст), в пул подмешиваются
    и СИМВОЛЬНЫЕ константы материала — ord('.') = 46 (семейства
    «счёт_символа» берут константу-номер символа; ВСЕ символы
    текста, не только буквы — точка материалом жива). Срез — СВОИМ
    потолком (MAX_CHAR_CONSTS, отдельная валюта): символьный материал
    НЕ вытесняет цифры и не раздувает перебор. Язык не вырос —
    пул прежний побитово.
    """
    found = _subject_numbers(subject) | set((1, 2, 3))
    for given, expected in examples:
        for text in (given, expected):
            for token in text.split():
                if token.isdigit() and len(token) <= 3:
                    found.add(int(token))
    from . import forge_vocab

    if forge_vocab.has_grown():
        chars = set()
        for token in subject.split():
            chars.update(ord(ch) for ch in token if not ch.isspace())
        for given, expected in examples:
            for text in (given, expected):
                chars.update(ord(ch) for ch in text if not ch.isspace())
        # Цифры — своим срезом, символьный материал — своим: точка
        # не тонет (урок замера: общий пул вытеснял её).
        numbers = tuple(sorted(found)[:MAX_CONSTS])
        merged = sorted(set(numbers) | set(chars))[:MAX_CONSTS
                                                   + MAX_CHAR_CONSTS]
        return tuple(merged)
    return tuple(sorted(found)[:MAX_CONSTS])


