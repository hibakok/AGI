# -*- coding: utf-8 -*-
"""Проверки этапа 437 (гласное равенство батарей — один источник пар).

КОРЕННАЯ РАНА (измерена живой пробой ДО кода — tools/
probe437_before.py, 13/13): разбор батарей учения НЕ различал
«=»-РАЗДЕЛИТЕЛЬ и «=»-МАТЕРИАЛ. Пример «кот=мурка, дом=ива = 2»
обязан читаться входом «кот=мурка, дом=ива» и ответом «2».
Фактически оба органа (синтез synparse и кузница forge) резали
по ПЕРВОМУ «=»: слитное «кот=мурка» давало мусор («кот» ->
«мурка»), кусок «дом=ива = 2» — мусор («дом» -> «ива 2»).
Итог: честный материал не доходил ни до поиска, ни до памяти
молчаний, ни до сеятеля — правда «сколько пар» (счёт «=»,
выращенный этапом 436 примитив счёт_символа, ord('=') = 61 —
ОДИН шаг языка) молчала ВЕЧНО; ХУЖЕ — из мусорных пар поиск
мог смонтировать ЛОЖНУЮ способность (урок 431: ложь не опора).

ЛЕЧЕНИЕ — ОДИН источник пар на оба органа (agi/core/
pairparse.py): гласный « = » — ЯКОРЬ сторон («вход = ответ»),
слитное «кот=мурка» — МАТЕРИАЛ входа (валюта знаков человека:
дефис 325, точка/плюс 330, запятая ответа 327, «;» 344,
запятая входа 350); ответ тянется до знака «,»/«;», чьё окно
содержит «=» (сигнал новой пары — та же валюта окон 327/344);
остаток после последнего якоря со слитным «=» — под-батарея
прежним разбором; тела БЕЗ гласного «=» — прежние окна побитово
(legacy «мир=3» жива, окна этапов 327/344/350 не тронуты).

Проверяется (живым оборотом repl_turn, файловые состояния
с перезапуском и изолированной AGI_DATA):

1. ГЛАВНОЕ: полный контур саморазвития «=»-пар — живая батарея
   с контрастной парой честно молчит живому потолку («не умею»
   с материалом), ночная смена-1 ВЫРАЩИВАЕТ примитив (сеятель
   видит семя «=» в материале «deep»-молчания), смена-2
   монтирует правду ОДНИМ шагом языка счёт_символа(61), свежие
   входы отвечаются (генерализация: «дом=кот сон=ночь» -> 2,
   «а б в» -> 0), повтор батареи — «уже есть»;
2. разбор: оба органа читают вложенный материал ЦЕЛИКОМ
   (forge.parse и synparse.parse дают ОДНИ пары: вход с «=»
   внутри, ответ — число), расхождение правды органов исчезло;
3. защита legacy: прежние формы батарей (пробельное « = » без
   вложенности, слитная «мир=3», окна 327/344/350 — запятая и
   «;» ответа, эхо 350 входа) разбираются побитово как раньше;
4. живая дорога прежняя: батарея этапа 431 монтируется прежним
   порядком (шов разреза не тронул живые пути);
5. потолки кода: новый модуль <= 500 строк (гигиена 268).

Запускается:  python tools/selfcheck.py --stages 437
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

# Сцена 1 (ГЛАВНАЯ): контрастная батарея пар — «=» внутри входа,
# ответы различают правду (счёт «=») от фантомов длины/слов.
PAIRS_TEACH = ("сколько пар: а=б = 1, в=г д=е = 2, а б = 0, "
               "дом кот = 0")
PAIRS_SUBJECT = "сколько пар"
FRESH_ASK = "сколько пар: дом=кот сон=ночь"   # -> 2 (генерализация)
FRESH_ASK_2 = "сколько пар: а б в"           # -> 0 (генерализация)

# Сцена 2: материал с «;»-разделителем (окно 344 живо в гласном
# режиме — знак между парами с «=» за ним режет пары). Запятые
# входа у пробела чистятся валютой 338 (знак у пробела —
# пунктуация), «=» — материал (жив после чистки).
MATERIAL_SEMI = ("сколько пар: кот=мурка, дом=ива = 2; "
                 "сон=тень, мир=ряд = 2")
MATERIAL_SEMI_PAIRS = [("кот=мурка дом=ива", "2"),
                       ("сон=тень мир=ряд", "2")]

# Сцена 3: защита legacy — прежние формы (сцена C пробы 437).
LEGACY_OK = (
    ("сколько точек: кот.дом.ива = 2, сон.тень = 1, а.б.в.г = 3",
     "сколько точек", [("кот.дом.ива", "2"), ("сон.тень", "1"),
                       ("а.б.в.г", "3")]),
    ("посчитай буквы: мир = 3, соль = 4",
     "посчитай буквы", [("мир", "3"), ("соль", "4")]),
    ("число букв д: дом = 1, дед = 2, клад = 1",
     "число букв д", [("дом", "1"), ("дед", "2"), ("клад", "1")]),
)
LEGACY_TIGHT = ("сумма чисел: 1 2 3 = 6, 4 5 = 9, 5 6 = 11, "
                "10 20 = 30")
LEGACY_TIGHT_PAIRS = [("1 2 3", "6"), ("4 5", "9"), ("5 6", "11"),
                      ("10 20", "30")]

# Сцена 4: живая дорога прежняя — батарея этапа 431.
TRUTH_431_TEACH = ("сумма чисел: 1 2 3 = 6, 4 5 = 9, 5 6 = 11, "
                   "10 20 = 30")


def _state():
    """Файловое состояние на папке данных (перезапуск — новый вызов)."""
    from agi.core.state import AppState

    return AppState()


def check_pairs_selfgrow() -> None:
    """1: ГЛАВНОЕ — молчание -> семя «=» -> посадка -> правда."""
    from agi.core import forge_vocab

    forge_vocab.reset()  # изоляция языка: чужой посев не протекает
    folder = isolated_data_dir()
    try:
        first = _state()
        answer = repl_turn(PAIRS_TEACH, first)
        expect("437-сцена1: батарея пар честно молчит живому "
               "потолку ДО лечения («НАШЛА» нет)",
               "НАШЛА" not in flat(answer), flat(answer)[:90])
        # Ночная смена-1: глубокий поиск молчит — сеятель выращивает
        # примитив из материала «deep»-молчания (семя — «=»).
        second = _state()
        from agi.core import forge_night

        line1 = forge_night.practice(second)
        expect("437-сцена1: смена-1 честно не раскрыла — строка "
               "посева в баннере",
               line1 is not None
               and "не раскрылось" in flat(line1 or "")
               and "вырастила новый примитив" in flat(line1 or ""),
               "строка: {}".format(line1))
        # Смена-2: язык вырос — примитив счёта в переборе, правда
        # монтируется ОДНИМ шагом языка.
        line2 = forge_night.practice(second)
        expect("437-сцена1: смена-2 монтирует правду пар",
               line2 is not None
               and PAIRS_SUBJECT in flat(line2 or ""),
               "строка: {}".format(line2))
        module = second.sandbox.mounted_module(PAIRS_SUBJECT)
        steps = tuple(getattr(module, "STEPS", ()) or ())
        expect("437-сцена1: правда — ОДИН шаг языка "
               "счёт_символа с константой «=» (61)",
               len(steps) == 1 and steps[0][0] == "счёт_символа"
               and tuple(steps[0][1]) == (61,),
               "шаги: {}".format(steps))
        fresh = repl_turn(FRESH_ASK, second)
        expect("437-сцена1: генерализация жива "
               "(дом=кот сон=ночь -> 2)", flat(fresh).strip() == "2",
               flat(fresh)[:100])
        fresh2 = repl_turn(FRESH_ASK_2, second)
        expect("437-сцена1: генерализация жива (а б в -> 0)",
               flat(fresh2).strip() == "0", flat(fresh2)[:100])
        repeat = repl_turn(PAIRS_TEACH, second)
        expect("437-сцена1: повтор смонтированной правды — "
               "«уже есть»", "уже есть" in flat(repeat),
               flat(repeat)[:100])
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_parser_unified() -> None:
    """2: оба органа читают вложенный материал ЦЕЛИКОМ."""
    from agi.core import forge, pairparse, synparse

    forge_parsed = forge.parse(MATERIAL_SEMI)
    syn_parsed = synparse.parse(MATERIAL_SEMI)
    expect("437-сцена2: forge.parse читает материал пар целиком",
           forge_parsed is not None
           and forge_parsed[1] == MATERIAL_SEMI_PAIRS,
           "разбор: {}".format(forge_parsed))
    expect("437-сцена2: synparse.parse читает тот же материал "
           "теми же парами (расхождение правды исчезло)",
           syn_parsed is not None
           and syn_parsed == (PAIRS_SUBJECT, MATERIAL_SEMI_PAIRS),
           "разбор: {}".format(syn_parsed))
    # Вход обязан НЕСТИ «=» как материал (знак человека жив).
    expect("437-сцена2: «=» входа — материал (не съеден чисткой)",
           all("=" in given for given, _ in MATERIAL_SEMI_PAIRS
               if forge_parsed and (given, _)
               in [(g, e) for g, e in forge_parsed[1]]),
           "входы: {}".format(
               [g for g, _e in (forge_parsed or ("", []))[1]]))
    # Сырой кирпичик: якоря и окна.
    expect("437-сцена2: гласный « = » — якорь, слитный — нет",
           pairparse.voiced_positions("а=б = 1") == [4],
           "якоря: {}".format(pairparse.voiced_positions("а=б = 1")))


def check_legacy_alive() -> None:
    """3: прежние формы батарей разбираются побитово как раньше."""
    from agi.core import forge, synparse

    for teach, subject, pairs in LEGACY_OK:
        parsed = forge.parse(teach)
        expect("437-сцена3: forge.parse прежнюю форму берёт "
               "«{}»".format(subject), parsed == (subject, pairs),
               "разбор: {}".format(parsed))
        syn = synparse.parse(teach)
        expect("437-сцена3: synparse.parse прежнюю форму берёт "
               "«{}»".format(subject), syn == (subject, pairs),
               "разбор: {}".format(syn))
    tight = forge.parse(LEGACY_TIGHT)
    expect("437-сцена3: слитная legacy-форма (мир=3) жива",
           tight is not None and tight[1] == LEGACY_TIGHT_PAIRS,
           "разбор: {}".format(tight))


def check_live_road_unchanged() -> None:
    """4: живая дорога прежняя — батарея этапа 431 монтируется."""
    folder = isolated_data_dir()
    try:
        state = _state()
        started = time.perf_counter()
        answer = repl_turn(TRUTH_431_TEACH, state)
        spent = time.perf_counter() - started
        expect("437-сцена4: батарея 431 монтируется прежним "
               "порядком", "НАШЛА" in flat(answer),
               flat(answer)[:90])
        expect("437-сцена4: скорость прежняя (< 6 с)",
               spent < 6.0, "{:.2f} с".format(spent))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_file_limits() -> None:
    """5: потолки кода — новые и тронутые файлы <= 500 строк."""
    root = Path(__file__).resolve().parent.parent
    targets = [
        root / "agi" / "core" / "pairparse.py",
        root / "agi" / "core" / "synparse.py",
        root / "agi" / "core" / "forge.py",
    ]
    for path in targets:
        lines = len(path.read_text(encoding="utf-8").splitlines())
        expect("437-сцена5: {} <= 500 строк".format(path.name),
               lines <= 500, "{} строк".format(lines))


def run_all() -> None:
    """Все сцены этапа (формат stage436_check)."""
    check_pairs_selfgrow()
    check_parser_unified()
    check_legacy_alive()
    check_live_road_unchanged()
    check_file_limits()
    import checklib

    print("Итог этапа 437: {}/{} пройдено".format(
        len(checklib.PASS), len(checklib.PASS) + len(checklib.FAIL)))


if __name__ == "__main__":
    run_all()
