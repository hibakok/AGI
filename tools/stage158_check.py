# -*- coding: utf-8 -*-
"""Проверки этапа 158 (бутстрап синтеза: найденное — кирпич нового поиска).

Первый КОМПАУНДИНГ-эффект способностей: способность, найденная
поиском из примеров, сама становится КИРПИЧЕМ нового поиска
(synthesis.vocabulary): «прочитай шиворот» (найдена из «мир = РИМ,
соль = ЬЛОС» — заглавными → переворот) входит в словарь поиска,
и «прочитай последнюю букву шиворота: молоко = М, барабан = Р»
находит программу «прочитай шиворот → без повторов → последний» —
два шага с собственным найденным кирпичом против четырёх
врождённых (недосягаемых потолком поиска). До этапа найденное было
тупиком: способностью можно ПОЛЬЗОВАТЬСЯ, но нельзя СТРОИТЬ из неё
новое. Теперь каждое найденное умение расширяет словарь следующих
поисков — микрозародыш петли R20 (каждое самоулучшение расширяет
возможности следующего).

Генерационная честность: та же просьба базовым словарём (как искала
прошлая версия) — честный None; проверка зовёт search без словаря
и показывает: найденная программа ДОСТИЖИМА ТОЛЬКО бутстрапом.

Правки этапа: agi/core/synthesis.py — vocabulary (словарь поиска:
врождённые + найденные, имя врождённого главнее, программа
развёрнутая), flatten (найденный кирпень → врождённые имена),
reply ищет расширенным словарём и пишет в реестр развёрнутую
программу; agi/core/sandbox.py — program_of (программа
синтезированного кирпичика); agi/core/sandboxload.py — загрузчик
(гигиена лимита строк); agi/core/synmake.py — сборка чертежа
(гигиена лимита строк); identity — 0.151.0.

Что проверяется:

1. СЛОВАРЬ: свежая встреча — только врождённые; после научения —
   найденная способность в словаре с развёрнутой программой;
   имя врождённого кирпича не подменяется;
2. FLATTEN: найденный кирпень разворачивается врождёнными именами;
   незнакомое имя — None;
3. БУТСТРАП ЖИВОЙ ОБОРОТ: учение «шиворота», затем композиция
   из него находится поиском, вычисляет свежий вход; прошлая
   версия на ту же пару реплик отвечала отказом (базовый поиск —
   честный None — проверяется тем же кодом);
4. ДВА НАЙДЕННЫХ: программа из ДВУХ найденных кирпичей (глубина
   4 врождённых — два шага найденных);
5. ПЕРЕЗАПУСК: реестр хранит развёрнутые программы (самодостаточность
   записи — работает без других записей), обе способности живы
   новой встречей, словарь поиска переживает рестарт;
6. ИЗОЛЯЦИЯ: чужая встреча (другое состояние) чужих найденных
   не видит;
7. ЖИВАЯ ПРОГРАММА: двойной клик — бутстрап в живом диалоге.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from checklib import expect, isolated_data_dir, repl_turn, run_program


def teach_shivot(state) -> str:
    """Учит «прочитай шиворот» в состоянии; возвращает ответ."""
    return repl_turn("прочитай шиворот: мир = РИМ, соль = ЬЛОС", state)


def check_vocabulary() -> None:
    """Словарь поиска: врождённые + найденные, развёрнутая программа."""
    from agi.core import synthesis
    from agi.core.state import AppState

    state = AppState(ram=True)
    fresh = synthesis.vocabulary(state)
    expect("бутстрап 158: свежая встреча — только врождённые",
           len(fresh) == len(synthesis.BRICKS), str(len(fresh)))
    teach_shivot(state)
    vocab = synthesis.vocabulary(state)
    ok = "прочитай шиворот" in vocab and len(vocab) == len(fresh) + 1
    expect("бутстрап 158: найденная способность в словаре", ok,
           str(len(vocab)))
    brick = vocab.get("прочитай шиворот")
    expect("бутстрап 158: программа найденного кирпича развёрнута",
           brick is not None and brick[1] == ("заглавными", "переворот"),
           str(brick[1]) if brick else "нет")
    expect("бутстрап 158: найденный кирпич работает",
           brick is not None and brick[0]("мир") == "РИМ",
           brick[0]("мир") if brick else "нет")
    # Имя врождённого кирпича не подменяется найденным.
    expect("бутстрап 158: врождённые имена на месте",
           vocab["длина"][1] == ("длина",) and
           vocab["длина"][0]("мир") == "3", "примитив главнее")


def check_flatten() -> None:
    """Разворачивание: найденный кирпень -> врождённые имена."""
    from agi.core import synthesis
    from agi.core.state import AppState

    state = AppState(ram=True)
    teach_shivot(state)
    vocab = synthesis.vocabulary(state)
    flat = synthesis.flatten(
        ("прочитай шиворот", "без повторов", "последний"), vocab)
    expect("бутстрап 158: flatten разворачивает найденный кирпень",
           flat == ("заглавными", "переворот", "без повторов", "последний"),
           str(flat))
    expect("бутстрап 158: врожденная программа — сама себя",
           synthesis.flatten(("длина", "переворот"), vocab) ==
           ("длина", "переворот"), "без изменений")
    expect("бутстрап 158: незнакомое имя — None",
           synthesis.flatten(("незнакомый кирпень",), vocab) is None,
           "честный отказ сборки")


def check_bootstrap_live() -> None:
    """Бутстрап живым оборотом: композиция из найденного найдена."""
    from agi.core import synthesis
    from agi.core.state import AppState

    state = AppState(ram=True)
    taught = teach_shivot(state)
    expect("бутстрап 158: «шиворот» найдена",
           "НАШЛА её сама поиском" in taught, taught[:80])
    answer = repl_turn(
        "прочитай последнюю букву шиворота: молоко = М, барабан = Р",
        state)
    ok = "НАШЛА её сама поиском" in answer
    ok = ok and "прочитай шиворот → без повторов → последний" in answer
    expect("бутстрап 158: программа найдена СВОИМ кирпичом", ok,
           answer[:120])
    expect("бутстрап 158: бутстрап-программа вычисляет",
           repl_turn("прочитай последнюю букву шиворота: гроза",
                     state).strip() == "Г")
    # ГЕНЕРАЦИОННАЯ ЧЕСТНОСТЬ: та же просьба базовым словарём —
    # честный None (так искала прошлая версия: глубина 4 недосягаема).
    base = synthesis.search([("молоко", "М"), ("барабан", "Р")])
    expect("бутстрап 158: без найденного — честный None",
           base is None, str(base))
    again = repl_turn(
        "прочитай последнюю букву шиворота: молоко = М, барабан = Р",
        state)
    expect("бутстрап 158: повторная учёба — «уже есть»",
           "уже есть" in again, again[:80])


def check_two_learned() -> None:
    """Программа из ДВУХ найденных кирпичей: 4 врождённых — 2 шага.

    Второй выученный кирпень — «прочитай последний без повторов»
    («молоко = к, барабан = н»: без повторов → последний). Затем
    «прочитай последний шиворота без повторов» (молоко = М,
    барабан = Р) требует по врождённым ГЛУБИНУ 4 (заглавными,
    переворот, без повторов, последний — недосягаемо), а по двум
    найденным — два шага: «прочитай шиворот → прочитай последний
    без повторов».
    """
    from agi.core import synthesis
    from agi.core.state import AppState

    state = AppState(ram=True)
    teach_shivot(state)
    second = repl_turn(
        "прочитай последний без повторов: молоко = к, барабан = н",
        state)
    ok = "НАШЛА её сама поиском" in second and \
        "без повторов → последний" in second
    expect("бутстрап 158: второй найденный кирпич выучен", ok,
           second[:100])
    # ЭТАП 400 (прецедент 398): различитель «ёж = Ё» — новые кирпичи
    # этапа 400 открыли семьи вырожденную подгонку «замени Б на Р»
    # на двух примерах (замер: fit с «ёж = Ё» — None, правда жива).
    # РЕДАКЦИЯ СЕССИИ 399–400 (рана данных, найдена прогоном):
    # прежний различитель «ёж = Е» был ОШИБКОЙ ДАННЫХ — заглавными
    # честно даёт «Ё» (ЁЖ), а не «Е»; правдивая буква ё в верхнем
    # регистре — Ё.
    answer = repl_turn(
        "прочитай последний шиворота без повторов: молоко = М, "
        "барабан = Р, ёж = Ё", state)
    ok = "НАШЛА её сама поиском" in answer
    ok = ok and "прочитай шиворот → прочитай последний без повторов" \
        in answer
    expect("бутстрап 158: программа из ДВУХ найденных кирпичей", ok,
           answer[:140])
    expect("бутстрап 158: программа двух найденных вычисляет",
           repl_turn("прочитай последний шиворота без повторов: гроза",
                     state).strip() == "Г")
    # Базовым словарём — честный None (глубина 4 недосягаема).
    base = synthesis.search([("молоко", "М"), ("барабан", "Р")])
    expect("бутстрап 158: два найденных — вне досягаемости базы",
           base is None, str(base))


def check_restart() -> None:
    """Перезапуск: развёрнутые записи реестра самодостаточны."""
    from agi.core import synthesis
    from agi.core.state import AppState

    root = Path(tempfile.mkdtemp(prefix="agi_stage158_"))
    saved = os.environ.get("AGI_DATA")
    try:
        os.environ["AGI_DATA"] = str(root)
        first = AppState(ram=False)
        teach_shivot(first)
        repl_turn("прочитай последнюю букву шиворота: молоко = М, "
                  "барабан = Р", first)
        # Реестр хранит только врождённые имена (самодостаточность).
        data = json.loads((root / "synthesis.json").read_text(
            encoding="utf-8"))
        ok = all(name in synthesis.BRICKS
                 for row in data.values() for name in row["program"])
        expect("бутстрап 158: реестр развёрнут (врождённые имена)", ok,
               str({k: v["program"] for k, v in data.items()}))
        second = AppState(ram=False)
        answer = repl_turn(
            "прочитай последнюю букву шиворота: гроза", second)
        expect("бутстрап 158: бутстрап-способность пережила перезапуск",
               answer.strip() == "Г", answer)
        vocab = synthesis.vocabulary(second)
        expect("бутстрап 158: словарь поиска пережил перезапуск",
               "прочитай шиворот" in vocab, str(len(vocab)))
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        import shutil

        shutil.rmtree(root, ignore_errors=True)


def check_isolation() -> None:
    """Изоляция: чужая встреча чужих найденных не видит."""
    from agi.core import synthesis
    from agi.core.state import AppState

    mine = AppState(ram=True)
    teach_shivot(mine)
    other = AppState(ram=True)
    expect("бутстрап 158: чужая встреча — без чужих найденных",
           "прочитай шиворот" not in synthesis.vocabulary(other),
           "каждой встрече — свой опыт")


def check_live_program() -> None:
    """Живая программа: бутстрап двойным кликом."""
    from agi.core import identity

    data = isolated_data_dir()
    try:
        run = run_program(
            "прочитай шиворот: мир = РИМ, соль = ЬЛОС\n"
            "прочитай последнюю букву шиворота: молоко = М, барабан = Р\n"
            "прочитай последнюю букву шиворота: гроза\n"
            "выход\n")
        out = run.stdout
        ok = "НАШЛА её сама поиском" in out
        ok = ok and "прочитай шиворот → без повторов → последний" in out
        ok = ok and identity.VERSION in out
        expect("бутстрап 158: живая программа двойным кликом", ok,
               "бутстрап в живом диалоге, версия {}".format(
                   identity.VERSION))
    finally:
        import shutil

        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 158 одним вызовом (для selfcheck)."""
    check_vocabulary()
    check_flatten()
    check_bootstrap_live()
    check_two_learned()
    check_restart()
    check_isolation()
    check_live_program()
