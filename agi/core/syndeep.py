# -*- coding: utf-8 -*-
"""Кандидаты глубины 2 гейта разнообразия: фантомы против правд (этап 415).

Гигиена потолка 500 строк syngate.py (прецедент — synmake этапа 158,
synparse 174, synreply 399): фильтры «настоящей второй правды»
перебора композиций двух атомов переехали сюда БЕЗ изменения смысла;
syngate.candidates зовёт deep_candidates одним вызовом.

РАНА 415 (живой оборот, замер — tools/probe415_before.py, сцена А):
батарея «сколько гласных в слове: мир = 1, соль = 1» — атом уровня 1
ОДИН («число слов»: оба входа по одному слову), гейт 399/402 честно
молчал, а композиция «гласные → длина» проходила батарею тоже: поиск
breadth-first брал КОРОТКУЮ ЛОЖЬ уровня 1, монтаж врал применением
(«банан» -> «1» при правде «2»). Гейт обязан видеть ГЛУБИНУ, которой
живёт поиск.

Пять фильтров честности (все выведены замерами на живых батареях
этапов 156–165; ни один не угадан):

(0) СУД — НЕ РАБОТА: батарея с ответами «да»/«нет» — суждение;
    у суждения вторая правда глубины 2 — та же работа с меньшим
    материалом («без повторов → одинаковые первые» судит вход
    без первой буквы), различитель разведёт только СМЫСЛЫ
    суждения, не глубину. Гейт глубины 2 на суде молчит (окно 162).
(1) НИ ОДИН КОМПОНЕНТ ОДИН НЕ ПРОХОДИТ батарею: «длина → переворот»
    на «мир = 3» — хвост-тождество на образе головы; «заглавными →
    длина» — «длина» сама проходит (регистр длину не меняет). Оба —
    фантомы первой правды: перебор берёт атом, спрашивать пару
    против тождества — просить невыполнимого.
(2) ГОЛОВА СУЖАЕТ СОДЕРЖАНИЕ: несущий набор символов выхода головы
    строго меньше входа хотя бы на одном примере («гласные»/
    «хвост»/«первый» удаляют буквы — вопрос ДРУГОЙ;
    «заглавными»/«склейка»/«слова с конца» переупаковывают то же
    содержание — второго вопроса нет).
(3) ХВОСТ ЖИВ НА ОБРАЗЕ ГОЛОВЫ: tail(head(x)) != head(x) хотя бы
    на одном примере («длина → длины слов» на «мир = 1»: хвост
    над односимвольным числом спит, работа у головы).
(4) ХВОСТЫ-СИНОНИМЫ СКЛЕИВАЮТСЯ: на образе головы неразличимые
    хвосты («гласные → длина» и «гласные → длины слов» на
    гласных-строках) — одна работа, живёт первый по алфавиту

Имена кандидатов — «голова → хвост» (валюта текстов программ
синтеза). Порядок — алфавит пар (детерминизм). Стоимость: 44² ~
2 тысячи упорядоченных пар с применением на примерах — миллисекунды.

Кирпичики модуля (по методике: вход, выход, функция):

- deep_candidates(examples, bricks) -> [«голова → хвост»]: композиции
  двух атомов, проходящие батарею и все фильтры честности;
- verdict_battery(examples) -> bool: батарея — суд (да/нет);
- carriers(value) -> несущие символы мультимножеством (буквы/цифры).

Модуль — часть гейта синтеза: знает только словарь кирпичей
и применение композиций (synthesis._apply); ни про консоль,
ни про хранение он не знает.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple


def verdict_battery(examples: List[Tuple[str, str]]) -> bool:
    """Правда ли батарея — СУД (какой-то ответ «да»/«нет»): True.

    Фильтр (0): предикатные батареи («кот кот = да, кот пес = нет»)
    — вопросы суждения; вторая правда глубины 2 у суждения — та же
    работа с меньшим материалом, различитель разведёт только смыслы
    суждения, а не их глубину. Гейт глубины 2 на суде молчит, уровни
    1/семей живут прежним порядком. Прецедент валют: этап 162 сам
    делил суд от работы (предикаты — отдельное семейство словаря).
    """
    return any(expected in ("да", "нет")
               for _given, expected in examples)


def carriers(value: Optional[str]) -> Optional[str]:
    """Несущие символы значения: буквы/цифры мультимножеством / None.

    Кирпичик фильтра (2): регистр, пробелы и порядок — упаковка,
    НЕ содержание; содержание — какие буквы/цифры сколько раз.
    """
    if value is None:
        return None
    return "".join(sorted(ch for ch in value if ch.isalnum()))


def _narrowing(first: str, examples: List[Tuple[str, str]],
               bricks: Dict[str, tuple]) -> bool:
    """Правда ли ГОЛОВА сужает содержание хотя бы на одном примере.

    Фильтр (2): голова, чей несущий набор на каком-то примере
    СТРОГО меньше входа (удалила символы), — меняет сам вопрос
    («гласные» отбирает буквы); голова-переупаковщик держит то же
    содержание — второй правды нет. Неприменимая голова — не путь
    кандидата вовсе.
    """
    for given, _expected in examples:
        head = bricks[first][0](given)
        once, again = carriers(given), carriers(head)
        if again is None:
            return False
        if once is not None and len(again) < len(once):
            return True
    return False


def _passes_alone(name: str, examples: List[Tuple[str, str]],
                  bricks: Dict[str, tuple]) -> bool:
    """Правда ли атом ОДИН воспроизводит всю батарею (фильтр 1)."""
    if name not in bricks:
        return False
    for given, expected in examples:
        made = bricks[name][0](given)
        if made is None or made != expected:
            return False
    return True


def _idle_tail(first: str, second: str,
               examples: List[Tuple[str, str]],
               bricks: Dict[str, tuple]) -> bool:
    """Правда ли хвост тождественен на образе головы (спит) — True.

    Фильтр (3): tail(head(x)) == head(x) на всех примерах — хвост
    НЕ РАБОТАЕТ на том, что производит голова («длина → длины слов»
    на «мир = 1»: «длины слов»('1') = '1'), работа у головы, второй
    правды нет. Настоящая композиция хвостом СЧИТАЕТ («длина»('м') =
    '1'). None-голова — не кандидат вовсе.
    """
    for given, _expected in examples:
        head = bricks[first][0](given)
        if head is None:
            return True
        tail = bricks[second][0](head)
        if tail is None or tail != head:
            return False
    return True


def _synonym_tail(first: str, second: str, taken: List[str],
                  examples: List[Tuple[str, str]],
                  bricks: Dict[str, tuple]) -> bool:
    """Правда ли хвост — синоним уже принятого на том же образе.

    Фильтр (4): у головы «first» на примерах батареи хвосты «second»
    и какой-то уже принятый дают ОДИНАКОВЫЙ выход на ВСЕХ примерах —
    работы на этом образе неразличимы, хвост синоним; в гейте живёт
    первый по алфавиту (детерминизм).
    """
    for other_line in taken:
        if not other_line.startswith(first + " → "):
            continue
        other = other_line[len(first) + 3:]
        same = True
        for given, _expected in examples:
            head = bricks[first][0](given)
            if head is None:
                same = False
                break
            if bricks[second][0](head) != bricks[other][0](head):
                same = False
                break
        if same:
            return True
    return False


def deep_candidates(examples: List[Tuple[str, str]],
                    bricks: Dict[str, tuple]) -> List[str]:
    """Композиции двух атомов — настоящие вторые правды: [«а → б»].

    Перебор упорядоченных пар атомов (а → б и б → а — разные
    работы), применение — synthesis._apply с тем же словарём, ни
    одного нового механизма. Тождества отсекаются правилом 338
    (outcome == given — не работа) на каждом примере. Возвращает
    имена «голова → хвост», прошедшие ВСЕ фильтры (0)–(4); пустой
    список — вторых правд глубины 2 нет (гейт молчит).

    ЭТАП 415-Б: синонимом бывает не только хвост у одной головы,
    но и ВЕСЬ кандидат против атома уровня 1 («длины слов →
    среднее чисел» == «средняя длина слов» глобально: среднее
    длин — то же среднее). Работы совпадают на ВСЕЙ батарее —
    различителя не существует, кандидат — синоним атома, атом
    главнее (перебор берёт его уровнем 1, гейт 399 жив прежним
    порядком).
    """
    from . import synthesis

    reals: List[str] = []
    if not examples or verdict_battery(examples):
        return reals
    for first in sorted(bricks):
        narrowing = _narrowing(first, examples, bricks)
        for second in sorted(bricks):
            if second == first:
                continue
            program = (first, second)
            made_work = False
            ok = True
            for given, expected in examples:
                outcome = synthesis._apply(program, given, bricks)
                if outcome is None or outcome != expected:
                    ok = False
                    break
                if outcome != given:
                    made_work = True
            if not ok or not made_work:
                continue
            if _idle_tail(first, second, examples, bricks):
                continue
            if _passes_alone(first, examples, bricks) \
                    or _passes_alone(second, examples, bricks):
                continue
            if not narrowing:
                continue
            if _synonym_tail(first, second, reals, examples, bricks):
                continue
            reals.append(" → ".join(program))
    return reals
