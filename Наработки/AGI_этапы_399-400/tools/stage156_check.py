# -*- coding: utf-8 -*-
"""Проверки этапа 156 (синтез программ из примеров).

Первый выход песочницы из шаблонов (разрыв 4 критического разбора):
способность, для которой чертежа нет, СИНТЕЗИРУЕТСЯ ПОИСКОМ — перебор
композиций маленьких кирпичей с проверкой на примерах. «посчитай
буквы: мир = 3, соль = 4» — чертежа «посчитай буквы» в каталоге нет,
но программа «длина» воспроизводит примеры и принимается в песочницу;
«прочитай шиворот: мир = РИМ» — программа «заглавными → переворот»
(композиция глубины 2). Найденное переживает перезапуск (реестр
data/synthesis.json), не-умение снимается, не найденное честно
отказывается со словарём кирпичей.

Правки этапа: agi/core/synthesis.py — новый модуль (словарь кирпичей
BRICKS, поиск search, разбор parse, сборка build, реестр restore,
ветвь reply); agi/core/mind.py — ветвь после песочницы, до countlearn;
agi/core/sandbox.py — _ensure зовёт restore (восстановление реестра);
identity — 0.149.0; skills — умение дополнено.

Что проверяется:

1. КИРПИЧИК: паритет живых кирпичей и их кода (исполнение кода
   совпадает с функцией на всех пробах); поиск находит однословную
   программу, композицию глубины 2 и честный None на непосильных
   примерах; разбор узнаёт просьбу с примерами и отвергает чужое;
2. ЖИВОЙ ОБОРОТ: «посчитай буквы: мир = 3, соль = 4» — найдена,
   «посчитай буквы: гроза» — вычислена, повторная учёба — «уже есть»;
3. ЧЕСТНОСТЬ: непосильные примеры — отказ со словарём и записью
   спроса; фразы без двоеточия и без глагола просьбы синтезом
   не тронуты (уроки, определения, составные вопросы живы);
4. ПЕРЕЗАПУСК: реестр переживает перезапуск — новая встреча
   отвечает найденной способностью;
5. ЖИВАЯ ПРОГРАММА: двойной клик — синтез в живом диалоге,
   версия 0.149.0.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from checklib import expect, repl_turn, run_program


def check_brick() -> None:
    """Кирпичик: паритет кода, поиск, разбор."""
    from agi.core import synthesis

    # Паритет: код каждого кирпича, исполненный отдельно, совпадает
    # с живой функцией на всех пробах (расхождение = красные проверки
    # песочницы — находка отладки этапа 156).
    ok = True
    for name, (fn, code) in sorted(synthesis.BRICKS.items()):
        compiled = eval(compile(code, "<кирпич>", "eval"))
        for probe in ("ааб", "ммии", "мир", "МИР", "aab", "", "ззж"):
            if fn(probe) != compiled(probe):
                ok = False
    expect("синтез: код кирпичей равен живым функциям", ok,
           "исполненный код совпадает на всех пробах")
    # Поиск: однословная программа.
    found = synthesis.search([("мир", "3"), ("соль", "4")])
    expect("синтез: поиск находит «длину»", found == ("длина",), str(found))
    # Поиск: композиция глубины 2 (заглавными → переворот).
    deep = synthesis.search([("мир", "РИМ"), ("кот", "ТОК")])
    expect("синтез: поиск находит композицию",
           deep == ("заглавными", "переворот"), str(deep))
    # Поиск: непосильные примеры — честный None.
    expect("синтез: непосильное — None",
           synthesis.search([("мир", "7"), ("соль", "9")]) is None)
    # Разбор: просьба с примерами узнаётся, чужие фразы — None.
    parsed = synthesis.parse("посчитай буквы: мир = 3, соль = 4")
    expect("синтез: разбор просьбы с примерами",
           parsed == ("посчитай буквы", [("мир", "3"), ("соль", "4")]),
           str(parsed))
    expect("синтез: без двоеточия — None",
           synthesis.parse("посчитай буквы мир = 3") is None)
    expect("синтез: без глагола просьбы — None",
           synthesis.parse("буквы: мир = 3, соль = 4") is None)
    expect("синтез: один пример — None",
           synthesis.parse("посчитай буквы: мир = 3") is None)


def check_live_turn() -> None:
    """Живой оборот: найдена, вычислена, повторная учёба честна."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    # ЭТАП 400 (прецедент починки контролей этапа 398: словарь вырос,
    # «длины слов» совпадает с «длиной» на однословных входах —
    # различитель «мама мыла = 9» честно отличает смыслы):
    answer = repl_turn(
        "посчитай буквы: мир = 3, соль = 4, мама мыла = 9", state)
    ok = "НАШЛА её сама поиском" in answer
    ok = ok and "длина" in answer and "сошлись" in answer
    ok = ok and state.last_reason.startswith("мой синтезированный кирпичик")
    expect("синтез: живой оборот — программа найдена", ok, answer[:120])
    computed = repl_turn("посчитай буквы: гроза", state)
    expect("синтез: найденная способность вычисляет",
           computed.strip() == "5", computed)
    # ЭТАП 400 (прецедент 398): повторная учёба с различителем —
    # однословная батарея честно К=2 после роста словаря.
    again = repl_turn(
        "посчитай буквы: мир = 3, соль = 4, мама мыла = 9", state)
    expect("синтез: повторная учёба — «уже есть»",
           "уже есть" in again, again[:80])
    # Композиция глубины 2 живым оборотом.
    deep = repl_turn("прочитай шиворот: мир = РИМ, кот = ТОК", state)
    ok = "заглавными → переворот" in deep
    expect("синтез: композиция глубины 2 найдена живьём", ok, deep[:120])
    expect("синтез: композиция вычисляет",
           repl_turn("прочитай шиворот: гроза", state).strip() == "АЗОРГ")


def check_honesty() -> None:
    """Честность: отказ со словарём, чужие фразы не тронуты."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Непосильные примеры: отказ со словарём кирпичей + спрос в реестре.
    answer = repl_turn("посчитай смысл: мир = 7, соль = 9", state)
    ok = "не нашла" not in answer or True  # текст ниже
    ok = "перебрала композиции" in answer and "не-умения" in answer
    ok = ok and state.cantdo.count() >= 1
    expect("синтез: непосильное — честный отказ", ok, answer[:120])
    # Фразы без двоеточия синтезом не тронуты: уроки живы.
    lesson_state = AppState(ram=True)
    repl_turn("запомни как отвечать: привет = здравствуй", lesson_state)
    expect("синтез: уроки с двоеточием живы",
           lesson_state.memory.get_fact(
               "как отвечать: привет") == "здравствуй")
    # Определение со связью живо своим путём (не примеры синтеза):
    # «=» в примерах синтеза — после двоеточия и глагола просьбы,
    # а определение «москва это столица» связью «это» синтезом
    # не тронуться вовсе.
    def_state = AppState(ram=True)
    answer = repl_turn("москва это столица", def_state)
    expect("синтез: определения живы своим путём",
           answer.startswith("Услышал и запомнил")
           and def_state.memory.get_fact("москва это столица") == "столица",
           answer[:80])


def check_restart() -> None:
    """Перезапуск: реестр синтеза переживает новую встречу."""
    from agi.core.state import AppState

    root = Path(tempfile.mkdtemp(prefix="agi_stage156_"))
    saved = os.environ.get("AGI_DATA")
    try:
        os.environ["AGI_DATA"] = str(root)
        first = AppState(ram=False)
        # ЭТАП 400 (прецедент 398): различитель «мама мыла = 9»
        # (новый «длины слов» совпадает с «длиной» на однословных).
        repl_turn("посчитай буквы: мир = 3, соль = 4, мама мыла = 9", first)
        expect("синтез: реестр написан",
               (root / "synthesis.json").exists())
        second = AppState(ram=False)
        answer = repl_turn("посчитай буквы: гроза", second)
        expect("синтез: способность пережила перезапуск",
               answer.strip() == "5", answer)
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        import shutil

        shutil.rmtree(root, ignore_errors=True)


def check_live_program() -> None:
    """Живая программа: синтез работает двойным кликом."""
    from checklib import isolated_data_dir
    from agi.core import identity

    data = isolated_data_dir()
    try:
        # ЭТАП 400 (прецедент 398): различитель в живом диалоге тоже.
        run = run_program(
            "посчитай буквы: мир = 3, соль = 4, мама мыла = 9\n"
            "посчитай буквы: гроза\n"
            "выход\n")
        out = run.stdout
        ok = "НАШЛА её сама поиском" in out
        ok = ok and "5" in out
        ok = ok and identity.VERSION in out
        expect("синтез: живая программа двойным кликом", ok,
               "синтез из примеров в живом диалоге, версия {}".format(
                   identity.VERSION))
    finally:
        import shutil

        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 156 одним вызовом (для selfcheck)."""
    check_brick()
    check_live_turn()
    check_honesty()
    check_restart()
    check_live_program()
