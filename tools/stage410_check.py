# -*- coding: utf-8 -*-
"""Проверки этапов 410–411 (врата вопросной головы + чёт/нечёт словом).

ЭТАП 410 — ВОПРОСНАЯ ГОЛОВА С ПАРАМИ (рана врат; живая проба ДО
кода — tools/probe410_before.py, сцены А–Б): «чётное или нечётное
число букв: дом = нечёт, море = чёт» не доходила до синтеза
ВООБЩЕ — врата 406 держали вопрос честно (вопросное слово или
«или» — спрашивание, спрос cantdo), но МАТЕРИАЛ ПАР — самая
сильная печать учёбы. Лечение: вопрос С парами (MIN_EXAMPLES
чистых пар той же чисткой) — учит; вопрос БЕЗ пар — прежний
спрос. Врата — agi/core/synrequest.py (гигиена потолка 500:
synparse.py 510 -> 430; переэкспорт _noun_request жив).

ЭТАП 411 — ЧЁТ/НЕЧЁТ СЛОВОМ (замер probe411: parse 8/8, звучат
3/8 — молчания одной семьи): «чётное или нечётное число
букв/цифр/слов» просит чётность СЛОВОМ («дом = нечёт, море =
чёт»), а словарь знал только предикат «чётное число» валютой
«да»/«нет» (этап 400) — ни одна композиция не переводит валюту.
Лечение: кирпич «чёт или нечёт» (функция — synword.py, строка
данных — synbricks.py; словарь 43 -> 44).

Проверки (каждая — самостоятельный замер):
410:
1. ВОПРОС С ПАРАМИ УЧИТ: parse жив, живой оборот — монтаж;
2. ВОПРОС БЕЗ ПАР — СПРОС: parse=None, живой оборот молчит
   (спрашивание, не учёба);
3. ПОВЕСТВОВАНИЯ ЧИСТЫ: «москва — столица россии», «погода
   сегодня: дождь = идёт» — не учёба;
4. СУЩЕСТВИТЕЛЬНАЯ ГОЛОВА 406 ПРЕЖНЯЯ: «первые буквы слов: …»
   — прежний путь без изменений;
5. ПОВЕЛИТЕЛЬНАЯ ГОЛОВА ПРЕЖНЯЯ: «скажи…» — морфология жива.
411:
6. КИРПИЧ ЖИВ: функция и код-лямбда в паритете, честные
   границы (пустой вход — None);
7. ЧЁТНОСТЬ БУКВ УЧИТСЯ: «скажи чётное или нечётное число
   букв» — композиция «чёт или нечёт» (длина гасится самим
   кирпичом);
8. ПРИМЕНЕНИЕ ЧЕСТНО: «море» -> «чёт», «дом» -> «нечёт»;
9. ЧЁТНОСТЬ ЦИФР/СЛОВ: те же просьбы другими единицами —
   композиции «только цифры → чёт или нечёт» /
   «без повторов → чёт или нечёт»;
10. ПРЕДИКАТ 400 ПРЕЖНИЙ: «чётное ли число: 4 = да, 7 = нет»
    — валюта «да/нет» жива (слой не тронут).

Запускается всё вместе:  python tools/selfcheck.py --stages 410-411
"""
from __future__ import annotations

from checklib import expect, repl_turn

# Фразы проверок (проверены арифметикой: «дом» — 3 буквы, нечёт;
# «море» — 4, чёт; «12» — 2 цифры; «123» — 3; «дом кот» — 2 слова).
Q_LETTERS = ("чётное или нечётное число букв: "
             "дом = нечёт, море = чёт")
Q_ASKING = "чётное или нечётное число букв: дом?"
Q_NOUN = "первые буквы слов: мама мыла раму = ммр, кот ел рыбу = кер"
Q_IMPERATIVE = ("скажи чётное или нечётное число букв: "
                "дом = нечёт, море = чёт")


def check_question_teaches() -> None:
    """1: вопросная голова с парами — доходит и учится."""
    from agi.core import synparse
    from agi.core.state import AppState

    parsed = synparse.parse(Q_LETTERS)
    expect("410-врата: вопрос с парами — parse жив",
           parsed is not None, str(parsed))
    answer = repl_turn(Q_LETTERS, AppState(ram=True))
    expect("410-врата: вопрос с парами — учёба живым оборотом",
           "НАШЛА" in answer, answer[:100])


def check_question_asks() -> None:
    """2: вопрос без пар — спрашивание, не учёба."""
    from agi.core import synparse
    from agi.core.state import AppState

    parsed = synparse.parse(Q_ASKING)
    expect("410-врата: вопрос без пар — parse молчит",
           parsed is None, str(parsed))
    answer = repl_turn(Q_ASKING, AppState(ram=True))
    expect("410-врата: вопрос без пар — живой оборот не учит",
           "НАШЛА" not in answer, answer[:80])


def check_narrations() -> None:
    """3: повествования с парами — не учёба (контроль 406 жив)."""
    from agi.core import synparse
    from agi.core.state import AppState

    for phrase in ("москва — столица россии",
                   "погода сегодня: дождь = идёт"):
        parsed = synparse.parse(phrase)
        answer = repl_turn(phrase, AppState(ram=True))
        says = "НАШЛА" in answer or "уже есть" in answer
        expect("410-контроль: «{}» — не учёба".format(phrase[:30]),
               parsed is None and not says, answer[:70])


def check_old_heads() -> None:
    """4–5: головы 406 и повелительная — прежние пути."""
    from agi.core import synparse
    from agi.core.state import AppState

    parsed = synparse.parse(Q_NOUN)
    expect("410-прежде: существительная голова 406 — parse жив",
           parsed is not None, str(parsed))
    answer = repl_turn(Q_NOUN, AppState(ram=True))
    expect("410-прежде: существительная голова — звучит",
           "НАШЛА" in answer or "уже есть" in answer, answer[:80])
    imperative = repl_turn(Q_IMPERATIVE, AppState(ram=True))
    expect("410-прежде: повелительная голова — жива (310)",
           "НАШЛА" in imperative or "уже есть" in imperative,
           imperative[:80])


def check_brick_parity() -> None:
    """6: кирпич «чёт или нечёт» — паритет и честные границы."""
    from agi.core.synbricks import BRICKS

    fn, code = BRICKS["чёт или нечёт"]
    ev = eval(code)  # noqa: S307 — код кирпича, не пользовательский
    probes = ("дом", "море", "12", "123", "мама", "а")
    expect("411-кирпич: функция и код совпадают (паритет)",
           all(fn(probe) == ev(probe) for probe in probes))
    expect("411-кирпич: «дом» -> «нечёт», «море» -> «чёт»",
           fn("дом") == "нечёт" and fn("море") == "чёт")
    expect("411-кирпич: пустой вход — честный None",
           fn("") is None)


def check_letters_teach() -> None:
    """7–8: чётность букв учится и применяется честно."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    answer = repl_turn(Q_IMPERATIVE, state)
    expect("411-буквы: «скажи чётное или нечётное…» — монтаж",
           "НАШЛА" in answer and "чёт или нечёт" in answer,
           answer[:110])
    fresh_one = repl_turn("скажи чётное или нечётное число букв: море",
                          state)
    expect("411-буквы: применение «море» -> «чёт»",
           fresh_one.strip() == "чёт", fresh_one[:40])
    fresh_two = repl_turn("скажи чётное или нечётное число букв: дом",
                          state)
    expect("411-буквы: применение «дом» -> «нечёт»",
           fresh_two.strip() == "нечёт", fresh_two[:40])


def check_units_teach() -> None:
    """9: чётность цифр и слов — композиции той же способностью."""
    from agi.core.state import AppState

    digits = "скажи чётное или нечётное число цифр: 12 = чёт, 123 = нечёт"
    state = AppState(ram=True)
    answer = repl_turn(digits, state)
    expect("411-цифры: «число цифр» — монтаж композиции",
           "НАШЛА" in answer, answer[:110])
    words = ("скажи чётное или нечётное число слов: "
             "дом кот = чёт, дом = нечёт")
    state2 = AppState(ram=True)
    answer2 = repl_turn(words, state2)
    expect("411-слова: «число слов» — монтаж композиции",
           "НАШЛА" in answer2, answer2[:110])


def check_predicate_old() -> None:
    """10: предикат «чётное число» 400 — валюта «да/нет» прежняя."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    answer = repl_turn("скажи чётное ли число: 4 = да, 7 = нет", state)
    expect("411-прежде: предикат 400 «да/нет» жив",
           "НАШЛА" in answer, answer[:100])
    fresh = repl_turn("скажи чётное ли число: 4", state)
    expect("411-прежде: применение «4» -> «да»",
           fresh.strip() == "да", fresh[:40])


def run_all() -> None:
    """Все проверки этапов 410–411 (машина ярусов зовёт без выхода)."""
    check_question_teaches()
    check_question_asks()
    check_narrations()
    check_old_heads()
    check_brick_parity()
    check_letters_teach()
    check_units_teach()
    check_predicate_old()
