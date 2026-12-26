# -*- coding: utf-8 -*-
"""Проверки этапа 436 (сеятель примитивов — язык растёт сам).

КОРЕННАЯ РАНА (замер ДО кода — tools/probe436_before.py): контур
«язык растёт сам» (этапы 430–435) растит ТОЛЬКО опоры — композиции
ИМЕЮЩИХСЯ примитивов. Словарь языка (41 примитив) вписан руками
и растёт правкой forge_lang человеком. Правда ВНЕ языка («сколько
точек: кот.дом.ива = 2» — счёт вхождений точки) молчит вечно: все
бюджеты молчат, «deep»-молчание спит — примитива-счётчика символа
нет ни в одном словаре. Программа, не растящая собственный словарь
понятий, не бывает AGI: её понимание ограничено словарём, который
вписал другой.

ЛЕЧЕНИЕ — агi/core/forge_seed.py + forge_vocab.py: сеятель из
«deep»-молчаний. Ночная смена, раз поиск молчит на всех бюджетах,
вычитает из материала молчания семя (не-буквенный символ, чей
счёт равен ответу всех примеров), сажает примитив «счёт_символа»
в живой язык (PRIMITIVES/CODE/ARITY/KIND растут 41 -> 42), словарь
переживает перезапуск (data/forge_vocab.json, restore при старте).
Молчания прежнего отпечатка честно слепнут (язык вырос) — вторая
смена с новым примитивом в переборе находит правду «сколько точек»
= один шаг языка, монтирует способностью — той же честной петлёй
(гейты, песочница, летопись).

Проверяется (живым оборотом repl_turn, файл-состояния
с перезапуском):

1. ГЛАВНОЕ: «deep»-молчание «сколько точек» → сеятель выращивает
   примитив (баннер посева), смена-2 монтирует способность,
   свежие входы отвечаются (генерализация), повтор — «уже есть»;
2. перезапуск: словарь выращенных примитивов восстанавливается,
   язык вырос навсегда (примитив жив в новом состоянии);
3. смонтированная способность — правда ОДИН шаг языка
   (счёт_символа с константой-символом), код — настоящий Python;
4. честность посева: буквы не сеются (синтезный «сколько букв X»
   уже работает — дубль не работа), спрос живых встреч не растёт;
5. живая дорога прежняя: батарея этапа 431 монтируется прежним
   порядком; буквенная батарея монтируется синтезом (не сея-
   телем — он букв не сеет);
6. гейты посева: подгоняемый материал семени не даёт; не-буквенный
   материал без совпадения — семени нет;
7. потолки кода: файлы кузницы <= 500 строк (гигиена 268).

Запускается:  python tools/selfcheck.py --stages 436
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

# Сцена 1 (ГЛАВНАЯ): «deep»-молчание правды ВНЕ языка — сеятель
# выращивает примитив, вторая смена монтирует правду.
DOTS_TEACH = ("сколько точек: кот.дом.ива = 2, сон.тень = 1, "
              "а.б.в.г = 3, э.ю.я = 2")
DOTS_SUBJECT = "сколько точек"
FRESH_ASK = "сколько точек: дом.кот"          # -> 1 (генерализация)
FRESH_ASK_2 = "сколько точек: я.ты.он.она"    # -> 3 (генерализация)

# Сцена 5: буквенная батарея — монтируется синтезом (не сеятелем).
LETTER_TEACH = "число букв д: дом = 1, дед = 2, клад = 1"

# Сцена 5 (живая дорога прежняя): батарея этапа 431.
TRUTH_431_TEACH = ("сумма чисел: 1 2 3 = 6, 4 5 = 9, 5 6 = 11, "
                   "10 20 = 30")


def _state():
    """Файловое состояние на папке данных (перезапуск — новый вызов)."""
    from agi.core.state import AppState

    return AppState()


def check_seed_mount() -> None:
    """1: ГЛАВНОЕ — сеятель вырастил, смена-2 смонтировала."""
    from agi.core import forge_vocab

    forge_vocab.reset()  # изоляция языка: чужой посев не протекает
    folder = isolated_data_dir()
    try:
        first = _state()
        answer = repl_turn(DOTS_TEACH, first)
        expect("436-сцена1: батарея правды ВНЕ языка — честный отказ "
               "живой встречи ДО лечения", "НАШЛА" not in flat(answer),
               flat(answer)[:100])
        # Ночная смена 1: глубокий поиск молчит — сеятель выращивает.
        second = _state()
        from agi.core import forge_night

        line1 = forge_night.practice(second)
        expect("436-сцена1: смена-1 честно не раскрыла (правды "
               "в языке нет) — строка посева в баннере",
               line1 is not None and "не раскрылось" in flat(line1 or "")
               and "вырастила новый примитив" in flat(line1 or ""),
               "строка: {}".format(line1))
        # Смена 2: язык вырос (0, 41 -> 0, 42) — молчания прежнего
        # отпечатка слепли, правда нашлась новым примитивом.
        line2 = forge_night.practice(second)
        expect("436-сцена1: смена-2 монтирует правду выращенным "
               "примитивом", line2 is not None
               and DOTS_SUBJECT in flat(line2 or ""),
               "строка: {}".format(line2))
        fresh = repl_turn(FRESH_ASK, second)
        expect("436-сцена1: способность отвечает на свежем входе "
               "(дом.кот -> 1)", "1" in flat(fresh), flat(fresh)[:100])
        fresh2 = repl_turn(FRESH_ASK_2, second)
        expect("436-сцена1: генерализация жива (я.ты.он.она -> 3)",
               "3" in flat(fresh2), flat(fresh2)[:100])
        repeat = repl_turn(DOTS_TEACH, second)
        expect("436-сцена1: повтор смонтированной способности — "
               "«уже есть»", "уже есть" in flat(repeat),
               flat(repeat)[:100])
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_vocab_persist() -> None:
    """2: словарь переживает перезапуск — язык вырос навсегда."""
    from agi.core import forge_vocab

    forge_vocab.reset()  # изоляция языка: чужой посев не протекает
    folder = isolated_data_dir()
    try:
        first = _state()
        repl_turn(DOTS_TEACH, first)
        second = _state()
        from agi.core import forge_night

        forge_night.practice(second)   # смена-1: посадка
        from agi.core import forge_vocab

        data = forge_vocab.load(second.sandbox)
        expect("436-сцена2: словарь data/forge_vocab.json записан "
               "(семья «счёт»)", any(entry.get("family") == "счёт"
                                    for entry in data.values()),
               "словарь: {}".format(list(data)))
        # Перезапуск: AppState строит песочницу, restore сажает
        # примитивы словаря ДО первого поиска.
        third = _state()
        from agi.core import forge_lang

        expect("436-сцена2: примитивов языка после перезапуска "
               "больше 41 (словарь восстановился)",
               len(forge_lang.PRIMITIVES) > 41,
               "примитивов: {}".format(len(forge_lang.PRIMITIVES)))
        expect("436-сцена2: выращенный примитив жив в языке "
               "(счёт_символа)", "счёт_символа" in forge_lang.PRIMITIVES,
               "есть: {}".format("счёт_символа" in forge_lang.PRIMITIVES))
        from agi.core.forge_lang import apply_step

        value = apply_step("счёт_символа", (ord("."),), "кот.дом.iva")
        expect("436-сцена2: живая функция языка работает после "
               "перезапуска (кот.дом.ива -> 2)", value == 2,
               "значение: {}".format(value))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_mounted_truth() -> None:
    """3: смонтированная способность — правда один шаг языка."""
    from agi.core import forge_vocab

    forge_vocab.reset()  # изоляция языка: чужой посев не протекает
    folder = isolated_data_dir()
    try:
        first = _state()
        repl_turn(DOTS_TEACH, first)
        second = _state()
        from agi.core import forge_night

        forge_night.practice(second)   # посадка
        forge_night.practice(second)   # монтаж правды
        module = second.sandbox.mounted_module(DOTS_SUBJECT)
        expect("436-сцена3: способность смонтирована (модуль жив)",
               module is not None, "модуль: {}".format(module))
        if module is None:
            return
        steps = getattr(module, "STEPS", None)
        expect("436-сцена3: программа — ОДИН шаг языка "
               "(счёт_символа с константой-символом)",
               bool(steps) and len(steps) == 1
               and steps[0][0] == "счёт_символа",
               "шаги: {}".format(steps))
        code = getattr(module, "solve", None)
        source = ""
        try:
            import inspect

            source = inspect.getsource(code) if code else ""
        except Exception:
            source = ""
        expect("436-сцена3: solve — настоящий Python (счёт_символа "
               "в исходнике модуля)", "счёт_символа" in source,
               "исходник solve: {}".format(source[:120]))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_seed_honesty() -> None:
    """4: честность посева — буквы не сеются, спрос не растёт."""
    from agi.core import forge_vocab

    forge_vocab.reset()  # изоляция языка: чужой посев не протекает
    folder = isolated_data_dir()
    try:
        first = _state()
        repl_turn(DOTS_TEACH, first)
        from agi.core import forge_memory

        before_asks = forge_memory.load(first.sandbox).asked(
            DOTS_SUBJECT)
        second = _state()
        from agi.core import forge_night

        forge_night.practice(second)   # смена-1: посадка
        after_asks = forge_memory.load(second.sandbox).asked(
            DOTS_SUBJECT)
        expect("436-сцена4: спрос живых встреч (asks) не растёт "
               "от посева", after_asks == before_asks,
               "спрос до/после: {}/{}".format(before_asks, after_asks))
        # Буквы не сеются: семя обязано быть не-буквой (синтезный
        # «сколько букв X» уже покрывает буквы — дубль не работа).
        from agi.core import forge_seed

        letters = [("дом кот дом", "2"), ("кот дом кот", "1")]
        expect("436-сцена4: буквенный материал семени не даёт "
               "(буквы — территория синтеза)",
               forge_seed._candidate(letters) is None,
               "кандидат: {}".format(forge_seed._candidate(letters)))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_live_road() -> None:
    """5: живая дорога прежняя; буквы — синтезом, не сеятелем."""
    from agi.core import forge_vocab

    forge_vocab.reset()  # изоляция языка: чужой посев не протекает
    folder = isolated_data_dir()
    try:
        state = _state()
        answer = repl_turn(TRUTH_431_TEACH, state)
        expect("436-сцена5: батарея этапа 431 монтируется прежним "
               "порядком", "НАШЛА" in flat(answer) or "уже есть"
               in flat(answer), flat(answer)[:100])
        letter = _state()
        letter_answer = repl_turn(LETTER_TEACH, letter)
        expect("436-сцена5: буквенная батарея монтируется СИНТЕЗОМ "
               "(«сколько букв») — не сеятелем",
               "НАШЛА" in flat(letter_answer) or "уже есть"
               in flat(letter_answer), flat(letter_answer)[:100])
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_seed_gates() -> None:
    """6: гейты посева — подгоняемый материал семени не даёт."""
    from agi.core import forge_seed

    # Подгоняемый материал: символ «.» не сходится на всех примерах.
    bad = [("кот.дом.ива", "3"), ("сон.тень", "1")]
    expect("436-сцена6: подгоняемый материал честно не даёт семени "
           "(гейт точности)", forge_seed._candidate(bad) is None,
           "кандидат: {}".format(forge_seed._candidate(bad)))
    good = [("кот.дом.ива", "2"), ("сон.тень", "1"), ("а.б.в.г", "3")]
    expect("436-сцена6: честный материал даёт семя «.»",
           forge_seed._candidate(good) == ".",
           "кандидат: {}".format(forge_seed._candidate(good)))
    not_line = [("молоко ром", "3"), ("роман сон", "1")]
    expect("436-сцена6: без не-буквенных символов — семени нет "
           "(семейство не про это)",
           forge_seed._candidate(not_line) is None,
           "кандидат: {}".format(forge_seed._candidate(not_line)))


def check_code_ceilings() -> None:
    """7: потолки кода — файлы кузницы <= 500 строк (гигиена 268)."""
    from pathlib import Path as P

    base = P(__file__).resolve().parent.parent / "agi" / "core"
    for name in ("forge.py", "forge_night.py", "forge_meta.py",
                 "forge_search.py", "forge_each.py", "forge_branch.py",
                 "forge_vocab.py", "forge_seed.py"):
        path = base / name
        lines = len(path.read_text(encoding="utf-8").splitlines())
        expect("436-сцена7: {} <= 500 строк".format(name),
               lines <= 500, "строк: {}".format(lines))


def run_all() -> None:
    """Все сцены этапа 436 (окно контроля)."""
    check_seed_mount()
    check_vocab_persist()
    check_mounted_truth()
    check_seed_honesty()
    check_live_road()
    check_seed_gates()
    check_code_ceilings()


if __name__ == "__main__":
    run_all()
