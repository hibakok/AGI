# -*- coding: utf-8 -*-
"""РАЗВЕДКА 411 (проба ДО кода): ЧЁТ/НЕЧЁТ СЛОВОМ НЕВЫРАЗИМ —
«чётное или нечётное число букв» ЗНАЕТ ПРЕДИКАТ, НО НЕ СЛОВО.

Данные, не фантазия. Замер probe410 (сцены А/В, после врат 410):
parse 8/8, звучат 3/8 — три молчания одной семьи: «чётное или
нечётное число букв/цифр/слов». Словарь знает предикат «чётное
число» (этап 400) с валютой «да»/«нет», но живая речь просит
СЛОВОМ: «дом = нечёт, море = чёт». Ни одна композиция не
переводит «да»/«нет» в «чёт»/«нечёт» — валюта ответа вне
словаря, перебор честно молчит.

СЦЕНЫ (каждая — свой замер, ДО изменений кода):

А. ПОВЕЛИТЕЛЬНАЯ ГОЛОВА: «скажи чётное или нечётное число
   букв: дом = нечёт, море = чёт» (ЧЕСТНАЯ батарея: «дом» —
   3 буквы, нечёт; «море» — 4, чёт) — parse, двери, живой
   оборот.
Б. ВОПРОСНАЯ ГОЛОВА (врата 410): та же батарея вопросной
   формулой — parse=OK, живой оборот (материал пар — учёба).
В. СЕМЬИ ПРОСЬБ (замер по коду): «число цифр» («12 = чёт,
   123 = нечёт» — длина → чёт/нечёт), «число слов» («дом кот
   = чёт, дом = нечёт» — число слов → чёт/нечёт) — три
   композиции одной способности, все молчат сегодня.
Г. КОНТРОЛЬ ПРЕЖНОСТИ: предикат «чётное число» этапа 400
   («чётное ли число: 4 = да, 7 = нет») — прежняя валюта
   «да»/«нет» жива.

ЗАПУСК:  python tools/probe411_before.py
Проба пишет текст в stdout, состояние RAM (без записи данных).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402


def ask(phrase: str) -> str:
    """Живой оборот RAM-состояния — без записи данных."""
    from agi.core.state import AppState

    return repl_turn(phrase, AppState(ram=True))


# ЧЕСТНЫЕ батареи (проверены арифметикой: «дом» — 3, «море» — 4).
LETTERS = "скажи чётное или нечётное число букв: дом = нечёт, море = чёт"
LETTERS_Q = "чётное или нечётное число букв: дом = нечёт, море = чёт"
DIGITS = "скажи чётное или нечётное число цифр: 12 = чёт, 123 = нечёт"
WORDS = "скажи чётное или нечётное число слов: дом кот = чёт, дом = нечёт"
PREDICATE = "скажи чётное ли число: 4 = да, 7 = нет"


def scene_imperative() -> None:
    """А: повелительная голова — двери и живой оборот."""
    from agi.core import synfamilies, synparse, synthesis, synfit
    from agi.core.state import AppState

    parsed = synparse.parse(LETTERS)
    print("А-1 parse:", "OK" if parsed else "None")
    if parsed:
        state = AppState(ram=True)
        vocab = synthesis.vocabulary(state)
        program = synthesis.search(parsed[1], vocab)
        print("А-2 search: {}".format(program))
        fitted = synfit.fit_subject(parsed[0], parsed[1])
        print("А-3 fit_subject: {}".format(fitted))
    answer = ask(LETTERS)
    says = "НАШЛА" in answer or "уже есть" in answer
    print("А-4 живой: {}".format("звучит" if says else "молчит"))
    print("    {}".format(answer.splitlines()[0][:100]))


def scene_question() -> None:
    """Б: вопросная голова (врата 410) — parse и живой оборот."""
    from agi.core import synparse

    parsed = synparse.parse(LETTERS_Q)
    answer = ask(LETTERS_Q)
    says = "НАШЛА" in answer or "уже есть" in answer
    print("Б-1 parse={}, живой: {}".format(
        "OK" if parsed else "None", "звучит" if says else "молчит"))
    print("    {}".format(answer.splitlines()[0][:100]))


def scene_families() -> None:
    """В: три просьбы одной семьи (цифры, слова) — все молчат."""
    for phrase in (DIGITS, WORDS):
        answer = ask(phrase)
        says = "НАШЛА" in answer or "уже есть" in answer
        print("В [{}] {}: {}".format(
            "+" if says else "-",
            phrase.split(":")[0][:40],
            "звучит" if says else "молчит"))


def scene_predicate() -> None:
    """Г: контроль — предикат «чётное число» прежний (да/нет)."""
    answer = ask(PREDICATE)
    says = "НАШЛА" in answer or "уже есть" in answer
    print("Г-1 предикат 400: {}".format("жив" if says else "СЛОМАН"))
    print("    {}".format(answer.splitlines()[0][:100]))


def run() -> None:
    """Сцены разведки (машина ярусов зовёт без выхода)."""
    print("=== РАЗВЕДКА 411 (ДО кода) ===")
    scene_imperative()
    scene_question()
    scene_families()
    scene_predicate()


if __name__ == "__main__":
    run()
