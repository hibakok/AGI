# -*- coding: utf-8 -*-
"""Живая проба ДО кода этапа 436: язык по замеру молчаний.

К чему относится: фронт «генеральный синтез» (Наработки/ЗАДАЧА_
генеральный_синтез.md, шаг 2 «язык по замеру молчаний»; правило
этапа 405: примитив добавляется ТОЛЬКО если его нельзя собрать
из имеющихся). Этап 435 закрыл последний открытый контур — теперь
«deep»-молчания ЧЕСТНЫЙ предел языка (ночь: глубина + зоркий
луч + якорь конца), и они же — единственный честный источник
данных «какого примитива не хватает».

КОРЕННАЯ РАНА (измеряется этой пробой ДО кода): «deep»-молчания
копятся в data/forge_memory.json с материалом (этап 429), но их
НИКТО не замеряет: перед добавлением нового примитива нет данных
— какой примитив просят ЧАЩЕ и какой материал его просит. Прежде
примитивы добавлялись руками по наитию сессии — тот же путь,
который закрыл этап 435 (система собирает правду сама, прежде
просить человека).

Сцены пробы (живой оборот repl_turn; файл-состояния; каждая
батарея — естественная просьба, БЕЗ ключевых слов):

- A: батареи, чьи правды ВНЕ языка (замер обоснования ниже),
  живой встречей честно отказывают; после ночной смены каждая
  отмечена «deep» с материалом — предел записан честно;
- B: замер СПРОСА — глубокие молчания кластеризуются по
  недостающему семейству (счёт буквы в слове; сумма ЦИФР-символов
  против чисел; переворот слов по алфавиту...) — данные «какой
  примитив просит материал», не наитие;
- C: контроль — батарея, чья правда ВНУТРИ языка (пять шагов),
  ночной сменой монтируется: «deep»-молчания не захламляются
  выразимым материалом (замер отличает предел языка от предела
  бюджета).

Обоснование «вне языка» батарей сцены A (проверено кодом
этапов 426–435): примитива-счётчика конкретной буквы нет (гласные
даёт список, а не число; длина — всю длину); пары «ключ=значение»
неразборчивы (слова делят по пробелам, «=» — не примитив);
свёртка после поэлементной формы немыслима («каждый» — финал
программы, не конвейер). Проба ЧЕСТНО УЧИТ: «сумма цифр
каждого слова» смонтировалась формой «каждый» — материал
НЕ вне языка; вне языка — только свёртка ПОСЛЕ «каждого».

Запускается:  python tools/probe436_before.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, flat, isolated_data_dir, repl_turn  # noqa: E402

# Сцена A: батареи, чьи правды ВНЕ языка (замерено: обе —
# «deep»; правило 405 — материал для добавления примитива).
OUTSIDE = (
    # нет примитива «сколько раз буква в слове» (гласные/согласные
    # дают СПИСОК, а не число; длина — всю длину)
    ("число букв о в слове",
     "число букв о в слове: молоко = 3, роман = 1, носорог = 2, "
     "город = 2"),
    # нет разбора пар «ключ=значение» (= — не примитив языка)
    ("пары ключ значение",
     "пары ключ значение: кот=мурка, дом=ива = 2, сон=тень, "
     "мир=ряд = 2"),
)

# Сцена B: батарея, чья правда ВЫРАЗИМА, но правд НЕСКОЛЬКО —
# ночь честно видит спор («пара»), следующая живая встреча просит
# различительную пару. Проба-436 УЧЛА это измерением: замер
# спроса обязан видеть и споры, не только молчания (замеренный
# факт: «сумма последних цифр каждого числа» выразима пятью
# шагами через перевёрнутые/первые_буквы — не вне языка).
DISPUTED = ("сумма последних цифр каждого числа",
            "сумма последних цифр каждого числа: 12 34 = 6, "
            "5 8 = 13, 90 11 = 1")

# Сцена C: контроль — правда ВНУТРИ языка (5 шагов, ночная смена
# монтирует сама: «deep»-молчания не захламляются выразимым).
INSIDE = ("сумма первых двух чисел по возрастанию: 1 2 3 4 = 3, "
          "5 2 7 1 = 3, 9 8 6 4 = 10, 10 3 6 2 = 5")
INSIDE_SUBJECT = "сумма первых двух чисел по возрастанию"


def _state():
    """Файловое состояние на папке данных (перезапуск — новый вызов)."""
    from agi.core.state import AppState

    return AppState()


def check_outside_silences() -> None:
    """A: правды вне языка — честные «deep»-молчания с материалом."""
    folder = isolated_data_dir()
    try:
        state = _state()
        for subject, teach in OUTSIDE:
            answer = repl_turn(teach, state)
            expect("436-A: «{}» — честный отказ живой "
                   "встречей".format(subject),
                   "НАШЛА" not in flat(answer), flat(answer)[:80])
        from agi.core import forge_memory, forge_night

        night = _state()
        line = forge_night.practice(night)
        expect("436-A: ночь честно не раскрыла (правды вне языка)",
               line is not None and "не раскрылось" in flat(line or ""),
               "строка: {}".format(line))
        entry_map = {one: entry for one, entry in
                     forge_memory.load(night.sandbox)._data.items()}
        for subject, _teach in OUTSIDE:
            entry = entry_map.get(subject)
            expect("436-A: «{}» — deep с материалом".format(subject),
                   bool(entry and entry.get("deep")
                        and entry.get("examples")),
                   "запись: {}".format(entry))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_demand_measure() -> None:
    """B: замер спроса — молчания И споры, семейства различимы.

    Проба честно показывает СТРУКТУРУ данных (что уже есть):
    «deep»-молчания несут предмет и материал (какой примитив
    просит язык — правило 405), спор правд — имена расходящихся
    правд (какой материал просит РАЗЛИЧИТЕЛЬНУЮ пару). Кластеризация
    «какого примитива не хватает» — работа следующего этапа.
    """
    folder = isolated_data_dir()
    try:
        state = _state()
        for _subject, teach in OUTSIDE:
            repl_turn(teach, state)
        repl_turn(DISPUTED[1], state)
        from agi.core import forge_memory, forge_night

        night = _state()
        forge_night.practice(night)
        store = forge_memory.load(night.sandbox)
        deep = [one for one, entry in store._data.items()
                if entry.get("deep")
                and entry.get("status") == "не нашлось"]
        expect("436-B: оба семейства вне языка молчат раздельно",
               sorted(deep) == sorted(one for one, _ in OUTSIDE),
               "deep-молчания: {}".format(deep))
        disputed = store._data.get(DISPUTED[0])
        expect("436-B: выразимая батарея — честный спор правд "
               "с именами (материал различительной пары)",
               bool(disputed and disputed.get("status") == "пара"
                    and disputed.get("truths")),
               "запись: {}".format(disputed))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_inside_mounts() -> None:
    """C: контроль — выразимая правда монтируется, не копится."""
    folder = isolated_data_dir()
    try:
        state = _state()
        repl_turn(INSIDE, state)
        from agi.core import forge_memory, forge_night

        night = _state()
        line = forge_night.practice(night)
        expect("436-C: правда внутри языка смонтирована ночью "
               "(не «deep»)", line is not None
               and INSIDE_SUBJECT in line,
               "строка: {}".format(line))
        entry_map = dict(forge_memory.load(night.sandbox).silences())
        expect("436-C: выразимый материал не захламляет «deep»",
               INSIDE_SUBJECT not in entry_map,
               "молчания: {}".format(list(entry_map)))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все сцены пробы ДО кода (замер спроса языка)."""
    check_outside_silences()
    check_demand_measure()
    check_inside_mounts()


if __name__ == "__main__":
    run_all()
