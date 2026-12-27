# -*- coding: utf-8 -*-
"""Живая проба ДО кода этапа 458: сеятель многих семейств.

К чему относится: фронт «программа пишет программы» (Наработки/
ЗАДАЧА_программы_из_программ.md); сессия 250 (Наработки/
СЕССИЯ_250/РАЗМЫШЛЕНИЯ_АКТ1/2.md). Корневая рана: сеятель
примитивов (этап 436) выращивает ОДНО семейство «счёт_символа»
с рукописным исходником SCOUNT_CODE — правды других сигнатур
(«сколько раз <слово>»: счёт слов, равных образцу, и счёт
вхождений подстроки) «deep»-молчат ВЕЧНО: примитива в языке
нет, семя из такого материала не выбирается (forge_seed.
_candidate берёт только счёт не-буквенного символа).

СЦЕНЫ (живой оборот repl_turn, файловые состояния, изолированные
папки — валюта пробы 457):

- А (слово-образец): батарея «сколько раз кот» живой встречей
  честно молчит; ночь-1 не раскрывает; сеятель grow() = None;
  свежий вход «кот дом кот» — честное незнание. Правды НЕТ
  и не будет — язык не растёт на этом материале.
- Б (подстрока): батарея «сколько раз на» — та же картина
  (подстрока-образец, двойники спорят или молчат).
- В (семья 436 жива): «сколько точек» монтируется и вычисляет —
  лечение не имеет права сломать старую посадку.
- Г (база не тронута): римские числа и приветствие живы.

Запуск:  python tools/probe458_before.py
(проба — исторический замер ДО кода; после лечения сцены А/Б
обязаны позеленеть: сеятель сажает «сколько_раз» со строковой
константой-образцом, ночь-2 монтирует правду, свежий вход
вычислен программой; В/Г зелёные ДО и ПОСЛЕ.)
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import isolated_data_dir, repl_turn  # noqa: E402

# Маркеры окна — выдуманные герои (урок 453; грепом проверены
# по коду программы и чужим проверкам: не встречаются).
MARKERS = ("норв", "шорк", "кивра")

# Батареи сцен (живой оборот, естественная речь без ключевых слов).
WORD_SUBJECT = "сколько раз кот"
WORD_TEACH = ("сколько раз кот: кот кот дом = 2, кот = 1, "
              "дом кот = 1, кот кот кот = 3")
WORD_FRESH = "сколько раз кот: кот дом кот"  # -> 2 (генерализация)

SUBSTR_SUBJECT = "сколько раз на"
SUBSTR_TEACH = ("сколько раз на: нанан = 2, на = 1, "
                "банан = 1, нан = 2")

# Контроль семьи 436 (канон stage436_check).
DOTS_TEACH = ("сколько точек: кот.дом.ива = 2, сон.тень = 1, "
              "а.б.в.г = 3, э.ю.я = 2")
DOTS_FRESH = "сколько точек: дом.кот"  # -> 1


def _state():
    """Файловое состояние на своей папке данных (валюта пробы 457)."""
    from agi.core.state import AppState

    return AppState(ram=False)


def _grow(state) -> bool:
    """Сеятель выращивает примитив из молчаний (кандидат в язык)."""
    from agi.core import forge_seed

    return forge_seed.grow(state) is not None


def _night(state) -> str:
    """Ночная смена (глубокий поиск + посев)."""
    from agi.core import forge_night

    return forge_night.practice(state) or ""


def _computed(reply: str, expect: str) -> bool:
    """Ответ — вычисление программой, не незнание/факт/догадка."""
    return (expect in reply.split()
            and "догадка" not in reply.lower()
            and "нечего" not in reply.lower())


def scene_a() -> bool:
    """Сцена А: слово-образец — правды нет, сеятель молчит."""
    from agi.core import forge_vocab

    print("--- СЦЕНА А: «сколько раз кот» — правды нет ---")
    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        state = _state()
        reply = repl_turn(WORD_TEACH, state)
        print("живая батарея:", reply.splitlines()[0][:80])
        night1 = _night(state)
        print("ночь-1:", night1.splitlines()[0][:70] if night1 else "")
        grown = _grow(state)
        print("grow():", grown)
        fresh = repl_turn(WORD_FRESH, state)
        print("свежий вход:", fresh[:70])
        # ДО: правды нет, семени нет. ПОСЛЕ (после лечения,
        # эта же проба позеленеет): grow() = True, ночь-2
        # монтирует правду, «кот дом кот» = «2» вычислен.
        return grown and _computed(fresh, "2")
    finally:
        os.environ.pop("AGI_DATA", None)
        shutil.rmtree(folder, ignore_errors=True)


def scene_b() -> bool:
    """Сцена Б: подстрока-образец — правды нет, сеятель молчит."""
    from agi.core import forge_vocab

    print("--- СЦЕНА Б: «сколько раз на» — правды нет ---")
    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        state = _state()
        reply = repl_turn(SUBSTR_TEACH, state)
        print("живая батарея:", reply.splitlines()[0][:80])
        night1 = _night(state)
        print("ночь-1:", night1.splitlines()[0][:70] if night1 else "")
        grown = _grow(state)
        print("grow():", grown)
        fresh = repl_turn("сколько раз на: нананан", state)
        print("свежий вход:", fresh[:70])
        # ПОСЛЕ лечения: прим посажен, правда смонтирована,
        # «нананан» = «3» вычислен программой.
        return grown and _computed(fresh, "3")
    finally:
        os.environ.pop("AGI_DATA", None)
        shutil.rmtree(folder, ignore_errors=True)


def scene_v() -> bool:
    """Сцена В: семья 436 жива (старая посадка не сломана)."""
    from agi.core import forge_vocab

    print("--- СЦЕНА В: «сколько точек» (семья 436) ---")
    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        state = _state()
        repl_turn(DOTS_TEACH, state)
        _night(state)   # смена-1: посадка
        _night(state)   # смена-2: монтаж правды
        reply = repl_turn(DOTS_FRESH, state)
        print("«дом.кот» -> 1:", _computed(reply, "1"),
              "| ответ:", reply[:60])
        return _computed(reply, "1")
    finally:
        os.environ.pop("AGI_DATA", None)
        shutil.rmtree(folder, ignore_errors=True)


def scene_g() -> bool:
    """Сцена Г: база не тронута (римские/приветствие живы)."""
    from agi.core import forge_vocab

    print("--- СЦЕНА Г: база жива ---")
    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        state = _state()
        roman = repl_turn("сколько будет XIV + VI", state)
        hello = repl_turn("привет", state)
        print("римские:", roman.strip()[:40], "| приветствие:",
              hello.strip()[:40])
        return ("= 20" in roman or "20" in roman.split()) and \
            hello.startswith("Здравствуй")
    finally:
        os.environ.pop("AGI_DATA", None)
        shutil.rmtree(folder, ignore_errors=True)


def main() -> None:
    results = [
        ("А слово-образец", scene_a()),
        ("Б подстрока", scene_b()),
        ("В семья 436", scene_v()),
        ("Г база", scene_g()),
    ]
    print()
    for name, ok in results:
        print("[{}{}] {}".format("+" if ok else "-", name,
                                 "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ"))
    bad = [name for name, ok in results if not ok]
    print()
    print("ИТОГ: {} из {} сцен зелёные{}".format(
        len(results) - len(bad), len(results),
        " — рана жива" if bad else ""))


if __name__ == "__main__":
    main()
