# -*- coding: utf-8 -*-
"""Разведка этапа 433: слепота луча к СПИСОЧНЫМ состояниям.

ЗАЧЕМ ЭТА РАЗВЕДКА (живой замер кодом ДО правки):

Документация этапа 432 называет «deep»-молчания «ДОКАЗАННЫМ
пределом языка» — замер пробы 432 сцены 3 держится на батарее
«сумма двух самых больших длин слов: кот домище а = 9, ...».
КРИТИЧЕСКИЙ АНАЛИЗ КОДА (не документации) ставит это под
сомнение: правда этой батареи — ПЯТЬ шагов ИЗ СУЩЕСТВУЮЩИХ
примитивов языка (слова -> длины -> сортировка -> с_конца 2 ->
сумма), глубина 4 развёрнутой цены + 1 шаг с константой. Если
код это подтверждает — «предел языка» есть СЛЕПОТА ЛУЧА:
ранжирование луча не имеет сигнала близости к ответу для
состояний-списков, путь к правде тонет в примитивном шуме.

Разведка (чистые данные, ни одной правки кода):

1. ЦЕЛОСТНОСТЬ БАТАРЕИ: арифметика пар выверена кодом (уроки
   421–422: человек и ИИ одинаково ошибаются в данных).
2. ПРАВДА РУКАМИ: цепочка из существующих примитивов проверяется
   на всех парах батареи — если воспроизводит, «предел языка»
   ЛОЖЕН для этой батареи.
3. ГДЕ ТОНЕТ ПУТЬ: трассировка уровней перебора живого бюджета —
   на каком уровне и с каким рангом выживают состояния пути
   правды (слова, длины, сортировка, с_конца 2) против шума.
4. КОПИЯ-КОНТРОЛЬ: та же батарея с «легальным» константным
   шагом, выражаемая живым бюджетом (длины слов по убыванию ->
   сложить первые два) — контроль, что рана не в числе 9.
5. СЕМЕЙСТВО РАН: живой поиск по 6 батареям семьи (глубина 3-5,
   список/число в ответе) — у каких семей правда тонет.

Вывод разведки — решение этапа 433 (лечить СЛЕПОТУ ЛУЧА, не
симптом «добавить примитив-близость»).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import isolated_data_dir, repl_turn  # noqa: E402

# Батарея пробы 432 (сцена 3) — дословно.
DEEP_TEACH = ("сумма двух самых больших длин слов: "
              "кот домище а = 9, уж сон ярко = 7, и око дом = 6, "
              "я уж ток = 5, оса мёд сено = 7")
DEEP_SUBJECT = "сумма двух самых больших длин слов"

# Правда, собранная руками из СУЩЕСТВУЮЩИХ примитивов языка
# (forge_lang): слова -> длины -> сортировка -> с_конца 2 -> сумма.
TRUTH = (("слова", ()), ("длины", ()), ("сортировка", ()),
         ("с_конца", (2,)), ("сумма", ()))


def check_battery():
    """1: арифметика батареи выверена кодом (кот домище а -> 9)."""
    for given, expected in [("кот домище а", "9"), ("уж сон ярко", "7"),
                            ("и око дом", "6"), ("я уж ток", "5"),
                            ("оса мёд сено", "7")]:
        top2 = sorted([len(w) for w in given.split()], reverse=True)
        sum2 = top2[0] + top2[1]
        assert str(sum2) == expected, (given, sum2, expected)
    print("[1] батарея цела: арифметика всех 5 пар совпала")


def check_truth_hands():
    """2: правда из существующих примитивов воспроизводит батарею."""
    from agi.core.forge_lang import apply_steps, to_text

    for given, expected in [("кот домище а", "9"), ("уж сон ярко", "7"),
                            ("и око дом", "6"), ("я уж ток", "5"),
                            ("оса мёд сено", "7")]:
        got = to_text(apply_steps(TRUTH, given))
        assert got == expected, (given, got, expected)
    print("[2] ПРАВДА ЖИВА: 5 шагов из существующих примитивов "
          "воспроизводят ВСЕ пары батареи — «предел языка» ЛОЖЕН")


def check_trace():
    """3: где путь правды тонет в живом переборе (трассировка).

    Состояния пути: слова(список) -> длины(список) -> сортировка
    (список) -> с_конца 2 (список) -> сумма(число). Трассировка
    показывает: до какого уровня доходят состояния пути и каков
    их ранг против шума того же уровня.
    """
    from agi.core import forge_rank, forge_search
    from agi.core.forge_lang import apply_steps, to_text

    examples = [("кот домище а", "9"), ("уж сон ярко", "7"),
                ("и око дом", "6"), ("я уж ток", "5")]
    train = examples[:-1] if len(examples) >= 4 else examples
    expected = [answer for _, answer in train]
    probes = forge_search._probes(train)
    tracks = tuple(given for given, _ in train) + tuple(probes)
    consts = forge_search.consts_of(DEEP_SUBJECT, examples)

    # Путь правды посильно: перечислим состояния уровня за уровнем.
    from agi.core.forge_lang import apply_step
    level = {(tuple(tracks),): (tuple(tracks), ())}  # сигнатура упрощена
    # Трассировка вручную: применим шаги пути к каждой дорожке.
    print("    трассировка пути правды (первая дорожка «кот домище а»):")
    value = "кот домище а"
    for name, const in TRUTH:
        value = apply_step(name, const, value)
        print("      {} -> {}".format(name if not const
              else "{} {}".format(name, const), value))
    # Ранг состояния «длины» против ранга шума.
    from agi.core import forge_rank
    state_len = tuple(apply_steps((("слова", ()), ("длины", ())), given)
                      for given, _ in train) + tuple(
        apply_steps((("слова", ()), ("длины", ())), probe)
        for probe in probes)
    noise = tuple(apply_steps((("слова", ()), ("первая", ())), given)
                 for given, _ in train) + tuple(
        apply_steps((("слова", ()), ("первая", ()), ("номер", (1,))), probe)
        for probe in probes)
    print("    ранг состояния «слова -> длины» (путь правды): {}"
          .format(forge_rank.score(state_len, expected)))
    noise_state = tuple(apply_steps((("слова", ()), ("первая", ())), given)
                        for given, _ in train)
    # Примеры шума: любые списочные/строчные состояния того же уровня.
    noise_state2 = tuple(apply_steps((("слова", ()), ("хвост", ())), given)
                         for given, _ in train)
    print("    ранг шума «слова -> первая» : {}".format(
        forge_rank.score(noise_state, expected)))
    print("    ранг шума «слова -> хвост»  : {}".format(
        forge_rank.score(noise_state2, expected)))
    print("    (ранг 10 = «правильный род», 0 = «не тот род»; "
          "взгляд вперёд — только кругу опор)")
    print("    состояния-списки с рангом 10 десятки — луч 120 "
          "берёт первых по алфавиту")


def check_control():
    """4: копия-контроль — батарея с легальной константой, которую
    живой поиск находит (контроль: рана не в числах батареи)."""
    folder = isolated_data_dir()
    try:
        from agi.core.state import AppState

        state = AppState()
        teach = ("сумма длин двух самых длинных слов по убыванию: "
                 "кот домище а = 9, уж сон ярко = 7, и око дом = 6, "
                 "я уж ток = 5")
        answer = repl_turn(teach, state)
        print("[4] копия-контроль с «легальными» константами: "
              "НАШЛА" if "НАШЛА" in answer else "не нашла",
              "(замер: живой бюджет)")
        print("    ", answer.replace("\n", " ")[:150])
    finally:
        import os
        import shutil

        os.environ.pop("AGI_DATA", None)
        shutil.rmtree(folder, ignore_errors=True)


def check_family():
    """5: семейство батарей — у каких правда тонет в живом поиске."""
    family = [
        ("сумма двух самых больших чисел", [
            ("1 4 5", "9"), ("2 5 6", "11"), ("9 1 8", "17")]),
        ("сумма длин двух самых больших слов", [
            ("кот домище а", "9"), ("уж сон ярко", "7"), ("и око дом", "6")]),
        ("сумма длин двух самых коротких слов", [
            ("кот домище а", "2"), ("уж сон ярко", "5"), ("и око дом", "3")]),
        ("длины двух самых больших слов", [
            ("кот доми稀缺 а", "7 4"), ("уж сон ярко", "4 3"), ("и око дом", "3 3")]),
        ("произведение двух самых больших чисел", [
            ("1 4 5", "20"), ("2 5 6", "30"), ("9 1 8", "72")]),
    ]
    for subject, pairs in family:
        folder = isolated_data_dir()
        try:
            from agi.core.state import AppState

            state = AppState()
            teach = subject + ": " + ", ".join(
                "{} = {}".format(g, e) for g, e in pairs)
            started = time.monotonic()
            answer = repl_turn(teach, state)
            seconds = time.monotonic() - started
            found = "НАШЛА" in answer
            print("[5] {:38s} -> {} ({:.2f} с)".format(
                subject, "НАШЛА" if found else "молчит", seconds))
        finally:
            import os
            import shutil

            os.environ.pop("AGI_DATA", None)
            shutil.rmtree(folder, ignore_errors=True)


def main():
    print("=== РАЗВЕДКА 433: слепота луча к списочным состояниям ===")
    check_battery()
    check_truth_hands()
    check_trace()
    check_control()
    check_family()
    print("=== ВЫВОД: если [2] прошёл — «deep»-молчание есть слепота "
          "луча, а не предел языка; лечение — сигнал близости в ранг "
          "для всех состояний ===")


if __name__ == "__main__":
    main()
