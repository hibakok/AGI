# -*- coding: utf-8 -*-
"""Живая проба ДО кода этапа 432: молчание, которое никто не атакует.

К чему относится: ступень R20 «Рекурсивное самоулучшение» (этаж 7),
фронт «генеральный синтез» (Наработки/ЗАДАЧА_генеральный_синтез.md,
остаток шага 5: мета-поиск из накопленных молчаний — «материал
следующей сессии»).

КОРЕННАЯ РАНА (измеряется этой пробой ДО кода): орган общего роста
способностей — кузница — ПОЛНОСТЬЮ реактивен. Между встречами
программа растёт только в закрытых мирах (автономная практика,
этап 213) и перечитывает прошлое (консолидация, репетиция); её
главный орган роста пробуждается ТОЛЬКО живой репликой. Молчания
кузницы (честные «не умею» с материалом) копятся в памяти поиска
(этап 429), но НИКТО не возвращается к ним сам: требование цели 6
(«саморазвитие без человека») для органа общих способностей не
исполняется вовсе.

Рана ГЛУБЖЕ бюджета (разведка — tools/explore432_budget.py): молчание
бывает ПРЕДЕЛОМ БЮДЖЕТА, а не языка. Батарея пятишаговой правды
(«сумма первых двух чисел по возрастанию»: числа -> сортировка ->
взять 2 -> сумма -> к_строке) живому потолку (глубина 4) невыразима,
а глубокому поиску (глубина +1, луч ×16) находится за ~3 с. Материал
ждёт между встречами — и никогда не дождётся исполнителя.

Сцены пробы (живой оборот repl_turn; ОЗУ- и файл-состояния):

- A: живое молчание — батарея пятишаговой правды учится живой
  репликой, кузница честно отказывает, молчание с материалом
  записано (память поиска жива); вторая батарея («сумма длин слов
  больше двух букв») молчит тем же порядком через шов отказа
  синтеза — молчания копятся с ОБЕИХ дорог;
- B: рана бюджета — оба молчания ГЛУБОКИМ поиском находятся
  («ок»): молчание — предел бюджета, не языка (доказательство,
  что возвращаться ЕСТЬ зачем);
- C: рана автономности — «между встречами» (перезапуск с той же
  папкой данных) молчание переживает рестарт, но никто к нему
  не возвращается: способности нет, роста нет, баннер молчит;
- D: спрос живой встречи растёт только от человека — повторная
  просьба после перезапуска снова отказ (счётчик спроса +1),
  хоть правда и была выразима всё это время.

Запускается:  python tools/probe432_before.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, flat, repl_turn  # noqa: E402

# Батареи разведки (победители tools/explore432_budget.py): живое
# молчание + глубокая правда. Первая — чистый материал кузницы
# (числа: синтез его разбором не берёт вовсе); вторая приходит
# к молчанию через шов отказа синтеза (мир строк синтеза богаче,
# но композицию фильтр-карта-свёртка он не собирает).
SUBJECT = "сумма первых двух чисел по возрастанию"
TEACH = ("сумма первых двух чисел по возрастанию: 1 2 3 4 = 3, "
         "5 2 7 1 = 3, 9 8 6 4 = 10, 10 3 6 2 = 5, 7 4 3 5 = 7")
ASK = "{}: 4 8 15".format(SUBJECT)
OTHER_SUBJECT = "сумма длин слов больше двух букв"
OTHER_TEACH = ("сумма длин слов больше двух букв: кот домище а = 9, "
               "уж сон ярко = 7, и око дом = 6, я уж ток = 3, "
               "оса мёд сено = 10")


def _deep_find(subject, pairs):
    """Глубокий поиск (глубина +1, луч ×16) — доказательство
    выразимости правды языком (разведка, не живой бюджет)."""
    from agi.core import forge_rank, forge_search

    saved = (forge_search.MAX_DEPTH, forge_search.BEAM,
             forge_rank.BEAM)
    try:
        forge_search.MAX_DEPTH += 1
        forge_search.BEAM *= 16
        forge_rank.BEAM *= 16
        return forge_search.find(subject, pairs)
    finally:
        (forge_search.MAX_DEPTH, forge_search.BEAM,
         forge_rank.BEAM) = saved


def main() -> int:
    """Прогон сцен пробы; печать честных падений раны ДО кода."""
    # ---- Сцена A: живое молчание (батареи честно отказаны) ----
    from agi.core import forge_memory
    from agi.core.state import AppState

    state = AppState(ram=True)
    answer = repl_turn(TEACH, state)
    silent = "НАШЛА" not in flat(answer)
    expect("A: живая батарея пятишаговой правды — честное молчание",
           silent, flat(answer)[:120])
    memory = forge_memory.load(state.sandbox)
    entry = memory._data.get(SUBJECT)
    expect("A: молчание записано с материалом (память поиска жива)",
           isinstance(entry, dict) and entry.get("status") == "не нашлось"
           and entry.get("examples"),
           "status={}".format((entry or {}).get("status")))
    other = repl_turn(OTHER_TEACH, state)
    other_entry = memory._data.get(OTHER_SUBJECT)
    expect("A: вторая батарея молчит тем же порядком (шов отказа "
           "синтеза)", "НАШЛА" not in flat(other)
           and isinstance(other_entry, dict)
           and other_entry.get("status") == "не нашлось",
           flat(other)[:100])

    # ---- Сцена B: рана бюджета — правда выразима, потолок мал ----
    pairs = [(given, expected) for given, expected
             in entry["examples"]]
    status, _payload = _deep_find(SUBJECT, pairs)
    expect("B: глубокий поиск находит правду (предел бюджета, "
           "не языка)", status == "ок", "статус = {}".format(status))
    other_pairs = [(given, expected) for given, expected
                   in other_entry["examples"]]
    other_status, _p = _deep_find(OTHER_SUBJECT, other_pairs)
    expect("B: и второе молчание глубоко находимо",
           other_status == "ок", "статус = {}".format(other_status))

    # ---- Сцена C: «между встречами» никто не возвращается ----
    folder = tempfile.mkdtemp(prefix="agi_probe432_")
    os.environ["AGI_DATA"] = folder
    try:
        first = AppState()
        repl_turn(TEACH, first)
        # Перезапуск: новое состояние на той же папке данных —
        # «пока вас не было» программа обязана расти сама.
        second = AppState()
        from agi.core import forge_grow

        lived = forge_grow.restore(second.sandbox)
        expect("C: молчание пережило перезапуск (материал жив)",
               lived >= 1, "молчаний после рестарта: {}".format(lived))
        grown_before = None
        try:
            # РОСТ между встречами: исполнитель молчаний кузницы.
            from agi.core import forge_night  # noqa: F401

            grown_before = forge_night
        except ImportError:
            grown_before = None
        expect("C: исполнитель ночной смены существует (модуль "
               "возврата к молчаниям)", grown_before is not None,
               "agi/core/forge_night.py отсутствует — орган роста "
               "спит между встречами")
        if grown_before is not None:
            line = forge_night.practice(second)
            expect("C: ночная смена монтирует правду молчания",
                   line is not None and SUBJECT in line,
                   "строка смены: {}".format(line))
        answer = repl_turn(ASK, second)
        expect("C: после «между встречами» способность жива "
               "(без человека)", "12" in flat(answer),
               flat(answer)[:120])
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)

    # ---- Сцена D: спрос растёт только от человека ----
    folder = tempfile.mkdtemp(prefix="agi_probe432_")
    os.environ["AGI_DATA"] = folder
    try:
        state = AppState()
        repl_turn(TEACH, state)
        before = forge_memory.load(state.sandbox).asked(SUBJECT)
        repl_turn(TEACH, state)  # повторная живая просьба
        after = forge_memory.load(state.sandbox).asked(SUBJECT)
        expect("D: повторная просьба человека — спрос растёт "
               "(кто, кроме человека, растит орган?)", after == before + 1,
               "спрос: {} -> {}".format(before, after))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)

    from checklib import FAIL

    print("\nПроба ДО кода: падений — {} (рана жива: орган роста "
          "спит между встречами)".format(len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
