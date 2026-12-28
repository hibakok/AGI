# -*- coding: utf-8 -*-
"""Живая проба этапа 458: сеятель многих семейств.

К чему относится: фронт «программа пишет программы» (Наработки/
ЗАДАЧА_программы_из_программ.md); сессии 250–251 (акты —
Наработки/AGI_этап458_в_работе/Наработки/СЕССИЯ_250/ и
СЕССИЯ_251/). Корневая рана (замер ДО кода — сцены А/Б КРАСНЫЕ
живым оборотом): сеятель примитивов (этап 436) выращивал ОДНО
семейство «счёт_символа» с рукописным исходником — правды
семьи «сколько раз X» (счёт слов/подстрок, равных образцу)
«deep»-молчали ВЕЧНО: примитива в языке нет, семя из слова
не берётся. ЛЕЧЕНИЕ — второе семейство «сколько_раз»
с КОНСТАНТОЙ-СТРОКОЙ (шаблон кода + семя-слово из предмета),
шов CONST_KIND (род константы) в языке/поиске/словаре.

СЦЕНЫ (живой оборот repl_turn, файловые состояния, изолированные
папки — валюта пробы 457):

- А (слово-образец): батарея «сколько раз кот» живой встречей
  честно молчит; ночь-1 САЖАЕТ примитив «сколько_раз» (язык
  42 → 43, словарь переживает рестарт); свежий вход «кот дом кот»
  — вычислен программой («2»).
- Б (подстрока): батарея «сколько раз на» — посадка той же семьёй,
  свежий вход «нананан» = «3».
- В (семья 436 жива): «сколько точек» монтируется и вычисляет —
  лечение не сломало старую посадку.
- Г (база не тронута): римские числа и приветствие живы.

МАТЕРИАЛ ПРОБЫ РАЗЛИЧАЕТ ПРАВДЫ (урок 458-4 сессии 250):
пара «кивра = 0» отличает правду «сколько раз кот» от синтезного
двойника «сколько букв к» (у двойника на «кивра» — 1); арифметика
батарей проверена кодом (урок 421) ДО прогона.

Запуск:  python tools/probe458_before.py
(проба — исторический замер ДО кода для сцен А/Б; после лечения
сцены А/Б зелёные: сеятель сажает «сколько_раз» со строковой
константой-образцом, свежие входы вычислены программой;
В/Г зелёные ДО и ПОСЛЕ.)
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
MARKERS = ("кивра", "окорок", "трумб")

# Батареи сцен (живой оборот, естественная речь без ключевых слов).
# МАТЕРИАЛ РАЗЛИЧАЕТ ВСЕ ПРАВДЫ (уроки сессий 250–251, арифметика
# проверена кодом — урок 421): все входы одной формы (3 слова /
# 2 слова — развилки по числу слов и «первому слову» мертвы);
# буквенные двойники убиты («крот»/«окорок» — «к» и «ко» без
# «кот», «бана» — «н» без «на»); подстрочные двойники убиты;
# единственная программа, проходящая материал, — сама правда.
WORD_SUBJECT = "сколько раз кот"
WORD_TEACH = ("сколько раз кот: кот кот дом = 2, дом кот кот = 2, "
              "кот дом кот = 2, кот кот кот = 3, крот кот дом = 1, "
              "дом дом дом = 0, окорок кот дом = 1")
WORD_FRESH = "сколько раз кот: кот дом кот"  # -> 2 (генерализация)

SUBSTR_SUBJECT = "сколько раз на"
SUBSTR_TEACH = ("сколько раз на: нана кот = 2, кот нана = 2, "
                "нана нана = 4, банан кот = 1, кот кот = 0, "
                "бана бана = 2")
SUBSTR_FRESH = "сколько раз на: нананан"  # -> 3

# Контроль семьи 436 (канон stage436_check).
DOTS_TEACH = ("сколько точек: кот.дом.ива = 2, сон.тень = 1, "
              "а.б.в.г = 3, э.ю.я = 2")
DOTS_FRESH = "сколько точек: дом.кот"  # -> 1


def _state():
    """Файловое состояние на своей папке данных (валюта пробы 457)."""
    from agi.core.state import AppState

    return AppState(ram=False)


def _night(state) -> str:
    """Ночная смена (глубокий поиск + посев)."""
    from agi.core import forge_night

    return forge_night.practice(state) or ""


def _computed(reply: str, expect: str) -> bool:
    """Ответ — вычисление программой, не незнание/факт/догадка."""
    return (expect in reply.split()
            and "догадка" not in reply.lower()
            and "нечего" not in reply.lower())


def _grown(state) -> bool:
    """Примитив семьи «сколько_раз» посажен в живой язык.

    Ночь-1 сама зовёт посев (practice → grow): повторный grow()
    после смены честно отвергает ДУБЛЬ (примитив уже в языке —
    «уже посажено», не вторая посадка). Факт проверки — сам язык:
    имя примитива живо в PRIMITIVES (посадка пережила смену).
    """
    from agi.core import forge_lang, forge_seed

    return forge_seed.WPRIM_NAME in forge_lang.PRIMITIVES


def _teach_and_night(state, teach: str, subject: str):
    """Учение батареей + ночь-посев; возвращает баннер ночи."""
    reply = repl_turn(teach, state)
    print("живая батарея:", reply.splitlines()[0][:80])
    banner = _night(state)
    print("ночь-1 (баннер):", banner.splitlines()[0][:90] if banner else "")
    # Ночь-2: глубокий поиск с новым примитивом монтирует правду.
    banner2 = _night(state)
    print("ночь-2 (баннер):", banner2.splitlines()[0][:90] if banner2 else "")
    return banner, banner2


def scene_a() -> bool:
    """Сцена А: слово-образец — посадка семьи, правда вычислена."""
    from agi.core import forge_vocab

    print("--- СЦЕНА А: «сколько раз кот» ---")
    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        state = _state()
        _teach_and_night(state, WORD_TEACH, WORD_SUBJECT)
        grown = _grown(state)
        print("примитив в языке:", grown)
        fresh = repl_turn(WORD_FRESH, state)
        print("свежий вход:", fresh[:70])
        # Словарь переживает рестарт (посадка в файле).
        forge_vocab.reset()
        fresh2 = repl_turn(WORD_FRESH, state)
        print("после рестарта:", fresh2[:70])
        return bool(grown) and _computed(fresh, "2") \
            and _computed(fresh2, "2")
    finally:
        os.environ.pop("AGI_DATA", None)
        shutil.rmtree(folder, ignore_errors=True)


def scene_b() -> bool:
    """Сцена Б: подстрока-образец — посадка, правда вычислена."""
    from agi.core import forge_vocab

    print("--- СЦЕНА Б: «сколько раз на» ---")
    forge_vocab.reset()
    folder = isolated_data_dir()
    try:
        state = _state()
        _teach_and_night(state, SUBSTR_TEACH, SUBSTR_SUBJECT)
        grown = _grown(state)
        print("примитив в языке:", grown)
        fresh = repl_turn(SUBSTR_FRESH, state)
        print("свежий вход:", fresh[:70])
        return bool(grown) and _computed(fresh, "3")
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
