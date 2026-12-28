# -*- coding: utf-8 -*-
"""Разведка бюджета этапа 432: батареи, честно молчащие на живом бюджете.

Вопрос разведки (материал для живой пробы этапа 432 — «ночная смена
кузницы»): существует ли батарея, которую живой поиск (глубина
MAX_DEPTH = 4) честно не находит («не нашлось»), но глубокий поиск
той же честности (глубина +1) находит («ок»)? Такая батарея —
доказательство, что молчание бывает ПРЕДЕЛОМ БЮДЖЕТА, а не предела
языка: правда выразима примитивами, но живой потолок не дотягивается.
Ночная смена (возврат к молчаниям между встречами с глубоким
бюджетом) обязана находить такие правды — иначе рост органа общих
способностей требует человека на каждом шаге.

Метод: цепочки ПЯТИ шагов (за живым потолком) без констант и с
константой из слов просьбы собираются на живом языке (forge_lang),
примеры вычисляются САМИМ языком (цепочка применяется к входам —
материал честен: ожидаемые ответы даёт та же машина, что будет
искать), батарея проверяется:

1. живой бюджет forge_search.find (MAX_DEPTH) — обязан молчать;
2. глубокий бюджет (подмена константы модуля на MAX_DEPTH + 1) —
   обязан найти («ок», без спора «пара»).

Победитель (естественная русская просьба, живое молчание, глубокая
правда) идёт в живую пробу ДО кода — tools/probe432_before.py.

Запускается:  python tools/explore432_budget.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from agi.core import forge_search  # noqa: E402
from agi.core.forge_lang import apply_steps  # noqa: E402

# Входы строковых батарей (короткие, разные, честные для живого
# оборота: потолки разбора — 4 слова на вход, 6 на ответ; длины
# слов РАЗНЫЕ — фильтры и сортировки длин не вырождаются).
STRING_INPUTS = ["кот домище а", "уж сон ярко", "и око дом",
                 "я уж ток", "оса мёд сено"]
# Входы числовых батарей (цепочки над числами; в каждом входе есть
# чётное и нечётное — фильтры не оставляют пустой список).
NUMBER_INPUTS = ["1 2 3 4", "5 2 7 1", "9 8 6 4", "10 3 6 2",
                 "7 4 3 5"]

# Цепочки ПЯТИ шагов на живом языке: каждая — кандидат правды за
# живым потолком (глубина 5 > MAX_DEPTH = 4). Материал чисел и
# списков: замкнутый мир синтеза (строки) его не берёт вовсе —
# живой путь замолчит честно (шов этапа 426: кузница шире синтеза).
_CANDIDATES = [
    # «сумма двух самых больших чисел»: числа -> сортировка ->
    # с_конца 2 -> сумма -> к_строке
    ("сумма двух самых больших чисел",
     (("числа", ()), ("сортировка", ()), ("с_конца", (2,)),
      ("сумма", ()), ("к_строке", ()))),
    # «сумма первых двух чисел по возрастанию»: числа -> сортировка
    # -> взять 2 -> сумма -> к_строке
    ("сумма первых двух чисел по возрастанию",
     (("числа", ()), ("сортировка", ()), ("взять", (2,)),
      ("сумма", ()), ("к_строке", ()))),
    # «сумма длин слов больше двух букв»: слова -> длиннее 2 -> длины
    # -> сумма -> к_строке (фильтр слов ДО их длин: длиннее требует
    # строки, длины — уже числа)
    ("сумма длин слов больше двух букв",
     (("слова", ()), ("длиннее", (2,)), ("длины", ()),
      ("сумма", ()), ("к_строке", ()))),
    # «произведение чётных длин слов»: слова -> длины -> чётные ->
    # произведение -> к_строке
    ("произведение чётных длин слов",
     (("слова", ()), ("длины", ()), ("чётные", ()),
      ("произведение", ()), ("к_строке", ()))),
    # «сумма чётных длин слов»: слова -> длины -> чётные -> сумма ->
    # к_строке
    ("сумма чётных длин слов",
     (("слова", ()), ("длины", ()), ("чётные", ()),
      ("сумма", ()), ("к_строке", ()))),
    # «разница самого большого и наименьшего»: числа -> сортировка
    # -> с_конца 1 -> максимум... (нет: нужен обход) — вместо неё
    # «сумма номеров слов длиннее одной буквы»: слова -> длиннее 1
    # -> номера? — берём проверенное: слова -> длины -> сортировка
    # -> с_конца 2 -> сумма -> к_строке («сумма двух самых больших
    # длин слов»)
    ("сумма двух самых больших длин слов",
     (("слова", ()), ("длины", ()), ("сортировка", ()),
      ("с_конца", (2,)), ("сумма", ()))),
]


def battery(chain, inputs):
    """Примеры честной батареи: цепочка сама вычисляет ответы.

    Вход, к которому цепочка неприменима, батарею ломает (None) —
    такой кандидат честно отпадает: материал не собирается.
    """
    examples = []
    for given in inputs:
        answer = apply_steps(chain, given)
        if answer is None:
            return None
        answer = str(answer)
        if len(answer.split()) > 6:
            return None  # потолок разбора живой просьбы
        examples.append((given, answer))
    if len(set(given for given, _ in examples)) < 4:
        return None  # входы обязаны различаться
    if len(set(answer for _, answer in examples)) < 4:
        return None  # ответы обязаны различаться
    return examples


def timed_find(subject, examples, depth=None, width=None):
    """find с подменённой глубиной/шириной луча и временем поиска.

    Ширина живёт ДВУМЯ константами (forge_search.BEAM читает
    forge_rank.beam при своём импорте — прямой import связал имя) —
    разведка подменяет обе, реализация этапа пронесёт бюджет
    параметром сквозь find/_find_locked/_enumerate/forge_rank.beam.
    """
    from agi.core import forge_rank

    saved_depth = forge_search.MAX_DEPTH
    saved_beam = forge_search.BEAM
    saved_rank_beam = forge_rank.BEAM
    try:
        if depth is not None:
            forge_search.MAX_DEPTH = depth
        if width is not None:
            forge_search.BEAM = width
            forge_rank.BEAM = width
        start = time.monotonic()
        status, payload = forge_search.find(subject, examples)
        return status, payload, time.monotonic() - start
    finally:
        forge_search.MAX_DEPTH = saved_depth
        forge_search.BEAM = saved_beam
        forge_rank.BEAM = saved_rank_beam


def main() -> int:
    """Печатает победителей разведки: живое молчание + глубокая правда."""
    winners = 0
    sweeps = [(None, None), (forge_search.MAX_DEPTH + 1, 8),
              (forge_search.MAX_DEPTH + 1, 16),
              (forge_search.MAX_DEPTH + 1, 32)]
    for subject, chain in _CANDIDATES:
        examples = battery(chain, STRING_INPUTS
                           if chain[0][0] == "слова" else NUMBER_INPUTS)
        if examples is None:
            print("[ -- ] {:40s} — материал не собирается".format(subject))
            continue
        row = []
        won = False
        for depth, mult in sweeps:
            width = None if mult is None else forge_search.BEAM * mult
            status, _payload, seconds = timed_find(
                subject, examples, depth=depth, width=width)
            if status == "ок":
                won = won or (depth is not None)
            row.append("{}{:+d}:{}/{}{:.2f}с".format(
                "г" if depth else "ж", mult or 1, status,
                "", seconds))
        live = timed_find(subject, examples)
        print("[{:4s}] {:38s} {}".format(
            "WIN" if live[0] == "не нашлось" and won else "--",
            subject, " | ".join(row)))
        if live[0] == "не нашлось" and won:
            winners += 1
            print("       батарея: " + "; ".join(
                "{} = {}".format(given, answer)
                for given, answer in examples))
            print("       программа: " + forge_search.describe(chain))
    print("\nПобедителей: {} из {}".format(
        winners, len(_CANDIDATES)))
    return 0 if winners else 1


if __name__ == "__main__":
    raise SystemExit(main())
