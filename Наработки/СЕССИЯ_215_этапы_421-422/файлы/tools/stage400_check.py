# -*- coding: utf-8 -*-
"""Проверки этапа 400 (0.390.0): ВОСЕМЬ ПРИМИТИВОВ ПО СПИСКУ
РАЗВЕДКИ — ДЕВЯТЬ ПРОСЬБ ЗАЗВУЧАЛИ (18 из 20 батареи).

ШАГ 3 задачи «программа пишет программы» (Наработки/ЗАДАЧА_
программы_из_программ.md): разведка — tools/probe399w_before.py
(сцены А–В: 20 естественных просьб за пределами сцены А пробы 398;
замер ДО кода: 9 молчали). МОНТАЖ: восемь кирпичей-строк данных
в synbricks.py («первое слово», «последнее слово», «длины слов»,
«только цифры», «без цифр», «с большой буквы», «среднее чисел»,
«чётное число» — четвёртый ПРЕДИКАТ словаря: из него растут
деревья ветвления); MAX_PROGRAMS 26000 -> 53000 (37 кирпичей,
уровень 3 = 50653 — полный перебор честно мгновенным остаётся,
замер: молчание ~0.15 с).

Что проверяется:

1. РАЗВЕДКА БЫЛА — probe399w_before.py живёт в tools/.
2. ВОСЕМЬ ПРОСЬБ ЗВУЧАТ: точные программы найдены поиском.
3. СЛОВАРЬ ВЫРОС: 37 кирпичей (29 + 8).
4. ПАРИТЕТ КОДА: лямбды сборки совпадают с живыми функциями
   на пробах (цифры, слова, пустота).
5. ЖИВОЙ ОБОРОТ: учение «напиши первое слово» через repl_turn —
   «НАШЛА сама поиском», применение живо.
6. ПРЕДИКАТ ЧЁТНОСТИ В ДЕРЕВЕ: ветвление synbranch находит
   программу с «чётное число» условием (четвёртый предикат —
   деревья видят его).
7. ПОТОЛОК ПЕРЕБОРА: полный уровень 3 (52059 программ) —
   честно мгновенно (замер в проверке).
8. ПРЕЖНЯЯ ШИРИНА ЖИВА: батареи пробы 398 и сцены А 399w
   звучат прежними программами.

Запуск: python tools/stage400_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from agi.core import synthesis, synbricks  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402

# Восемь просьб из молчаний разведки (probe399w, сцены А–В).
NOW_SPEAKS = (
    ("первое слово",
     [("мама мыла раму", "мама"), ("кот залез", "кот")],
     ("первое слово",)),
    ("последнее слово",
     [("мама мыла раму", "раму"), ("кот залез", "залез")],
     ("последнее слово",)),
    ("длины слов",
     [("кот дом", "3 3"), ("мама дом", "4 3")],
     ("длины слов",)),
    ("только цифры",
     [("а1б2", "12"), ("м3", "3")],
     ("только цифры",)),
    ("убери цифры",
     [("а1б2", "аб"), ("м3", "м")],
     ("без цифр",)),
    ("с большой буквы",
     [("мир", "Мир"), ("кот", "Кот")],
     ("с большой буквы",)),
    ("среднее",
     [("2 4", "3"), ("10 20", "15")],
     ("среднее чисел",)),
    ("чётное ли",
     [("4", "да"), ("7", "нет")],
     ("чётное число",)),
)

# Пробы паритета (цифры, слова, пустота — как у этапа 157).
PARITY_PROBES = ("кот кот", "3 5", "мама мыла раму", "12 12",
                 "мир", "а1б2", "123", "", "4 6")

# Прежняя ширина (пробы 398/399w) — программы прежние.
WIDTH_ALIVE = (
    # ЭТАП 421 (гигиена данных, прецедент 206): «буквы без пробелов»
#   — двойник «длины» на чисто-буквенных входах; пара «12 = 2»
#   различает (букв в «12» ноль).
    ("посчитай буквы", [("мир", "3"), ("12", "2")], ("длина",)),
    ("убери пробелы", [("мама мыла", "мамамыла")], ("склейка",)),
    ("вторая буква", [("брат", "р"), ("гром", "р")],
     ("хвост", "первые слова")),
    ("заглавные гласные перевёрнутого",
     [("море", "ЕО"), ("аист", "ИА")], None),
)


def expect_400(name: str, ok: bool, problem: str) -> None:
    """Кирпичик проверки этапа 400 (обёртка checklib.expect)."""
    from tools.checklib import expect

    expect("400-" + name, ok, problem)


def scouting_was_measured() -> None:
    """1: разведка была — проба ширины живёт в tools/."""
    expect_400(
        "разведка была (tools/probe399w_before.py)",
        Path(ROOT / "tools" / "probe399w_before.py").exists(),
        "проба обязана жить в tools/")


def eight_now_speak() -> None:
    """2: восемь просьб звучат точными программами."""
    for subject, examples, want in NOW_SPEAKS:
        made = synthesis.search(examples)
        expect_400("«{}» звучит: {}".format(subject, want),
                   made == want, "поиск -> {!r}".format(made))


def vocabulary_grew() -> None:
    """3: словарь 37 кирпичей (29 + 8 этапа 400)."""
    expect_400("словарь не беднее этапа 400 (>= 37 кирпичей)",
               len(synbricks.BRICKS) >= 37,
               "кирпичей: {}".format(len(synbricks.BRICKS)))


def code_parity_holds() -> None:
    """4: паритет кода и живых функций новых кирпичей."""
    new_names = ("первое слово", "последнее слово", "длины слов",
                 "только цифры", "без цифр", "с большой буквы",
                 "среднее чисел", "чётное число")
    broken = []
    for name in new_names:
        live, code = synbricks.BRICKS[name]
        made = eval(code)
        for probe in PARITY_PROBES:
            if live(probe) != made(probe):
                broken.append((name, probe))
    expect_400("паритет кода новых кирпичей (пробы: цифры/слова/"
               "пустота)", not broken, "ломается: {}".format(broken))


def live_turn_teaches() -> None:
    """5: живой оборот — учение и применение через repl_turn."""
    state = AppState(ram=True)
    taught = repl_turn(
        "напиши первое слово: мама мыла раму = мама, "
        "кот залез = кот", state)
    expect_400("учение живым оборотом: «НАШЛА сама поиском»",
               "нашла" in taught.lower() or "сама поиском" in taught.lower(),
               "ответ: {}".format(taught.splitlines()[0][:70]))
    used = repl_turn("напиши первое слово: торт и чай", state)
    expect_400("применение живо (первое слово названо)",
               used.strip() == "торт", "ответ: {}".format(used[:70]))


def predicate_grows_trees() -> None:
    """6: предикат чётности в дереве ветвления (synbranch)."""
    from agi.core import synbranch

    # Примеры, где чётное/нечётное РАЗНЫЕ ответы: дерево выбора.
    examples = [("4", "да"), ("7", "нет")]
    program = synbranch.search(examples, synthesis.vocabulary(AppState(ram=True)))
    ok = program is not None and "чётное число" in str(program)
    expect_400("предикат «чётное число» служит дереву ветвления",
               ok, "дерево -> {!r}".format(program))


def ceiling_is_instant() -> None:
    """7: полный уровень 3 (52059 программ) — честно мгновенно."""
    started = time.monotonic()
    made = synthesis.search([("мир", "7"), ("соль", "9")])
    seconds = time.monotonic() - started
    expect_400("молчание полного уровня 3 мгновенно (< 2 с)",
               made is None and seconds < 2.0,
               "{} за {:.2f} с".format(made, seconds))


def width_alive() -> None:
    """8: прежняя ширина жива — программы прежние."""
    for subject, examples, want in WIDTH_ALIVE:
        made = synthesis.search(examples)
        ok = made is not None and (want is None or made == want)
        expect_400("прежняя ширина: «{}» находится".format(subject),
                   ok, "поиск -> {!r}".format(made))


CHECKS = (
    scouting_was_measured,
    eight_now_speak,
    vocabulary_grew,
    code_parity_holds,
    live_turn_teaches,
    predicate_grows_trees,
    ceiling_is_instant,
    width_alive,
)


def run_all() -> None:
    """Все проверки этапа 400 одним вызовом (для selfcheck)."""
    for one in CHECKS:
        one()


def main() -> int:
    print("= Проверки этапа 400: восемь примитивов по списку разведки =")
    run_all()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
