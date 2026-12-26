# -*- coding: utf-8 -*-
"""Проверки этапа 433 (зоркий луч кузницы — слепота ранга излечена).

КОРЕННАЯ РАНА (замер ДО кода — tools/explore433_beam.py, живой
оборот + прямой вызов поиска): взгляд вперёд ранга луча был
привилегией ТОЛЬКО круга опор (и только беспараметрных шагов
радиуса-1), остальные состояния ранжировались СЛЕПО. Правда
«сумма двух самых больших длин слов» — 5 шагов ИЗ СУЩЕСТВУЮЩИХ
примитивов языка (слова -> длины -> сортировка -> с_конца 2 ->
сумма) — тонула в примитивном шуме: живой поиск «не нашлось»,
ночная смена глубиной 5 — тоже «не нашлось» (луч слеп и на
ночных бюджетах). Документация этапа 432 называла такие
«deep»-молчания «ДОКАЗАННЫМ пределом языка» — разведка кодом
ОПРОВЕРГЛА это: правда существует, ранг её не видит. Мета-поиск
нового примитива на таких молчаниях искал бы отсутствующую
недостачу — лечение слепоты ранга разблокирует и его.

ЛЕЧЕНИЕ (аги/core/forge_rank.py, два кирпичика):

1. reach_texts(value, consts=(1, 2, 3)): радиус-1 — беспараметрные
   И константные шаги (список «3 6» видит «9» за «сумму», хвост
   «3 6» за «с_конца 2»), радиус-2 — беспараметрный шаг после
   любого первого.
2. lookahead открыт ВСЕМ срезаемым состояниям луча (ранее — только
   кругу опор) с общим кэшем reach в beam: развёртка считается
   один раз на уникальное значение.

Проверяется (живым оборотом repl_turn, файл-состояния; выверка
батарей кодом — уроки 421–422):

1. ГЛАВНОЕ: словесная батарея, честно молчавшая живому И ночному
   поиску (замер ДО), теперь либо монтируется живым поиском, либо
   честно просит различительную пару с ИМЕНAMI правд — слепого
   «не нашлось» больше нет (замер ПОСЛЕ: «пара» с правдой
   «слова -> длины -> сортировка -> с_конца 2 -> сумма» в списке).
2. различительная пара от человека разрешает спор — правда
   монтируется и генерализует на свежем входе (7 2 9 -> 9 для
   числовой семьи; свежие слова для словесной);
3. ночная смена с зорким лучом: живое молчание, которое глубокий
   поиск видит с ЕДИНОЙ правдой, монтируется сменой САМА;
4. живые соседи прежние: батареи этапов 431/432 монтируются
   прежним порядком (тексты — forge_text, побитово), повтор —
   «уже есть»; спор правд прежним голосом просит пару;
5. скорость: живой поиск прежний по потолку времени (секунды на
   батарее — кэш reach держит цену развёртки);
6. потолки кода: файлы кузницы <= 500 строк.

Запускается:  python tools/selfcheck.py --stages 433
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

# Сцена 1 (ГЛАВНАЯ): словесная батарея, молчавшая ДО лечения и
# живому, и ночному поиску (замер explore433_beam ДО кода).
WORDS_TEACH = ("сумма двух самых больших длин слов: "
               "кот домище а = 9, уж сон ярко = 7, и око дом = 6, "
               "я уж ток = 5, оса мёд сено = 7")
WORDS_SUBJECT = "сумма двух самых больших длин слов"
WORDS_TRUTH = "с_конца 2 -> сумма"  # хвост правды в тексте пары

# Сцена 2: различительная пара разрешает спор — правда монтируется.
# Пара «а кот = 4» РАЗВОДИТ правды: истина (два наибольших: 3+1=4)
# против фантома «длиннее 1 -> с_конца 2 -> слитно -> длина»
# («кот» -> 3) и «сортировка -> хвост -> сумма» (хвост [а,кот]
# -> [кот] -> сумма = 0: не-число, программа неприменима).
# Выверка арифметики кодом — уроки 421–422.
WORDS_RESOLVED = ("сумма двух самых больших длин слов: "
                  "кот домище а = 9, уж сон ярко = 7, и око дом = 6, "
                  "я уж ток = 5, а кот = 4")
WORDS_FRESH = "сумма двух самых больших длин слов: кот мёд сон"  # -> 6 (3+3)

# Сцена 3: ночная смена — глубокий поиск с зорким лучом.
NIGHT_TEACH = ("сумма первых двух чисел по возрастанию: 1 2 3 4 = 3, "
               "5 2 7 1 = 3, 9 8 6 4 = 10, 10 3 6 2 = 5, 7 4 3 5 = 7")
NIGHT_SUBJECT = "сумма первых двух чисел по возрастанию"
NIGHT_FRESH = "{}: 4 8 15".format(NIGHT_SUBJECT)   # -> 12

# Сцена 4: живые соседи — батареи прежних этапов.
TRUTH_TEACH = ("сумма чисел: 1 2 3 = 6, 4 5 = 9, 5 6 = 11, "
               "10 20 = 30")
FILTER_TEACH = ("слова длиннее двух букв: кот дом а = кот дом, "
                "мир зачем = мир, солнце в небе = солнце небе, "
                "1 2 3 = ")
AMBIGUOUS_TEACH = ("сумма двух самых больших чисел: 1 4 5 = 9, "
                   "2 5 6 = 11, 9 1 8 = 17, 3 7 2 = 10")


def _state():
    """Файловое состояние на свежей папке данных (перезапуск)."""
    from agi.core.state import AppState

    return AppState()


def check_words_battery() -> None:
    """1: словесная правда больше не тонет — ночь видит спор с истиной.

    ДО лечения: слепой луч — живой и ночной поиск «не нашлось»
    (правда 5 шагов тонула в шуме), память «не нашлось» без имён.
    ПОСЛЕ: зоркий луч держит состояния пути правды — ночной поиск
    видит СПОР правд с истиной среди них («пара», имена правд
    включают «с_конца 2 -> сумму»), память честно переписана
    в «пара»; следующая ЖИВАЯ встреча просит различительную
    пару с именами правд — не слепой отказ.
    """
    folder = isolated_data_dir()
    try:
        state = _state()
        answer = repl_turn(WORDS_TEACH, state)
        expect("433-сцена1: живая встреча честно молчит "
               "(правда глубже живого потолка)",
               "НАШЛА" not in flat(answer), flat(answer)[:120])
        from agi.core import forge_night, forge_memory

        forge_night.practice(state)
        entry = forge_memory.load(state.sandbox)._data.get(WORDS_SUBJECT)
        expect("433-сцена1: ночь видит спор правд («пара», не «не нашлось»)",
               isinstance(entry, dict)
               and entry.get("status") == "пара"
               and bool(entry.get("truths")),
               "status={}".format((entry or {}).get("status")))
        truths = entry.get("truths") or []
        expect("433-сцена1: истина названа в правдах спора",
               any(WORDS_TRUTH in one for one in truths),
               "правды: {}".format(truths[:3]))
        live = repl_turn(WORDS_TEACH, state)
        flat_live = flat(live)
        expect("433-сцена1: живая встреча просит пару с именами правд",
               "догадке" in flat_live or "расходятся" in flat_live,
               flat_live[:160])
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_pair_resolves() -> None:
    """2: различительная пара разрешает спор — правда монтируется.

    Полный честный контур (замер ДО кода — вся цепочка молчала):
    живая встреча молчит (правда глубже живого потолка) → ночь
    видит спор правд → человек даёт различительную пару →
    свежий материал («fresh») открывает возврат ночи → ночь-2
    монтирует ЕДИНСТВЕННУЮ правду → способность генерализует
    на свежих словах. Зоркий луч видит путь правды на каждой
    стадии — слепых отказов нет.
    """
    folder = isolated_data_dir()
    try:
        state = _state()
        repl_turn(WORDS_TEACH, state)               # живая: молчание
        from agi.core import forge_night

        forge_night.practice(state)                 # ночь-1: спор
        repl_turn(WORDS_RESOLVED, state)             # пара от человека
        line = forge_night.practice(state)           # ночь-2: монтаж
        expect("433-сцена2: свежий материал — ночь монтирует правду",
               line is not None and WORDS_SUBJECT in line
               and "НАШЛА" not in (line or "")  # монтаж ночной — не живой
               and "не раскрылось" not in (line or ""),
               "строка смены: {}".format(line))
        fresh = repl_turn(WORDS_FRESH, state)
        expect("433-сцена2: генерализация на свежих словах (6)",
               "6" in flat(fresh), flat(fresh)[:120])
        again = forge_night.practice(state)
        expect("433-сцена2: экономия — третья ночь молчит",
               again is None, "строка: {}".format(again))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_night_mount() -> None:
    """3: ночная смена с зорким лучом монтирует молчание сама."""
    folder = isolated_data_dir()
    try:
        state = _state()
        repl_turn(NIGHT_TEACH, state)
        from agi.core import forge_night

        second = _state()
        line = forge_night.practice(second)
        expect("433-сцена3: смена монтирует правду молчания",
               line is not None and NIGHT_SUBJECT in line,
               "строка смены: {}".format(line))
        fresh = repl_turn(NIGHT_FRESH, second)
        expect("433-сцена3: генерализация на свежем входе (12)",
               "12" in flat(fresh), flat(fresh)[:120])
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_neighbors() -> None:
    """4: живые соседи прежние (урок 424: лекарство меряет соседей)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    answer = repl_turn(TRUTH_TEACH, state)
    expect("433-сцена4: правда этапа 431 монтируется прежним "
           "порядком", "НАШЛА" in flat(answer), flat(answer)[:120])
    fresh = repl_turn("сумма чисел: 10 20", state)
    expect("433-сцена4: генерализация прежняя (10 20 -> 30)",
           "30" in flat(fresh), flat(fresh)[:120])
    repeat = repl_turn(TRUTH_TEACH, state)
    expect("433-сцена4: повтор — «уже есть» прежним голосом",
           "уже есть" in flat(repeat), flat(repeat)[:120])

    state2 = AppState(ram=True)
    filtered = repl_turn(FILTER_TEACH, state2)
    expect("433-сцена4: фильтр этапа 426 прежним порядком",
           "НАШЛА" in flat(filtered), flat(filtered)[:120])
    fresh2 = repl_turn("слова длиннее двух букв: кот дом а", state2)
    expect("433-сцена4: фильтр генерализует (кот дом)",
           "кот дом" in flat(fresh2), flat(fresh2)[:120])

    state3 = AppState(ram=True)
    ambiguous = repl_turn(AMBIGUOUS_TEACH, state3)
    expect("433-сцена4: спор правд прежним голосом просит пару",
           "догадке" in flat(ambiguous), flat(ambiguous)[:120])


def check_speed() -> None:
    """5: скорость живого поиска прежняя (кэш reach держит цену)."""
    folder = isolated_data_dir()
    try:
        state = _state()
        started = time.monotonic()
        repl_turn(WORDS_TEACH, state)
        seconds = time.monotonic() - started
        expect("433-сцена5: словесная батарея — секунды ({:.1f} с < 30 с)"
               .format(seconds), seconds < 30.0,
               "секунды: {:.1f}".format(seconds))
        started = time.monotonic()
        answer = repl_turn(TRUTH_TEACH, state)
        expect("433-сцена5: числовая батарея прежняя по скорости "
               "({:.1f} с < 10 с)".format(time.monotonic() - started),
               time.monotonic() - started < 10.0, flat(answer)[:80])
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_code_ceilings() -> None:
    """6: потолки кода — файлы кузницы <= 500 строк (гигиена 268)."""
    root = Path(__file__).resolve().parent.parent / "agi" / "core"
    names = ["forge.py", "forge_night.py", "forge_text.py",
             "forge_search.py", "forge_rank.py", "forge_branch.py",
             "forge_memory.py", "forge_grow.py", "forge_make.py",
             "forge_lang.py"]
    sizes = {name: len((root / name).read_text(
        encoding="utf-8").splitlines()) for name in names}
    expect("433-сцена6: файлы кузницы <= 500 строк",
           all(count <= 500 for count in sizes.values()),
           ", ".join("{}: {}".format(one, sizes[one]) for one in names))


def run_all() -> None:
    """Все проверки этапа 433 (одним вызовом — окно контроля)."""
    check_words_battery()
    check_pair_resolves()
    check_night_mount()
    check_neighbors()
    check_speed()
    check_code_ceilings()


if __name__ == "__main__":
    run_all()
