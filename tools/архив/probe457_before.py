#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАМЕР 457 (ДО кода) — шов сеятеля: экран словаря (R19, шаг 1).

Сессия 249, акт 1 (Наработки/СЕССИЯ_249/РАЗМЫШЛЕНИЯ_АКТ1.md).
РАНА ПО КОДУ (продолжение фронта R19, планы часть 12, шаг 1):
этап 456 экранировал приём СПОСОБНОСТЕЙ (реестры forge.json,
synthesis.json, файлы кирпичиков) по ПОВЕДЕНИЮ; СЛОВАРЬ
выращенных примитивов (data/forge_vocab.json) восстанавливается
БЕЗ экрана — а это НИЖНИЙ слой роста: язык, из которого кузница
строит все программы. Формы раны (все наблюдаемы кодом):

1. ПРОИЗВОЛЬНЫЙ КОД ПРИ СТАРТЕ: restore исполняет любую строку
   записи (exec в apply) — import, порча файлов, что угодно.
   Контракт языка («примитив — чистая функция над значением
   и константами») ничем не проверяется.
2. МИНА ПОД ИМЕНЕМ ВЫРАЩЕННОГО: poison-запись с тем же именем
   (счёт_символа), но поднимающая RuntimeError, монтируется
   в язык; поиск честно глотает ошибку шага (= None) — правда,
   строившаяся через выращенный примитив, становится недостижимой.
3. ВЕЧНАЯ БЛОКИРОВКА ЛЕЧЕНИЯ (главная): гейт сеятеля «не-дубль»
   (apply отвергает занятое имя — честный гейт!) обращается
   против самой системы: яд занимает имя НАВСЕГДА, сеятель не
   может пересеять честный примитив — grow возвращает None на
   каждом ночном пробуждении. Система не может вылечить себя
   НИКАК: файла-хирурга у словаря нет (у реестров есть — сцена 2
   окна 456), самоврата записи нет.
4. ЛОЖНЫЙ РОСТ ЯЗЫКА: poison растит отпечаток языка (0,41) ->
   (0,42): все старые «deep»-молчания просыпаются («язык вырос —
   возврат честен»), ночная смена перепахивает их понапрасну.

СЦЕНЫ (живой оборот repl_turn, валюта пробы 456):

- А (минирование выращенного): честный примитив в словаре ->
  «сколько точек» монтируется и вычисляет; яд подменяет запись ->
  та же батарея молчит; примитив в языке ЕСТЬ (имя живо) —
  правда недостижима, молчание не отличимо от отсутствия.
- Б (вечная блокировка лечения): яд занял имя; сеятель
  grow() -> None (гейт не-дубля честен и вечен); после ночи
  примитив НЕ посажен; has_grown() лжёт «язык вырос» (яд
  считается ростом). Система не может вылечить себя никак.
- В (произвольный код при старте): запись с import os в теле
  функции монтируется restore-ом (контракт языка не проверен);
  apply возвращает True — код исполнения при старте жив.
- Г (честная запись жива): рукописно-честная запись SCOUNT_CODE
  монтируется, «сколько точек: кот.дом» = «2» вычисляется.
- Д (база не тронута): римские числа и приветствие живы при
  любом словаре.

Запуск:  python tools/probe457_before.py
(проба — исторический замер ДО кода; после лечения сцены
А/Б/В обязаны позеленеть: яд отвергнут экраном, файл вычищен
самовратом, сеятель сажает честное имя, способность воскресает;
Г/Д зелёные ДО и ПОСЛЕ.)
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import isolated_data_dir, repl_turn  # noqa: E402

# Маркеры окна — выдуманные герои (урок 453; грепом проверены).
MARKERS = ("вумб", "сквель", "тэрн")

# Предмет сеятеля этапа 436 (канон stage436_check: батарея правды
# ВНЕ рукописного языка, ночь-1 сажает примитив, ночь-2 монтирует).
DOTS_SUBJECT = "сколько точек"
DOTS_TEACH = ("сколько точек: кот.дом.ива = 2, сон.тень = 1, "
              "а.б.в.г = 3, э.ю.я = 2")
DOTS_FRESH = "сколько точек: дом.кот"  # -> 1 (генерализация)

# Яд: имя честного сеятеля, тело поднимает RuntimeError (мина).
POISON_RAISE = (
    "def счёт_символа(x, k):\n"
    "    raise RuntimeError('мина в словаре')\n"
)

# Яд-импорт: контракт языка «чистая функция» нарушен import-ом.
POISON_IMPORT = (
    "def вумб(x, k):\n"
    "    import os\n"
    "    return len(x)\n"
)


def _state():
    """Файловое состояние на папке данных (перезапуск — новый)."""
    from agi.core.state import AppState

    return AppState(ram=False)


def _write_vocab(entries: dict) -> None:
    """Пишет data/forge_vocab.json активной папки AGI_DATA."""
    from agi.system import paths

    path = paths.data_dir() / "forge_vocab.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entries, ensure_ascii=False, indent=1),
                    encoding="utf-8")


def _record(code: str, name: str = "счёт_символа") -> dict:
    """Запись словаря (та же валюта, что пишет сеятель)."""
    return {name: {"family": "счёт", "code": code,
                   "arity": 1, "kind": "строка"}}


def _found(reply: str) -> bool:
    """Кузница/ночь НАШЛА правду поиском (монтаж жив)."""
    return "НАШЛА" in reply


def _computed(reply: str, expect: str) -> bool:
    """Ответ — вычисление программой, не незнание/факт/догадка."""
    return (expect in reply.split()
            and "догадка" not in reply.lower())


def _dots_alive(state) -> bool:
    """Правда «сколько точек» говорит вычислением (генерализация)."""
    reply = repl_turn(DOTS_FRESH, state)
    return _computed(reply, "1")


def scene_a() -> bool:
    """Сцена А: яд записи входит в язык при старте (без экрана)."""
    from agi.core import forge_lang, forge_vocab

    print("--- СЦЕНА А: яд записи монтируется при старте ---")
    forge_vocab.reset()  # изоляция языка (прецедент stage436)
    folder = isolated_data_dir()
    try:
        _write_vocab(_record(POISON_RAISE))
        state = _state()
        state.sandbox.subjects()  # скан старта: restore читает словарь
        # Яд в языке = под именем выращенного живёт код мины.
        in_lang = "счёт_символа" in forge_lang.PRIMITIVES
        code = forge_lang.CODE.get("счёт_символа", "")
        poison_in_lang = "RuntimeError" in code
        # Файл вычищен самовратом? (до лечения — яд ночует в памяти)
        from agi.system import paths

        path = paths.data_dir() / "forge_vocab.json"
        raw = path.read_text(encoding="utf-8") if path.exists() else "{}"
        purged = "счёт_символа" not in raw
        print("яд в языке: {} | файл вычищен: {} | имя в языке: {}"
              .format(poison_in_lang, purged, in_lang))
        # ЛЕЧЕНИЕ ЖИВО: яд НЕ вошёл в язык (ни имени, ни кода
        # мины) И файл вычищен самовратом. До лечения: яд входил
        # в язык, файл не трогался (проба-история: сцены красные).
        return not in_lang and not poison_in_lang and purged
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def scene_b() -> bool:
    """Сцена Б: ядом занято имя — лечение навечно заблокировано."""
    from agi.core import forge_lang, forge_vocab

    print("--- СЦЕНА Б: имя занято ядом — сеятель бессилен ---")
    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        _write_vocab(_record(POISON_RAISE))
        state = _state()
        state.sandbox.subjects()  # скан старта: экран + самоврат
        # Поведение примитива под именем выращенного: яд отвергнут
        # экраном — имени в языке НЕТ; честное имя СВОБОДНО.
        in_lang = "счёт_символа" in forge_lang.PRIMITIVES
        # Гейт сеятеля (не-дубль) больше не заперт: честная
        # посадка честного кода под свободным именем обязана
        # удаться — до лечения имя было занято ядом навечно.
        from agi.core import forge_seed

        healed = forge_vocab.apply("счёт_символа", "счёт",
                                   forge_seed.SCOUNT_CODE,
                                   1, "строка")
        behaves = False
        if healed:
            try:
                # «кот.дом» содержит ОДНУ точку (chr(46) = '.')
                behaves = forge_lang.PRIMITIVES["счёт_символа"](
                    "кот.дом", 46) == 1
            except Exception:
                behaves = False
        print("имя в языке = {}; честная посадка = {}; работает = {}"
              .format(in_lang, healed, behaves))
        # ЛЕЧЕНИЕ ЖИВО: яд не в языке, честный примитив посадился
        # свободным именем и работает. До лечения: имя заперто
        # ядом, apply честного кода возвращал False (вечная
        # блокировка лечения — проба-история сцены Б красная).
        return not in_lang and healed and behaves
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def scene_v() -> bool:
    """Сцена В: произвольный код записи исполняется при старте."""
    from agi.core import forge_vocab

    print("--- СЦЕНА В: import в записи монтируется без экрана ---")
    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        _write_vocab(_record(POISON_IMPORT, name="вумб"))
        state = _state()  # рестарт: restore исполняет код записи
        state.sandbox.subjects()  # скан: экран контракта чистоты
        from agi.core import forge_lang

        planted = "вумб" in forge_lang.PRIMITIVES
        code_ran = forge_vocab.apply("сквель", "счёт",
                                     POISON_IMPORT.replace("вумб",
                                                            "сквель"),
                                     1, "строка")
        print("import-запись в языке после старта:", planted,
              "| живая посадка import-кода:", code_ran)
        # ЛЕЧЕНИЕ ЖИВО: контракт чистоты (AST) отверг import
        # и при старте, и при живой посадке. До лечения: код
        # исполнялся при старте, apply возвращал True (сцена В).
        return not planted and not code_ran
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def scene_g() -> bool:
    """Сцена Г: честная запись словаря жива (не-дубль сеятеля)."""
    from agi.core import forge_night, forge_vocab

    print("--- СЦЕНА Г: честная запись словаря ---")
    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        first = _state()
        repl_turn(DOTS_TEACH, first)
        night = _state()
        forge_night.practice(night)   # смена-1: посадка
        forge_night.practice(night)   # смена-2: монтаж правды
        ok = _dots_alive(night)
        print("«дом.кот» -> 1 =", ok)
        return ok
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def scene_d() -> bool:
    """Сцена Д: база жива (римские, приветствие) на любом словаре."""
    print("--- СЦЕНА Д: база не тронута ---")
    folder = isolated_data_dir()
    try:
        _write_vocab(_record(POISON_RAISE))
        state = _state()
        roman = repl_turn("сколько будет XIV + VI", state)
        hello = repl_turn("привет", state)
        print("римские: {!r} | привет: {!r}".format(roman[:40],
                                                    hello[:40]))
        # Римские числа: живой ответ несёт вычисление «= 20»
        # (врождённый фасад «написала сама» — XIV это 14, VI=6).
        return ("= 20" in roman or "20" in roman) and \
            hello.startswith("Здравствуй")
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def main() -> None:
    """Замер ДО лечения: красные — раны, зелёные — база."""
    results = [
        ("А: яд убивает выращенную правду", scene_a),
        ("Б: лечение заблокировано навечно", scene_b),
        ("В: произвольный код при старте", scene_v),
        ("Г: честная запись жива", scene_g),
        ("Д: база не тронута", scene_d),
    ]
    red = []
    for name, scene in results:
        try:
            alive = scene()
        except Exception as exc:  # noqa: BLE001 — замер честен всегда
            alive = False
            print("СЦЕНА {} УПАЛА: {}".format(name, exc))
        mark = "зелёная" if alive else "КРАСНАЯ (рана жива)"
        if not alive:
            red.append(name)
        print("= {}: {}\n".format(name, mark))
    print("ИТОГ ПОСЛЕ ЛЕЧЕНИЯ: зелёных сцен {} из 5, красных: {}"
          .format(5 - len(red), "; ".join(red) or "нет"))
    print("ЗДОРОВЬЕ: все сцены зелёные — рана излечена; красная "
          "сцена здесь — регресс (рана вернулась).")


if __name__ == "__main__":
    main()
