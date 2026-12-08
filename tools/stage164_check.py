# -*- coding: utf-8 -*-
"""Проверки этапа 164 (ветвление в синтезе: выбор ветви по суждению).

Зонт уровня 9 «Глобальных планов», разрыв 4 критического разбора
(docs/Критический разбор.md): этап 162 дал предикаты — кирпичи-
СУЖДЕНИЯ («кот кот» -> «да»), но композиции могли только ПРОПУСКАТЬ
суждение сквозь себя (строку «да» дальше переворачивать) — ВЫБРАТЬ
ветвь по суждению не могла ни одна: линейный конвейер str -> str
не умеет «если равны — так, иначе — иначе». Живая проба до этапа
(показана прогоном в начале сессии этапа): «преобразуй пары: кот кот
= КОТ КОТ, кот пес = сеп ток» — честный отказ (линейной программы
нет, ветвления не существовало вовсе). Этап 164 добавляет ДЕРЕВО
ВЫБОРА «(условие, ветвь-да, ветвь-нет)» — программа получает ПОТОК
УПРАВЛЕНИЯ: предикат судит вход, выбранная ветвь исполняется.

Что важно для цели (docs/Цель AGI.md, требование 9 — всемогущество):
ветвление — суть программирования (условие + две дороги). До этапа
синтез писал только линейные цепочки; теперь класс задач «разные
преобразования по суждению» выражим программой и находится поиском.
Для петли R20: дерево — строительный материал следующих поисков
(бутстрап: найденный предикат — условие новых деревьев, найденное
дерево — кирпич следующих программ).

Правки этапа: agi/core/synbranch.py — НОВЫЙ модуль (apply/search/
flatten_tree/describe/tuplify; распознавание предикатов по
ПОВЕДЕНИЮ на пробах — не списком имён), agi/core/synthesis.py
(_apply/flatten понимают деревья, reply зовёт synbranch.search после
линейного), agi/core/synmake.py (шаблон модуля: PROGRAM — литерал
дерева, _run рекурсивно исполняет выбор; находка честности: дефис
в предмете выкидывался фильтром isalnum — ask чистит знаки, как
normalize синтеза), agi/core/synregistry.py (tuplify после JSON,
валидация имён рекурсивна), identity 0.157.0.

Генерационная честность: та же просьба словарём ДО этапа —
линейный поиск synthesis.search честно возвращает None (доказано
проверкой), ветвления не было. Прошлая версия не решала эту задачу
ВОВСЕ; текущая решает поиском.

Что проверяется:

1. ПОИСК: дерево находится (разные преобразования по суждению);
   вложенность до двух уровней (сторона, не собравшаяся линейно,
   ищется деревом глубже — «гроза гром» в собственную ветвь);
2. ПРИМЕНЕНИЕ: свежие входы судятся по обеим ветвям; смешанная
   программа (дерево внутри линейной стороны) исполняется;
3. ЧЕСТНОСТЬ: третий пример ломает ложное условие («одинаковые
   первые» при «кот крот = …») — поиск поднимается на вложенный
   уровень; сторона без примеров — предикат пропускается;
4. ЖИВОЙ ОБОРОТ: учение живьём через repl.turn, свежие входы,
   «уже есть» при повторной учёбе;
5. ГЕНЕРАЦИОННАЯ ЧЕСТНОСТЬ: линейный поиск (словарь прошлой
   версии = врождённые кирпичи) — честный None;
6. БУТСТРАП: найденное дерево — кирпич нового поиска (vocabulary
   разворачивает его в словарь), предикат-находка — условие;
7. ПЕРЕЗАПУСК: дерево переживает перезапуск (реестр: JSON-списки,
   tuplify возвращает кортежи, восстановление собирает чертёж);
8. ЖИВАЯ ПРОГРАММА: двойной клик — ветвление в живом диалоге.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
from pathlib import Path

from checklib import expect, repl_turn


def check_search() -> None:
    """Поиск: дерево выбора находится, стороны — линейные программы."""
    from agi.core import synbranch
    from agi.core.synbricks import BRICKS

    program = synbranch.search(
        [("кот кот", "КОТ КОТ"), ("кот пес", "сеп ток")], BRICKS)
    ok = program is not None and synbranch.is_branching(program)
    expect("ветвление 164: дерево найдено", ok, str(program))
    expect("ветвление 164: описание честно",
           program is not None and "если" in synbranch.describe(program)
           and "иначе" in synbranch.describe(program),
           synbranch.describe(program) if program else "нет программы")
    both = program is not None and all(
        synbranch.apply(program, given) == expected
        for given, expected in [("кот кот", "КОТ КОТ"),
                                ("кот пес", "сеп ток")])
    expect("ветвление 164: примеры сходятся", both, str(program))
    fresh = program is not None and \
        synbranch.apply(program, "гроза гроза") == "ГРОЗА ГРОЗА" and \
        synbranch.apply(program, "зима лето") == "отел амиз"
    expect("ветвление 164: свежие входы по обеим ветвям", fresh,
           "равные — заглавными, разные — переворот")


def check_nested() -> None:
    """Вложенность: третий пример поднимает поиск на второй уровень."""
    from agi.core import synbranch
    from agi.core.synbricks import BRICKS

    # «гроза гром» — одинаковые ПЕРВЫЕ (как «кот кот»), но ответ
    # переворот: ложное условие «одинаковые первые» ломается,
    # поиск вкладывает второй уровень (одинаковые последние).
    program = synbranch.search(
        [("кот кот", "КОТ КОТ"), ("кот пес", "сеп ток"),
         ("гроза гром", "морг азорг")], BRICKS)
    ok = program is not None and any(
        synbranch.is_branching(side)
        for side in program) if program else False
    expect("ветвление 164: вложенное дерево найдено", ok,
           synbranch.describe(program) if program else "нет")
    if program is not None:
        checks = [("кот кот", "КОТ КОТ"), ("кот пес", "сеп ток"),
                  ("гроза гром", "морг азорг"), ("зима лето", "отел амиз")]
        ok = all(synbranch.apply(program, given) == expected
                 for given, expected in checks)
        expect("ветвление 164: вложенное дерево сходится", ok,
               synbranch.describe(program))


def check_predicates_by_behavior() -> None:
    """Предикат узнаётся по ПОВЕДЕНИЮ (проба), не списком имён."""
    from agi.core import synbranch
    from agi.core.synbricks import BRICKS

    found = synbranch.predicates(BRICKS)
    ok = ("равные слова" in found and "одинаковые первые" in found
          and "одинаковые последние" in found)
    expect("ветвление 164: врождённые предикаты найдены пробами", ok,
           str(found))
    # Не-предикат (длина отвечает числом) — не условие.
    expect("ветвление 164: длина — не предикат",
           "длина" not in found, str(found))


def check_mixed() -> None:
    """Смешанная программа: дерево внутри линейной стороны."""
    from agi.core import synbranch
    from agi.core.synbricks import BRICKS

    tree = (("равные слова",), ("заглавными",), ("переворот",))
    mixed = ("заглавными", tree, "переворот")
    # «кот кот» -> заглавными КОТ КОТ -> дерево: равные — заглавными
    # (уже заглавные) -> переворот: ТОК ТОК
    got = synbranch.apply(mixed, "кот кот", BRICKS)
    expect("ветвление 164: смешанная программа исполняется",
           got == "ТОК ТОК", str(got))


def check_live_learning() -> None:
    """Живой оборот: учение живьём, свежие входы, «уже есть»."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    first = repl_turn("преобразуй пары: кот кот = КОТ КОТ, "
                      "кот пес = сеп ток", state)
    expect("ветвление 164: живое учение нашло дерево",
           "НАШЛА её сама поиском" in first and "если" in first,
           first.splitlines()[0])
    equal = repl_turn("преобразуй пары: гроза гроза", state)
    expect("ветвление 164: свежий вход — ветвь «да»",
           equal.strip() == "ГРОЗА ГРОЗА", equal)
    other = repl_turn("преобразуй пары: зима лето", state)
    expect("ветвление 164: свежий вход — ветвь «нет»",
           other.strip() == "отел амиз", other)
    again = repl_turn("преобразуй пары: а а = А А, б в = в б", state)
    expect("ветвление 164: повторная учёба — «уже есть»",
           "уже есть" in again, again.splitlines()[0])


def check_generational() -> None:
    """Генерационная честность: линейный поиск — честный None."""
    from agi.core import synthesis
    from agi.core.synbricks import BRICKS

    examples = [("кот кот", "КОТ КОТ"), ("кот пес", "сеп ток")]
    expect("генерация 164: линейный поиск — None",
           synthesis.search(examples, BRICKS) is None,
           "прошлая версия (линейный поиск) эту задачу не решала")
    # Прошлая версия не имела synbranch вовсе — модуль этапа.
    from agi.core import synbranch

    expect("генерация 164: ветвление находит",
           synbranch.search(examples, BRICKS) is not None,
           "текущая версия решает задачу поиском")


def check_bootstrap() -> None:
    """Бутстрап: найденное дерево — кирпич нового поиска."""
    from agi.core import synbranch, synthesis
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("преобразуй пары: кот кот = КОТ КОТ, кот пес = сеп ток",
              state)
    vocab = synthesis.vocabulary(state)
    expect("бутстрап 164: дерево в словаре поиска",
           "преобразуй пары" in vocab, str(sorted(
               name for name in vocab if name not in
               synthesis.BRICKS))[:120])
    # Найденное дерево применяется как кирпич: fresh-вход через
    # словарь даёт тот же ответ, что живая способность (у записи
    # словаря [0] — функция над строкой: program — кортеж ИМЁН,
    # а не функций).
    program = ("преобразуй пары",)
    got = synthesis._apply(program, "гроза гроза", vocab)
    expect("бутстрап 164: найденное дерево — кирпич", got == "ГРОЗА ГРОЗА",
           str(got))
    # Развёртка: flatten дерева через словарь — та же программа.
    flat = synthesis.flatten(("преобразуй пары",), vocab)
    expect("бутстрап 164: развёртка дерева жива",
           flat is not None and synbranch.is_branching(flat), str(flat))


def check_restart() -> None:
    """Перезапуск: дерево переживает рестарт (реестр + tuplify)."""
    from agi.core.state import AppState

    root = Path(tempfile.mkdtemp(prefix="agi_stage164_"))
    saved = os.environ.get("AGI_DATA")
    try:
        os.environ["AGI_DATA"] = str(root)
        first = AppState(ram=False)
        repl_turn("преобразуй пары: кот кот = КОТ КОТ, "
                  "кот пес = сеп ток", first)
        data = json.loads((root / "synthesis.json").read_text(
            encoding="utf-8"))
        program = data["преобразуй пары"]["program"]
        expect("перезапуск 164: реестр хранит дерево списками",
               isinstance(program, list) and isinstance(program[0], list),
               str(program)[:120])
        second = AppState(ram=False)
        answer = repl_turn("преобразуй пары: гром гром", second)
        expect("перезапуск 164: дерево пережило перезапуск",
               answer.strip() == "ГРОМ ГРОМ", answer)
        other = repl_turn("преобразуй пары: зима лето", second)
        expect("перезапуск 164: обе ветви живы после рестарта",
               other.strip() == "отел амиз", other)
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def check_limits() -> None:
    """Потолки: предикатов не больше MAX_PREDICATES, глубина — 2."""
    from agi.core import synbranch
    from agi.core.synbricks import BRICKS

    expect("потолки 164: предикатов не больше потолка",
           len(synbranch.predicates(BRICKS)) <= synbranch.MAX_PREDICATES,
           str(synbranch.predicates(BRICKS)))
    expect("потолки 164: глубина дерева — 2 уровня",
           synbranch.MAX_DEPTH_LEVELS == 2, "честный потолок")


def check_speed() -> None:
    """Скорость: поиск дерева на среднем ПК — мгновенен."""
    from agi.core import synbranch
    from agi.core.synbricks import BRICKS

    examples = [("кот кот", "КОТ КОТ"), ("кот пес", "сеп ток"),
                ("гроза гром", "морг азорг"), ("море суха", "ахус ером")]
    start = time.monotonic()
    program = synbranch.search(examples, BRICKS)
    spent = time.monotonic() - start
    expect("скорость 164: дерево ищется мгновенно",
           program is not None and spent < 1.0,
           "{:.3f} с".format(spent))


def check_e2e() -> None:
    """Живая программа: ветвление в диалоге двойного клика."""
    from checklib import run_program

    folder = tempfile.mkdtemp(prefix="agi_stage164_e2e_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "преобразуй пары: кот кот = КОТ КОТ, кот пес = сеп ток\n"
            "преобразуй пары: гроза гроза\n"
            "преобразуй пары: зима лето\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: ветвь «да» в живом диалоге",
               "ГРОЗА ГРОЗА" in live.stdout, live.stdout[-400:])
        expect("сквозная: ветвь «нет» в живом диалоге",
               "отел амиз" in live.stdout, live.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 164 — одной строкой для tools/selfcheck.py."""
    check_search()
    check_nested()
    check_predicates_by_behavior()
    check_mixed()
    check_live_learning()
    check_generational()
    check_bootstrap()
    check_restart()
    check_limits()
    check_speed()
    check_e2e()
