# -*- coding: utf-8 -*-
"""РАНА 413 — проба ДО кода (задача «программа пишет программы»,
Наработки/ЗАДАЧА_программы_из_программ.md, раздел «РАНА 413»).

Замер сессии 208 (найдена на СВОЕЙ опечатке): батарея из ДВУХ пар
«сосчитай все буквы о в фразе: молоко море = 4, дом = 0» монтирует
ДЕРЕВО «если одинаковые последние → (число заглавных), иначе →
(длины слов → меньшее)» — применение ВРЁТ живым оборотом: «молоко»
-> 0 при правде 3, «осётр море» -> 4 при правде 1.

МЕХАНИЗМ (по коду): два примера делятся ЛЮБЫМ различающим
предикатом 1-на-сторону; каждая сторона дерева — линейная
подгонка на ОДНОЙ паре (та самая недоопределённость «семья на
одном примере», от которой семьи честно отказывают MIN_EXAMPLES=2,
а дерево — нет).

СЦЕНЫ (каждая — свой замер, живой код без изменений):

А. ЛОЖЬ ЖИВАЯ: опечатанная батарея 2 пары монтирует дерево,
   применение на свежих входах врёт (замер раны, «до»);
Б. ЧЕСТНОЕ ДЕРЕВО 164: батарея «кот кот = КОТ КОТ, кот пес =
   сеп ток» монтирует честное дерево (заморожено stage164_check);
   ПОДБОРКА: то же дерево на батарее 2-на-сторону (4 пары) —
   правда НЕ меняется (правда честного дерева не зависит от
   числа пар — отличие от лжи);
В. ДЕРЕВО 4-на-сторону честно живо (граница лечения: честные
   деревья с материалом не режутся);
Г. ЛИНЕЙНЫЙ ПОИСК не тронут: «длина» на «мир = 3, соль = 4»
   находится, как раньше (гейт — только про деревья).

ЗАПУСК:  python tools/probe413_before.py
Проба пишет текст в stdout, состояние RAM (без записи данных).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402


def scene_a_lie_is_alive() -> None:
    """А: опечатанная батарея монтирует лживое дерево (рана жива)."""
    from agi.core import synbranch, synthesis
    from agi.core.state import AppState

    examples = [("молоко море", "4"), ("дом", "0")]
    vocab = synthesis.vocabulary(AppState(ram=True))
    program = synbranch.search(examples, vocab)
    expect("рана 413 А: дерево на двух примерах монтируется",
           program is not None and synbranch.is_branching(program),
           synbranch.describe(program) if program else "нет")
    # Применение на свежих входах ВРЁТ (замер раны сессии 208):
    # правда «молоко» = 3 (три буквы «о»), дерево отвечает 0.
    got = synbranch.apply(program, "молоко") if program else None
    expect("рана 413 А: применение врёт живым оборотом",
           got == "0", "молоко -> {} (правда 3)".format(got))


def scene_b_honest_164() -> None:
    """Б: честное дерево 164 живо (заморожено stage164_check)."""
    from agi.core import synbranch, synthesis
    from agi.core.state import AppState

    vocab = synthesis.vocabulary(AppState(ram=True))
    program = synbranch.search(
        [("кот кот", "КОТ КОТ"), ("кот пес", "сеп ток")], vocab)
    ok = program is not None and all(
        synbranch.apply(program, given) == expected
        for given, expected in [("кот кот", "КОТ КОТ"),
                                ("кот пес", "сеп ток"),
                                ("гроза гроза", "ГРОЗА ГРОЗА"),
                                ("зима лето", "отел амиз")])
    expect("рана 413 Б: честное дерево 164 живо (2 примера)", ok,
           synbranch.describe(program) if program else "нет")
    # Правда честного дерева НЕ зависит от числа пар: батарея
    # 2-на-сторону (4 пары) монтирует ТО ЖЕ дерево.
    four = synbranch.search(
        [("кот кот", "КОТ КОТ"), ("пес пес", "ПЕС ПЕС"),
         ("кот пес", "сеп ток"), ("зима лето", "отел амиз")], vocab)
    expect("рана 413 Б: правда честного дерева не зависит от пар",
           four is not None and synbranch.describe(four)
           == synbranch.describe(program),
           synbranch.describe(four) if four else "нет")


def scene_c_four_per_side() -> None:
    """В: дерево 4-на-сторону честно живо (граница лечения)."""
    from agi.core import synbranch, synthesis
    from agi.core.state import AppState

    vocab = synthesis.vocabulary(AppState(ram=True))
    program = synbranch.search(
        [("кот кот", "КОТ КОТ"), ("пес пес", "ПЕС ПЕС"),
         ("кот пес", "сеп ток"), ("дом кот", "ток мод")], vocab)
    ok = program is not None and all(
        synbranch.apply(program, given) == expected
        for given, expected in [("кот кот", "КОТ КОТ"),
                                ("пес пес", "ПЕС ПЕС"),
                                ("кот пес", "сеп ток"),
                                ("дом кот", "ток мод"),
                                ("гроза гроза", "ГРОЗА ГРОЗА")])
    expect("рана 413 В: дерево 4-на-сторону честно живо", ok,
           synbranch.describe(program) if program else "нет")


def scene_d_linear_untouched() -> None:
    """Г: линейный поиск не тронут (гейт — только про деревья)."""
    from agi.core import synthesis

    expect("рана 413 Г: линейный поиск прежний",
           synthesis.search([("мир", "3"), ("соль", "4")])
           == ("длина",), "«длина» находится, как раньше")


def scene_e_live_lie() -> None:
    """Д: живой оборот — ложь дерева в диалоге (до лечения)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    taught = repl_turn("сосчитай все буквы о в фразе: "
                       "молоко море = 4, дом = 0", state)
    expect("рана 413 Д: живое учение приняло ложное дерево",
           "НАШЛА" in taught, taught.splitlines()[0])
    used = repl_turn("сосчитай все буквы о в фразе: молоко", state)
    expect("рана 413 Д: применение врёт в живом диалоге",
           used.strip() == "0", used)


def main() -> None:
    """Все сцены пробы — по порядку."""
    scene_a_lie_is_alive()
    scene_b_honest_164()
    scene_c_four_per_side()
    scene_d_linear_untouched()
    scene_e_live_lie()


if __name__ == "__main__":
    main()
