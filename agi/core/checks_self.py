# -*- coding: utf-8 -*-
"""Проверки самопознания (этапы 95+97, ступени R9–R10): отдельный модуль selfcheck.

Требование лестницы (введено ступенью R9, продолжено R10):
«самопроверка покрывает новую ступень» — не только мастерская
(tools/stage92_check.py, stage94_check.py, stage96_check.py), но и САМА
ПРОГРАММА проверяет свои умения этажа «Автономия»: R9 — «знать, чего
не знаю» (карта незнания, мера ценности пробела с точным вопросом);
R10 — «учиться учиться» (статистика методов: какой источник как
отвечал, где поправляли; остывание вида — Агни сам перестаёт
вписывать поправленные выводы). До этих ступеней встроенная
самопроверка останавливалась на ранних этапах (память, мышление,
цепочки) — этаж 3 начинается с того, что программа сама видит своё
незнание и свой опыт, и сама проверяет эти умения.

core/selfcheck.py держит лимит 500 строк — новые проверки живут здесь
(прецедент — checks_think.py этапа 11). Подключение — одна строка
в run_checks core/selfcheck.py: команда «статус» и tools/selfcheck.py
подхватывают их автоматически (проверки быстрые: AppState(ram=True),
без файлов и консоли).
"""
from __future__ import annotations

from collections import namedtuple
from typing import List

from .state import AppState

# Результат проверки — тот же формат, что в core/selfcheck.py.
Check = namedtuple("Check", ["name", "ok", "detail"])


def _state_with_unknowns():
    """Состояние примера: зоны спроса, связи в знании, тройка-обрыв.

    Зоны пишутся живым кирпичиком (gaps.note), тройка — set_triple:
    как в диалоге, только без консоли (это проверка ядра, не e2e).
    «берлин» — 2 зоны и 1 связь (список «города»), «облако» — 1 зона
    без связей; «город» в тройке «москва это город» без факта —
    продолжение оборвано.
    """
    from . import triples

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("города", "москва париж берлин")
    triples.set_triple(state.memory, "москва", "город")
    state.gaps.note("берлин большой")
    state.gaps.note("где находится берлин")
    state.gaps.note("что такое облако")
    return state


def check_unknownmap() -> Check:
    """Карта незнания: разделы, честность, живость (ступень R9, этап 92).

    Ядро умения R9: незнание собирается одним взглядом — зоны со
    счётчиками, слова без фактов (спрашивали, а знания нет), тройки
    без продолжения (знаю «X это Y», а про Y — ничего); стоп-слова
    не пробелы, слово со фактом не пробел, карта живая (факт закрыл
    пробел), пустая карта честно пуста.
    """
    from . import unknownmap

    state = _state_with_unknowns()
    lines = "\n".join(unknownmap.map_lines(state))
    ok = "Слепые зоны (3):" in lines \
        and "«берлин» (спрашивали в 2 зонах)" in lines \
        and "«облако» (спрашивали в 1 зоне)" in lines
    ok = ok and "Тройки без продолжения" in lines \
        and "«город» (1 тройка: «москва это город»)" in lines
    ok = ok and "«москва»" not in lines and "«сколько»" not in lines
    # Карта живая: факт о «город» закрывает оборванное продолжение.
    state.memory.set_fact("город", "крупный населённый пункт")
    ok = ok and "Тройки без продолжения" not in "\n".join(
        unknownmap.map_lines(state))
    # Пустая карта честна: ни зон, ни опыта, ни слов.
    empty = AppState(ram=True)
    ok = ok and unknownmap.map_lines(empty) == []
    return Check("карта незнания", ok,
                 "незнание одним взглядом, честно и живо")


def check_unknownvalue() -> Check:
    """Ценность пробела: мера, выбор, точный вопрос (ступень R9, этап 94).

    Система сама выбирает, что ценнее узнать (спрос × 2 + связи +
    вопросы), и сама задаёт один точный вопрос по делу: гипотеза
    соседей — подтверждение, её нет — прямой вопрос. Контрпримеры
    и поднятое не возвращаются (анти-повтор).
    """
    from . import unknownvalue

    state = _state_with_unknowns()
    # Мера: «берлин» — спрос 2 (× 2 = 4) + 1 связь = 5; «облако» — 2;
    # слово со фактом — не пробел, мера 0.
    ok = unknownvalue.score(state, "берлин") == 5 \
        and unknownvalue.score(state, "облако") == 2 \
        and unknownvalue.score(state, "москва") == 0
    # Выбор и вопрос: самый ценный — берлин, вопрос по делу.
    found = unknownvalue.best(state)
    ok = ok and found is not None and found[0] == "берлин"
    line = unknownvalue.line(state, skip=set())
    ok = ok and line.startswith("Самый важный мой пробел: «берлин»") \
        and "?" in line
    # Точный вопрос без гипотезы — прямой: «что такое X».
    ok = ok and unknownvalue.question(state, "облако").startswith(
        "Что такое «облако»")
    # Анти-повтор: поднятое не поднимается снова.
    again = unknownvalue.line(state, skip=state.insights.words())
    ok = ok and again != "" and "«берлин»" not in again
    return Check("ценность пробела", ok,
                 "самый ценный пробел и один точный вопрос")


def check_methodstats() -> Check:
    """Статистика методов: счётчики и остывание вида (ступень R10, этап 96).

    Система учится учиться: каждый ответ — событие статистики
    (по виду и уверенности), поправки считаются отдельно; вид
    с систематическими поправками (не меньше трёх И не меньше трети
    вписанных) остывает — Агни сам перестаёт вписывать такие выводы,
    строки «статуса» называют числа честно.
    """
    from . import answerkind
    from .methodstats import MethodStats

    stats = MethodStats()
    stats.note_answer("урок", "уверен")
    stats.note_answer("урок", "не уверен")
    ok = stats.count("урок") == 2 and stats.count("урок", "уверен") == 1
    # Остывание: две поправки — мало; три при одном вписанном — остыл;
    # три из двенадцати — не систематические.
    for _ in range(2):
        stats.note_correction(answerkind.SELF_DERIVED)
    ok = ok and not stats.cooled(answerkind.SELF_DERIVED)
    stats.note_correction(answerkind.SELF_DERIVED)
    ok = ok and stats.cooled(answerkind.SELF_DERIVED)
    rare = MethodStats()
    for _ in range(12):
        rare.note_commit(answerkind.SELF_DERIVED)
    for _ in range(3):
        rare.note_correction(answerkind.SELF_DERIVED)
    ok = ok and not rare.cooled(answerkind.SELF_DERIVED)
    # Показ: строки со статистикой и честной строкой об остывании.
    lines = "\n".join(stats.lines())
    ok = ok and "поправляли 3 раз" in lines and "сам не вписываю" in lines
    return Check("статистика методов", ok,
                 "какой источник как отвечал, вид сам остывает")


def run_self_checks() -> List[Check]:
    """Проверки самопознания и статистики для «статуса» (R9–R10)."""
    return [check_unknownmap(), check_unknownvalue(), check_methodstats()]
