# -*- coding: utf-8 -*-
"""Диагностика молчаний разведок 403/406 на ТЕКУЩЕМ коде (этапы 406–408
внедрены): почему конкретные просьбы молчат.

Сцены:
А. «обратный порядок букв в каждом слове: дом кот = мод ток, лес
   сом = лсе мос» — parse=OK, но живой оборот молчит. Поиск должен
   находить композицию «переворот → слова с конца». Где рана?
   Меряю: search напрямую, каждую дверь reply (врата, гейт,
   поиск, деревья, семьи, сверки знака/буквы/единицы).
Б. «скажи чётное или нечётное число букв: дом = нечёт, котёл =
   чёт» — повелительная голова, parse=OK, поиск молчит: валюты
   «чёт»/«нечёт» в словаре нет. Подтверждаю замером search.
В. «оставь только заглавные: Мам Дом = МД» — кирпич «только
   заглавные» есть (этап 407), но молчит. Меряю search на точных
   примерах сцены В probe406.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402


def ask(phrase: str) -> str:
    from agi.core.state import AppState

    return repl_turn(phrase, AppState(ram=True))


def scene_a() -> None:
    print("=== А: обратный порядок букв в каждом слове ===")
    phrase = ("обратный порядок букв в каждом слове: "
              "дом кот = мод ток, лес сом = лсе мос")
    from agi.core import synparse, synthesis

    parsed = synparse.parse(phrase)
    print("parse:", "OK" if parsed else "None",
          "->", parsed[0] if parsed else "")
    if parsed:
        subject, examples = parsed
        program = synthesis.search(examples)
        print("search:", program)
        from agi.core import synbranch

        tree = synbranch.search(examples)
        print("tree:", tree)
        from agi.core import synfamilies, synfit

        fitted = synfit.fit_subject(subject, examples)
        print("fit_subject:", fitted)
        paired = synfit.pair(subject, examples)
        print("pair:", paired)
        from agi.core import synsign, synlet, synunit
        from agi.core.state import AppState

        state = AppState(ram=True)
        vocab = synthesis.vocabulary(state)
        # Проверка применения найденной программы
        if program:
            for given, expected in examples:
                outcome = synthesis._apply(program, given)
                print("  apply {!r} -> {!r} (ждали {!r})".format(
                    given, outcome, expected))
        from agi.core import synsign, synlet, synunit
        from agi.core.state import AppState

        state = AppState(ram=True)
        if program is not None:
            print("clash sign:", synsign.clash(subject, program,
                                                state, phrase))
            print("clash let:", synlet.clash(subject, program,
                                             state, phrase))
            print("clash unit:", synunit.clash(subject, program,
                                                state, phrase))
    answer = ask(phrase)
    print("ЖИВОЙ:", answer.splitlines()[0][:100])


def scene_b() -> None:
    print("=== Б: чётное или нечётное число букв ===")
    phrase = ("скажи чётное или нечётное число букв: "
              "дом = нечёт, котёл = чёт")
    from agi.core import synparse, synthesis

    parsed = synparse.parse(phrase)
    print("parse:", "OK" if parsed else "None")
    if parsed:
        program = synthesis.search(parsed[1])
        print("search:", program)
    answer = ask(phrase)
    print("ЖИВОЙ:", answer.splitlines()[0][:100])


def scene_c() -> None:
    print("=== В: оставь только заглавные ===")
    phrase = "оставь только заглавные: Мам Дом = МД, дом = пусто"
    from agi.core import synparse, synthesis

    parsed = synparse.parse(phrase)
    print("parse (с 'пусто'):", "OK" if parsed else "None")
    phrase2 = "оставь только заглавные: Мам Дом = МД, Кот Сад = КС"
    parsed2 = synparse.parse(phrase2)
    print("parse (КС):", "OK" if parsed2 else "None")
    if parsed2:
        program = synthesis.search(parsed2[1])
        print("search:", program)
    answer = ask(phrase2)
    print("ЖИВОЙ:", answer.splitlines()[0][:100])


def scene_d() -> None:
    print("=== Г: сколько раз встречается буква (повелительная) ===")
    phrase = ("посчитай сколько раз буква о встречается в слове: "
              "молоко = 3, пол = 1")
    from agi.core import synparse, synthesis

    parsed = synparse.parse(phrase)
    print("parse:", "OK" if parsed else "None")
    if parsed:
        program = synthesis.search(parsed[1])
        print("search:", program)
        from agi.core import synfit, synfamilies

        fitted = synfit.fit_subject(parsed[0], parsed[1])
        print("fit_subject:", fitted)
    answer = ask(phrase)
    print("ЖИВОЙ:", answer.splitlines()[0][:100])


def run() -> None:
    scene_a()
    scene_b()
    scene_c()
    scene_d()


if __name__ == "__main__":
    run()
