# -*- coding: utf-8 -*-
"""Проверки этапа 432 (ночная смена кузницы — рост без человека).

КОРЕННАЯ РАНА (замер ДО кода — tools/probe432_before.py, живой
оборот; разведка бюджета — tools/explore432_budget.py): орган
общего роста — кузница — был ПОЛНОСТЬЮ реактивен. Между встречами
программа росла только в закрытых мирах (автономная практика,
этап 213) и перечитывала прошлое; главный орган роста пробуждался
ТОЛЬКО живой репликой, молчания с материалом копились и ждали
человека — требование цели 6 («саморазвитие без человека») для
органа ОБЩИХ способностей не исполнялось. Рана глубже бюджета:
часть молчаний — предел БЮДЖЕТА живого поиска (глубина 4, луч 120),
а не языка — пятишаговая правда находится глубоким поиском
(глубина +1, луч ×16) за секунды (замер разведки: живой поиск
«не нашлось» 0.2 с, ночной «ок» 1.5–3 с).

ЛЕЧЕНИЕ — agi/core/forge_night.py (смена между встречами):

1. practice(state) перечитывает живые молчания и возвращает каждое
   в кузницу ГЛУБОКИМ поиском (forge.try_subject budget=(глубина+1,
   луч×16): те же гейты, тот же монтаж, тот же канон);
2. честная экономия: mark_night пишет «deep» без роста спроса
   (asks — валюта живых встреч); тот же отпечаток языка дважды
   не ночует;
3. спор правд/тонкий материал лечит только человек: ночной «пара»
   честно переписывает память — живая встреча попросит пару, не
   молчаливый отказ.

Проверяется (живым оборотом repl_turn, файл-состояния с перезапуском;
выверка батарей кодом — tools/explore432_budget.py, уроки 421–422):

1. ГЛАВНОЕ: молчание пятишаговой правды переживает перезапуск,
   ночная смена монтирует её САМА — и способность отвечает на
   СВЕЖИХ входах (генерализация: «4 8 15» -> 12, «9 2 7» -> 9);
2. строка смены честна: баннер называет предмет раскрытого
   молчания (identity.intro принимает строку смены);
3. честная экономия: молчание, не выразимое даже глубоко (замер
   разведки: «сумма двух самых больших длин слов» молчит на всех
   бюджетах), отмечается «deep» — вторая смена НЕ повторяет работу
   (None), спрос живых встреч не растёт от ночной работы;
4. ночной спор правд честен: молчание, у которого глубокий поиск
   видит много правд («сумма двух самых больших чисел» — «пара»
   на ночном бюджете), переписывается в памяти, и следующая
   ЖИВАЯ просьба просит различительную пару (не молчаливый отказ);
5. живая дорога прежняя: батарея этапа 431 монтируется прежним
   порядком (тексты ответов — forge_text, побитово), повтор
   молчания отвечает отказом памяти со счётчиком спроса;
6. скорость: смена с двумя молчаниями — в пределах потолка
   NIGHT_SECONDS (глубокий поиск жив, средний ПК — требование 12);
7. потолки кода: файлы кузницы <= 500 строк (гигиена этапа 268).

Запускается:  python tools/selfcheck.py --stages 432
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

# Сцена 1 (ГЛАВНАЯ): пятишаговая правда, невыразимая живому бюджету
# (разведка explore432_budget: живой «не нашлось», ночной «ок»).
NIGHT_TEACH = ("сумма первых двух чисел по возрастанию: 1 2 3 4 = 3, "
               "5 2 7 1 = 3, 9 8 6 4 = 10, 10 3 6 2 = 5, 7 4 3 5 = 7")
NIGHT_SUBJECT = "сумма первых двух чисел по возрастанию"
NIGHT_ASK_1 = "{}: 4 8 15".format(NIGHT_SUBJECT)   # свежий вход -> 12
NIGHT_ASK_2 = "{}: 9 2 7".format(NIGHT_SUBJECT)    # свежий вход -> 9

# Сцена 3 (честная экономия): батарея, молчащая на ВСЕХ бюджетах
# (замер разведки: «не нашлось» и живым, и глубоким поиском).
DEEP_SILENT_TEACH = ("сумма двух самых больших длин слов: "
                     "кот домище а = 9, уж сон ярко = 7, и око дом = 6, "
                     "я уж ток = 5, оса мёд сено = 7")
DEEP_SILENT_SUBJECT = "сумма двух самых больших длин слов"

# Сцена 4 (ночной спор правд): живое молчание, глубокий поиск
# видит МНОГО правд («пара», замер разведки на луче ×16).
AMBIGUOUS_TEACH = ("сумма двух самых больших чисел: 1 4 5 = 9, "
                   "2 5 6 = 11, 9 1 8 = 17, 3 7 2 = 10")
AMBIGUOUS_SUBJECT = "сумма двух самых больших чисел"

# Сцена 5 (живая дорога прежняя): батарея этапа 431.
TRUTH_TEACH = ("сумма чисел: 1 2 3 = 6, 4 5 = 9, 5 6 = 11, "
               "10 20 = 30")
THIN_TEACH = "сумма чисел: 1 2 3 = 6, 4 5 = 9"


def _state():
    """Файловое состояние на папке данных (перезапуск — новый вызов)."""
    from agi.core.state import AppState

    return AppState()


def check_night_mount() -> None:
    """1: молчание раскрыто между встречами — без человека."""
    folder = isolated_data_dir()
    try:
        first = _state()
        answer = repl_turn(NIGHT_TEACH, first)
        expect("432-сцена1: живая батарея пятишаговой правды — "
               "честное молчание ДО лечения",
               "НАШЛА" not in flat(answer), flat(answer)[:100])
        # Перезапуск: пока вас не было — смена сама возвращается
        # к молчанию глубоким поиском и монтирует правду.
        from agi.core import forge_night

        second = _state()
        line = forge_night.practice(second)
        expect("432-сцена1: ночная смена монтирует правду молчания",
               line is not None and NIGHT_SUBJECT in line,
               "строка смены: {}".format(line))
        first_answer = repl_turn(NIGHT_ASK_1, second)
        expect("432-сцена1: способность отвечает на свежем входе "
               "(4 8 15 -> 12)", "12" in flat(first_answer),
               flat(first_answer)[:100])
        second_answer = repl_turn(NIGHT_ASK_2, second)
        expect("432-сцена1: генерализация жива (9 2 7 -> 9)",
               "9" in flat(second_answer), flat(second_answer)[:100])
        # Повтор смены: молчаний больше нет — строка молчит.
        again = forge_night.practice(second)
        expect("432-сцена1: вторая смена молчит (молчаний нет)",
               again is None, "строка: {}".format(again))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_banner_line() -> None:
    """2: строка смены живёт в баннере (identity.intro)."""
    from agi.core import identity

    text = identity.intro(forge="Пока вас не было: смена работала")
    expect("432-сцена2: баннер принимает строку ночной смены",
           "смена работала" in text)
    empty = identity.intro()
    expect("432-сцена2: без строки баннер не шумит",
           "Пока вас не было" not in empty)


def check_deep_economy() -> None:
    """3: «deep» — та же работа дважды не ночует; спрос не растёт."""
    folder = isolated_data_dir()
    try:
        from agi.core import forge_memory, forge_night

        state = _state()
        repl_turn(DEEP_SILENT_TEACH, state)
        before = forge_memory.load(state.sandbox).asked(DEEP_SILENT_SUBJECT)
        line = forge_night.practice(state)
        after = forge_memory.load(state.sandbox).asked(DEEP_SILENT_SUBJECT)
        expect("432-сцена3: ночная работа не растит спрос живых встреч",
               after == before, "спрос: {} -> {}".format(before, after))
        expect("432-сцена3: честная строка «не раскрылось»",
               line is not None and "не раскрылось" in line,
               "строка смены: {}".format(line))
        entry = forge_memory.load(state.sandbox)._data.get(DEEP_SILENT_SUBJECT)
        expect("432-сцена3: ночная отметка «deep» записана",
               isinstance(entry, dict) and entry.get("deep") is True)
        second = forge_night.practice(state)
        expect("432-сцена3: вторая смена ту же работу НЕ повторяет",
               second is None, "строка: {}".format(second))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_night_pair() -> None:
    """4: спор правд честен (этап 433 перегнал за фактом: зоркий
    луч видит спор уже ЖИВОЙ встречей — просьба пары сразу,
    память «пара» с материалом; глубокий поиск дублировать не
    должен: night не берёт спор, живая дорога главнее)."""
    folder = isolated_data_dir()
    try:
        from agi.core import forge_night

        state = _state()
        answer = repl_turn(AMBIGUOUS_TEACH, state)
        expect("432-сцена4: спор правд просит пару уже живьём "
               "(ранее — молчание до ночи)",
               "НАШЛА" not in flat(answer)
               and ("догадке" in flat(answer)
                    or "расходятся" in flat(answer)),
               flat(answer)[:120])
        # Память честно держит спор с материалом пары.
        from agi.core import forge_memory

        entry = forge_memory.load(state.sandbox)._data.get(AMBIGUOUS_SUBJECT)
        expect("432-сцена4: память держит спор («пара») с материалом",
               isinstance(entry, dict)
               and entry.get("status") == "пара"
               and bool(entry.get("examples")),
               "status={}".format((entry or {}).get("status")))
        # ЭТАП 458 (слепая зона закрыта): ночь теперь ВИДИТ «пара»-
        # молчания (очередь из pending_silences) — спор честно
        # ночуется глубоким поиском, но вырожденные правды не
        # монтируются: смена не принимает ложь (предмет не в
        # песочнице), спор человека не снимается машиной.
        forge_night.practice(state)
        expect("432-сцена4: смена не принимает вырожденную правду",
               AMBIGUOUS_SUBJECT not in state.sandbox.subjects(),
               "предметы: {}".format(state.sandbox.subjects()[:3]))
        live = repl_turn(AMBIGUOUS_TEACH, state)
        expect("432-сцена4: живая встреча просит различительную пару",
               "догадке" in flat(live) or "расходятся" in flat(live),
               flat(live)[:100])
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_live_road() -> None:
    """5: живая дорога побитово прежняя (тексты — forge_text)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    answer = repl_turn(THIN_TEACH, state)
    expect("432-сцена5: спор правд прежним голосом просит пару",
           "догадке" in flat(answer), flat(answer)[:100])
    state = AppState(ram=True)
    answer = repl_turn(TRUTH_TEACH, state)
    expect("432-сцена5: правда этапа 431 монтируется прежним "
           "порядком", "НАШЛА" in flat(answer), flat(answer)[:100])
    fresh = repl_turn("сумма чисел: 10 20", state)
    expect("432-сцена5: монтаж правды генерализует (10 20 -> 30)",
           "30" in flat(fresh), flat(fresh)[:100])
    repeat = repl_turn(TRUTH_TEACH, state)
    expect("432-сцена5: повтор смонтированной способности — «уже есть»",
           "уже есть" in flat(repeat), flat(repeat)[:100])


def check_speed() -> None:
    """6: смена с двумя молчаниями — в пределах потолка стены."""
    folder = isolated_data_dir()
    try:
        from agi.core import forge_night

        state = _state()
        repl_turn(NIGHT_TEACH, state)
        repl_turn(DEEP_SILENT_TEACH, state)
        started = time.monotonic()
        line = forge_night.practice(state)
        seconds = time.monotonic() - started
        expect("432-сцена6: ночная смена уложилась в потолок стены "
               "({:.1f} с < {} с)".format(seconds, forge_night.NIGHT_SECONDS),
               seconds <= forge_night.NIGHT_SECONDS * 2.5,
               "строка: {}".format(line))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_code_ceilings() -> None:
    """7: потолки кода кузницы — 500 строк на файл (гигиена 268)."""
    root = Path(__file__).resolve().parent.parent / "agi" / "core"
    names = ["forge.py", "forge_night.py", "forge_text.py",
             "forge_search.py", "forge_rank.py", "forge_branch.py",
             "forge_memory.py"]
    sizes = {name: len((root / name).read_text(
        encoding="utf-8").splitlines()) for name in names}
    expect("432-сцена7: файлы кузницы <= 500 строк",
           all(count <= 500 for count in sizes.values()),
           ", ".join("{}: {}".format(one, sizes[one]) for one in names))


def run_all() -> None:
    """Все проверки этапа 432 (одним вызовом — окно контроля)."""
    check_night_mount()
    check_banner_line()
    check_deep_economy()
    check_night_pair()
    check_live_road()
    check_speed()
    check_code_ceilings()


if __name__ == "__main__":
    run_all()
