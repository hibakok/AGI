# -*- coding: utf-8 -*-
"""Проверки этапа 157 (словарь кирпичей синтеза вырос: числа, списки, сравнения).

Зонт уровня 9 «Глобальных планов», разрыв 4 критического разбора
(«словарь кирпичей мал»): кирпичи синтеза жили в synthesis.py восемью
строковыми операциями — теперь они ДАННЫЕ в своём модуле synbricks.py
и выросли до трёх семейств: строки, числа (длина, сумма цифр, номер
буквы), списки и сравнения (слова по алфавиту, гласные, согласные,
большее, меньшее). «посчитай цифры: 12 = 3, 45 = 9» раньше было
непосильно — теперь программа «сумма цифр» находится поиском.

Генерационная честность (находка проверки прошлого кода): прошлая
версия на некоторых примерах находила ЛОЖНЫЕ программы — сходились
на примерах, но обобщались неверно («посчитай гласные: мир = 1, соль
= 1» находила «длина → длина»: длина(3)=«1», длина(4)=«1»; «напиши
большее: 3 5 = 5» — «последний», последняя ЦИФРА строки). Новые
кирпичи дают настоящую программу раньше ложной — проверка гоняет
свежий вход, где ложная программа ошибается, а настоящая верна.

Правки этапа: agi/core/synbricks.py — новый модуль (15 кирпичей,
один кирпень — одна строка данных); agi/core/synthesis.py — BRICKS
переэкспортируется из synbricks, потолок MAX_PROGRAMS 400 → 20000
(уровень 3 из выросшего словаря перебирается целиком), очередь
перебора deque (pop(0) списка был квадратом), поиск смотрит первые
SEARCH_EXAMPLES примеров, reply честно сверяет ВСЕ примеры; identity
— 0.150.0 (этап) / 0.151.0 (сессия с этапом 158).

Что проверяется:

1. КИРПИЧИ: паритет кода и живых функций всех 15 кирпичей (пробы
   с цифрами, буквами, пробелами); новое семейство применимо
   по-честному (без цифр/букв — None);
2. ПОИСК: новые программы находятся (сумма цифр, гласные → длина,
   большее, номер буквы, слова по алфавиту, меньшее, согласные);
   настоящая программа главнее ложной — свежий вход обобщается верно;
3. ЖИВОЙ ОБОРОТ: учение примерами без команд, вычисление свежего
   входа, повторная учёба — «уже есть»;
4. ЧЕСТНОСТЬ: непосильное — отказ со словарём; программа обязана
   воспроизвести ВСЕ примеры (поиск смотрит потолок — финальная
   сверка в reply ловит недосмотр: 8 примеров сходятся, девятый
   ломает — честный отказ, не принятая выдумка);
5. БЫСТРОТА: полный уровень 3 (никогда не найдётся) — мгновенно,
   честное число в ответе проверки;
6. ПЕРЕЗАПУСК: реестр переживает перезапуск с новым семейством;
7. ЖИВАЯ ПРОГРАММА: двойной клик — новые кирпичи в живом диалоге.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path

from checklib import expect, isolated_data_dir, repl_turn, run_program


def check_bricks() -> None:
    """Кирпичи: паритет кода и функций, честная неприменимость."""
    from agi.core import synbricks

    # Паритет: код каждого кирпича, исполненный отдельно, совпадает
    # с живой функцией на всех пробах (расхождение = красные проверки
    # песочницы — правило этапа 156).
    ok = True
    for name, (fn, code) in sorted(synbricks.BRICKS.items()):
        compiled = eval(compile(code, "<кирпич>", "eval"))
        for probe in ("ааб", "ммии", "мир", "МИР", "aab", "", "ззж",
                      "12", "45", "3 5", "а", "я", "зоя аня", "гроза",
                      "молоко", "1 2 3"):
            if fn(probe) != compiled(probe):
                ok = False
    expect("синтез 157: паритет 15 кирпичей", ok,
           "код и живые функции совпадают на всех пробах")
    # Новое семейство честно неприменимо (None — не выдумка).
    from agi.core.synbricks import (
        _cons_brick, _digitsum_brick, _letterindex_brick, _max_brick)
    expect("синтез 157: сумма цифр без цифр — None",
           _digitsum_brick("мир") is None, "честная неприменимость")
    expect("синтез 157: номер не-буквы — None",
           _letterindex_brick("12") is None, "честная неприменимость")
    expect("синтез 157: большее без чисел — None",
           _max_brick("кот боб") is None, "честная неприменимость")
    expect("синтез 157: согласные без согласных — None",
           _cons_brick("ау") is None, "честная неприменимость")


def check_search() -> None:
    """Поиск: новые программы; настоящая главнее ложной."""
    from agi.core import synthesis

    # Новые программы находятся поиском (по одному семейству).
    found = synthesis.search([("12", "3"), ("45", "9")])
    expect("синтез 157: поиск находит «сумму цифр»",
           found == ("сумма цифр",), str(found))
    found = synthesis.search([("мир", "1"), ("соль", "1")])
    expect("синтез 157: поиск находит «гласные → длина»",
           found == ("гласные", "длина"), str(found))
    found = synthesis.search([("3 5", "5"), ("2 9", "9")])
    expect("синтез 157: поиск находит «большее»",
           found == ("большее",), str(found))
    found = synthesis.search([("а", "1"), ("я", "33")])
    expect("синтез 157: поиск находит «номер буквы»",
           found == ("номер буквы",), str(found))
    found = synthesis.search([("зоя аня", "аня зоя"), ("кот боб", "боб кот")])
    expect("синтез 157: поиск находит «слова по алфавиту»",
           found == ("слова по алфавиту",), str(found))
    found = synthesis.search([("3 5", "3"), ("2 9", "2")])
    expect("синтез 157: поиск находит «меньшее»",
           found == ("меньшее",), str(found))
    found = synthesis.search([("мир", "2"), ("гроза", "3")])
    expect("синтез 157: поиск находит «согласные → длина»",
           found == ("согласные", "длина"), str(found))
    # Непосильное — честный None (как раньше).
    expect("синтез 157: непосильное — None",
           synthesis.search([("мир", "7"), ("соль", "9")]) is None,
           "ложной программы поиск не принимает")


def check_true_beats_false() -> None:
    """Настоящая программа главнее ложной: свежий вход обобщается.

    Прошлая версия (0.149.0) на «напиши большее: 3 5 = 5, 2 9 = 9»
    находила «последний» (последняя ЦИФРА строки) — примеры сходились,
    но «напиши большее: 9 12» отвечала бы «2». Настоящая программа
    «большее» обобщается верно — проверка живым оборотом.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    answer = repl_turn("напиши большее: 3 5 = 5, 2 9 = 9", state)
    ok = "НАШЛА её сама поиском" in answer and "большее" in answer
    expect("синтез 157: «большее» найдена живьём", ok, answer[:100])
    fresh = repl_turn("напиши большее: 9 12", state)
    expect("синтез 157: настоящая программа обобщается",
           fresh.strip() == "12", fresh)


def check_live_turn() -> None:
    """Живой оборот: учение, вычисление, «уже есть»."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    answer = repl_turn("посчитай цифры: 12 = 3, 45 = 9", state)
    ok = "НАШЛА её сама поиском" in answer and "сумма цифр" in answer
    expect("синтез 157: «сумма цифр» найдена живьём", ok, answer[:100])
    expect("синтез 157: свежий вход вычислен",
           repl_turn("посчитай цифры: 78", state).strip() == "15")
    again = repl_turn("посчитай цифры: 12 = 3, 45 = 9", state)
    expect("синтез 157: повторная учёба — «уже есть»",
           "уже есть" in again, again[:80])
    vowels = repl_turn("посчитай гласные: гроза = 2, мир = 1", state)
    ok = "гласные → длина" in vowels
    expect("синтез 157: «гласные → длина» найдена живьём", ok,
           vowels[:100])
    expect("синтез 157: гласные свежего входа",
           repl_turn("посчитай гласные: молоко", state).strip() == "3")


def check_honesty() -> None:
    """Честность: финальная сверка ВСЕХ примеров ловит недосмотр.

    Поиск смотрит первые SEARCH_EXAMPLES примеров (потолок перебора);
    программа, сошедшаяся на потолке, обязана воспроизвести и хвост —
    иначе честный отказ, а не принятая выдумка.
    """
    from agi.core import synthesis
    from agi.core.state import AppState

    # Восемь примеров сходятся на «длине», девятый ломает: программа
    # обязана воспроизводить ВСЕ примеры — отказ.
    state = AppState(ram=True)
    phrase = ("посчитай цифры: 12 = 2, 34 = 2, 56 = 2, 78 = 2, "
               "90 = 2, 111 = 3, 2222 = 4, 33 = 2, мир = 7")
    answer = repl_turn(phrase, state)
    ok = "перебрала композиции" in answer and "не-умения" in answer
    expect("синтез 157: недосмотр хвоста — честный отказ", ok,
           answer[:120])
    # Потолок примеров — честное число, не выдумка.
    expect("синтез 157: потолок примеров назван",
           synthesis.SEARCH_EXAMPLES == 8,
           "поиск смотрит {}".format(synthesis.SEARCH_EXAMPLES))


def check_speed() -> None:
    """Быстрота: полный уровень 3 без совпадений — мгновенно."""
    from agi.core import synthesis

    start = time.perf_counter()
    found = synthesis.search([("молоко", "7"), ("барабан", "9")])
    spent = time.perf_counter() - start
    expect("синтез 157: полный уровень 3 — честное число",
           found is None and spent < 1.0,
           "{:.0f} мс на полный перебор 15 кирпичей".format(
               spent * 1000))


def check_restart() -> None:
    """Перезапуск: реестр переживает встречу с новым семейством."""
    from agi.core.state import AppState

    root = Path(tempfile.mkdtemp(prefix="agi_stage157_"))
    saved = os.environ.get("AGI_DATA")
    try:
        os.environ["AGI_DATA"] = str(root)
        first = AppState(ram=False)
        repl_turn("посчитай цифры: 12 = 3, 45 = 9", first)
        expect("синтез 157: реестр написан",
               (root / "synthesis.json").exists(), "data/synthesis.json")
        second = AppState(ram=False)
        answer = repl_turn("посчитай цифры: 909", second)
        expect("синтез 157: «сумма цифр» пережила перезапуск",
               answer.strip() == "18", answer)
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        import shutil

        shutil.rmtree(root, ignore_errors=True)


def check_live_program() -> None:
    """Живая программа: новые кирпичи двойным кликом."""
    from agi.core import identity

    data = isolated_data_dir()
    try:
        run = run_program(
            "посчитай цифры: 12 = 3, 45 = 9\n"
            "посчитай цифры: 909\n"
            "напиши большее: 3 5 = 5, 2 9 = 9\n"
            "напиши большее: 9 12\n"
            "выход\n")
        out = run.stdout
        ok = "НАШЛА её сама поиском" in out and "сумма цифр" in out
        ok = ok and "18" in out and "12" in out
        ok = ok and identity.VERSION in out
        expect("синтез 157: живая программа двойным кликом", ok,
               "числа и сравнения в живом диалоге, версия {}".format(
                   identity.VERSION))
    finally:
        import shutil

        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 157 одним вызовом (для selfcheck)."""
    check_bricks()
    check_search()
    check_true_beats_false()
    check_live_turn()
    check_honesty()
    check_speed()
    check_restart()
    check_live_program()
