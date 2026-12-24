# -*- coding: utf-8 -*-
"""Сверка нового synthesis.search со старым (побитово) + замер.

Старый поиск переизложен здесь ПОДЛИННИКОМ (применение каждой
программы целиком) — эталон. Новый (в репозитории) обязан вернуть
ту же программу на каждой батарее: найденную — ту же, молчание —
молчание. Диагностика сессии 218 (лечение долгих тестов).
"""
import sys
import time
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.core import synthesis  # noqa: E402
from agi.core.synbricks import BRICKS  # noqa: E402

MAX_DEPTH = synthesis.MAX_DEPTH
MAX_PROGRAMS = synthesis.MAX_PROGRAMS
SEARCH_EXAMPLES = synthesis.SEARCH_EXAMPLES
IDENTITY = synthesis.IDENTITY


def _apply_old(program, value, bricks):
    current = value
    for name in program:
        current = bricks[name][0](current)
        if current is None:
            return None
    return current


def search_old(examples, vocab=None):
    """Эталон: прежний перебор (каждая программа — с нуля)."""
    if not examples:
        return None
    bricks = vocab if vocab is not None else BRICKS
    names = sorted(bricks)
    tried = 0

    def _ok(program):
        nonlocal tried
        tried += 1
        if tried > MAX_PROGRAMS:
            raise synthesis._NotFound()
        made_work = False
        for given, expected in examples[:SEARCH_EXAMPLES]:
            outcome = _apply_old(program, given, bricks)
            if outcome is None or outcome != expected:
                return False
            if outcome != given:
                made_work = True
        return made_work or program == (IDENTITY,)

    try:
        stack = deque([()])
        while stack:
            program = stack.popleft()
            if program and _ok(program):
                return program
            if len(program) < MAX_DEPTH:
                stack.extend(program + (name,) for name in names)
        return None
    except synthesis._NotFound:
        return None


# Батареи: найденные программы разной глубины и честные молчания.
CASES = [
    [("мир", "3"), ("12", "2")],                      # уровень 1: длина
    [("мир", "РИМ"), ("кот", "ТОК")],                 # уровень 2: заглавными→переворот
    [("мир", "7"), ("соль", "9")],                    # молчание полное
    [("оса", "ж"), ("мама", "м"), ("поле", "о"), ("море", "е")],  # молчание 421
    [("дом кот", "6"), ("а б", "2")],                 # буквы без пробелов
    [("дом", "дом")],                                 # один пример — ищется тождество
    [("дом кот", "кот дом")],                         # слова с конца
    [("а", "а"), ("б", "а")],                         # молчание противоречия
    [("12", "3"), ("45", "9")],                       # сумма цифр
    [("мир", "мир"), ("кот", "кот")],                 # тождество — только IDENTITY
    [("гроза", "5")],                                 # один пример — длина?
    [("мама мыла", "мамамыла")],                      # склейка
    [("а б в", "3"), ("привет", "1")],                # число слов
]


def main() -> None:
    bad = 0
    for case in CASES:
        started = time.perf_counter()
        old = search_old(case)
        old_time = time.perf_counter() - started
        started = time.perf_counter()
        new = synthesis.search(case)
        new_time = time.perf_counter() - started
        mark = "OK " if old == new else "РАСХОЖДЕНИЕ"
        if old != new:
            bad += 1
        print("{} old={} ({:.3f} с) new={} ({:.3f} с) ×{:.1f}".format(
            mark, old, old_time, new, new_time,
            old_time / new_time if new_time else 0))
    print("\nИтог: {} расхождений из {} батарей".format(bad, len(CASES)))


if __name__ == "__main__":
    main()
