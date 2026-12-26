# -*- coding: utf-8 -*-
"""Проверки этапа 435 (мета-поиск кузницы — якорь конца).

КОРЕННАЯ РАНА (замер ДО кода — tools/probe435_before.py, 15/15 сцен;
разведки сессии 233 — tools/diag435*.py): ночная смена (этап 432)
возвращает молчания глубоким поиском (глубина 5), но остаются
ДВЕ стены. ПРЕДЕЛ ГЛУБИНЫ: правда шестью шагами живых примитивов
(числа -> больше 2 -> чётные -> произведение -> к_строке ->
сумма_цифр) не выразима ни живому потолку (4), ни ночному (5).
СЛЕПОТА ЛУЧА НА ОБМАНЧИВОМ МАТЕРИАЛЕ: ответ «6» совпадает с
последней цифрой входа — сотни дешёвых состояний совпадают с ним
напрямую, честный путь (24 -> '6' за сумма_цифр) тонет: глубина
6–7 с лучом ×64 (7680) правду НЕ находит — ширина не лечит.

ЛЕЧЕНИЕ — agi/core/forge_meta.py (якорь конца): сверка и ранг
дырного поиска идут СКВОЗЬ якорный шаг (сумма_цифр, прибавить k,
умножить k) — честному пути даётся +100 за совпадение через якорь,
обманчивый флот прямых совпадений больше не топит его; программа
= префикс (до 3) + дыра (до 4) + якорь (1) — до 8 шагов. Зовётся
forge.try_subject ТОЛЬКО ночным бюджетом (живая дорога побитово
прежняя); гейты те же четыре (точность, свежая пара, тождество,
различитель), канон прежний.

Проверяется (живым оборотом repl_turn, файл-состояния
с перезапуском):

1. ГЛАВНОЕ: молчание шестишаговой правды переживает перезапуск,
   ночная смена монтирует её САМА — и способность отвечает на
   СВЕЖИХ входах (генерализация: «5 6 2 4» -> 6, «8 2 7 6» -> 12),
   повторная просьба — честное «уже есть»;
2. смонтированная программа — ТОЧНО правда языка (шесть шагов:
   числа -> больше 2 -> чётные -> произведение -> к_строке ->
   сумма_цифр — каждая проверена пребы 435-C на необходимость);
3. строка смены честна (предмет назван), вторая смена молчит
   (молчаний нет);
4. честная граница: батарея, чья правда ВНЕ языка (счёт буквы —
   материал «языка по замеру молчаний», правило 405), молчит
   даже ночью: «deep» отмечен, вторая смена не повторяет работу,
   спрос живых встреч от ночной работы не растёт;
5. живая дорога прежняя: батарея этапа 431 монтируется прежним
   порядком; шестишаговая батарея живой встречей честно
   отказывает (мета-поиск — только ночная дорога); ночной спор
   правд прежний («пара» просит различительную пару, не монтаж);
6. скорость: смена с мета-поиском — в пределах потолка стены
   (NIGHT_SECONDS × 2.5, средний ПК — требование 12);
7. потолки кода: файлы кузницы <= 500 строк (гигиена 268).

Запускается:  python tools/selfcheck.py --stages 435
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, flat, isolated_data_dir, repl_turn  # noqa: E402

# Сцена 1 (ГЛАВНАЯ): шестишаговая правда пробы 435 — молчание,
# раскрытое ночью якорем конца.
NIGHT_TEACH = ("сумма цифр чётного произведения: 2 4 3 6 = 6, "
               "1 4 5 8 = 5, 9 8 3 6 = 12, 7 3 8 2 = 8")
NIGHT_SUBJECT = "сумма цифр чётного произведения"
NIGHT_ASK_1 = "{}: 5 6 2 4".format(NIGHT_SUBJECT)   # свежий вход -> 6
NIGHT_ASK_2 = "{}: 8 2 7 6".format(NIGHT_SUBJECT)  # свежий вход -> 12

# Правда языка ровно шестью шагами (проверена пребой 435-C:
# вычитание любого шага рвёт примеры — короче её нет).
TRUTH_STEPS = (("числа", ()), ("больше", (2,)), ("чётные", ()),
               ("произведение", ()), ("к_строке", ()),
               ("сумма_цифр", ()))

# Сцена 4 (честная граница): правда ВНЕ языка — счёт конкретной
# буквы (примитива нет; материал «языка по замеру молчаний»).
SILENT_TEACH = ("число букв о в слове: молоко = 3, роман = 1, "
                "носорог = 2, город = 2")
SILENT_SUBJECT = "число букв о в слове"

# Сцена 5 (живая дорога прежняя): батарея этапа 431 + ночной спор.
TRUTH_431_TEACH = ("сумма чисел: 1 2 3 = 6, 4 5 = 9, 5 6 = 11, "
                   "10 20 = 30")
AMBIGUOUS_TEACH = ("сумма двух самых больших чисел: 1 4 5 = 9, "
                   "2 5 6 = 11, 9 1 8 = 17, 3 7 2 = 10")


def _state():
    """Файловое состояние на папке данных (перезапуск — новый вызов)."""
    from agi.core.state import AppState

    return AppState()


def check_night_mount() -> None:
    """1: молчание раскрыто ночью якорем конца — без человека."""
    folder = isolated_data_dir()
    try:
        first = _state()
        answer = repl_turn(NIGHT_TEACH, first)
        expect("435-сцена1: живая батарея шестишаговой правды — "
               "честное молчание ДО лечения",
               "НАШЛА" not in flat(answer), flat(answer)[:100])
        second = _state()
        from agi.core import forge_night

        line = forge_night.practice(second)
        expect("435-сцена1: ночная смена монтирует правду молчания",
               line is not None and NIGHT_SUBJECT in line,
               "строка смены: {}".format(line))
        first_answer = repl_turn(NIGHT_ASK_1, second)
        expect("435-сцена1: способность отвечает на свежем входе "
               "(5 6 2 4 -> 6)", "6" in flat(first_answer),
               flat(first_answer)[:100])
        second_answer = repl_turn(NIGHT_ASK_2, second)
        expect("435-сцена1: генерализация жива (8 2 7 6 -> 12)",
               "12" in flat(second_answer), flat(second_answer)[:100])
        repeat = repl_turn(NIGHT_TEACH, second)
        expect("435-сцена1: повтор смонтированной способности — "
               "«уже есть»", "уже есть" in flat(repeat),
               flat(repeat)[:100])
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_mounted_truth() -> None:
    """2: смонтированная программа — правда языка, шаг в шаг."""
    folder = isolated_data_dir()
    try:
        state = _state()
        repl_turn(NIGHT_TEACH, state)
        second = _state()
        from agi.core import forge_night

        forge_night.practice(second)
        module = second.sandbox.mounted_module(NIGHT_SUBJECT)
        steps = tuple(getattr(module, "STEPS", ()))
        expect("435-сцена2: смонтирована ТОЧНО правда языка "
               "(6 шагов)", steps == TRUTH_STEPS,
               "шаги: {}".format(steps))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_banner_and_economy() -> None:
    """3: строка смены честна; вторая смена молчит."""
    folder = isolated_data_dir()
    try:
        state = _state()
        repl_turn(NIGHT_TEACH, state)
        second = _state()
        from agi.core import forge_night

        first_shift = forge_night.practice(second)
        expect("435-сцена3: первая смена монтирует правду",
               first_shift is not None and NIGHT_SUBJECT in first_shift,
               "строка: {}".format(first_shift))
        again = forge_night.practice(second)
        expect("435-сцена3: вторая смена молчит (молчаний нет)",
               again is None, "строка: {}".format(again))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_out_of_language() -> None:
    """4: правда вне языка — честное глубокое молчание."""
    folder = isolated_data_dir()
    try:
        state = _state()
        answer = repl_turn(SILENT_TEACH, state)
        expect("435-сцена4: правда вне языка — честный отказ",
               "НАШЛА" not in flat(answer), flat(answer)[:100])
        from agi.core import forge_memory, forge_night

        memory = forge_memory.load(state.sandbox)
        silences = dict(memory.silences())
        expect("435-сцена4: молчание записано с материалом",
               SILENT_SUBJECT in silences,
               "молчания: {}".format(list(silences)))
        second = _state()
        line = forge_night.practice(second)
        expect("435-сцена4: ночь честно не раскрыла (правды в "
               "языке нет)", line is not None
               and "не раскрылось" in flat(line or ""),
               "строка: {}".format(line))
        entry = dict(forge_memory.load(second.sandbox).silences()).get(
            SILENT_SUBJECT)
        expect("435-сцена4: «deep» отмечен — повторов не будет",
               bool(entry and entry.get("deep")),
               "запись: {}".format(entry))
        third = _state()
        again = forge_night.practice(third)
        expect("435-сцена4: вторая смена не повторяет работу "
               "(экономия)", again is None, "строка: {}".format(again))
        asks = (entry or {}).get("asks", 0)
        expect("435-сцена4: спрос живых встреч не вырос от ночи",
               asks == 1, "asks: {}".format(asks))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_live_road() -> None:
    """5: живая дорога прежняя — мета-поиск только ночной."""
    folder = isolated_data_dir()
    try:
        state = _state()
        answer = repl_turn(TRUTH_431_TEACH, state)
        expect("435-сцена5: правда этапа 431 монтируется прежним "
               "порядком", "НАШЛА" in flat(answer), flat(answer)[:100])
        fresh = repl_turn("сумма чисел: 10 20", state)
        expect("435-сцена5: монтаж правды генерализует (10 20 -> 30)",
               "30" in flat(fresh), flat(fresh)[:100])
        # шестишаговая правда живой встречей честно отказывает:
        # якорь конца — ночная дорога (ночь не ждёт ответа).
        other = _state()
        refusal = repl_turn(NIGHT_TEACH, other)
        expect("435-сцена5: шестишаговая правда живой встречей "
               "честно молчит (мета — только ночь)",
               "НАШЛА" not in flat(refusal), flat(refusal)[:100])
        # ночной спор правд прежний: «пара» просит различительную
        # пару, монтаж не лжёт (мета зовётся только после провала
        # всех прежних поисков ночи).
        pair_state = _state()
        repl_turn(AMBIGUOUS_TEACH, pair_state)
        night_state = _state()
        from agi.core import forge_night

        forge_night.practice(night_state)
        asking = repl_turn(AMBIGUOUS_TEACH, night_state)
        expect("435-сцена5: ночной спор правд — просьба пары, "
               "не молчаливый монтаж",
               "пару" in flat(asking) or "догадк" in flat(asking),
               flat(asking)[:100])
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_speed() -> None:
    """6: смена с мета-поиском — в пределах потолка стены."""
    folder = isolated_data_dir()
    try:
        from agi.core import forge_night

        state = _state()
        repl_turn(NIGHT_TEACH, state)
        started = time.monotonic()
        line = forge_night.practice(state)
        seconds = time.monotonic() - started
        expect("435-сцена6: ночная смена с якорем уложилась "
               "в потолок стены ({:.1f} с < {} с)".format(
                   seconds, forge_night.NIGHT_SECONDS),
               seconds <= forge_night.NIGHT_SECONDS * 2.5,
               "строка: {}".format(line))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_code_ceilings() -> None:
    """7: потолки кода кузницы — 500 строк на файл (гигиена 268)."""
    root = Path(__file__).resolve().parent.parent / "agi" / "core"
    names = ["forge.py", "forge_night.py", "forge_meta.py",
             "forge_search.py", "forge_each.py", "forge_branch.py"]
    sizes = {name: len((root / name).read_text(
        encoding="utf-8").splitlines()) for name in names}
    expect("435-сцена7: файлы кузницы <= 500 строк",
           all(count <= 500 for count in sizes.values()),
           ", ".join("{}: {}".format(one, sizes[one]) for one in names))


def run_all() -> None:
    """Все проверки этапа 435 (одним вызовом — окно контроля)."""
    check_night_mount()
    check_mounted_truth()
    check_banner_and_economy()
    check_out_of_language()
    check_live_road()
    check_speed()
    check_code_ceilings()


if __name__ == "__main__":
    run_all()
