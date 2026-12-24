# -*- coding: utf-8 -*-
"""Проверки этапа 399 (0.389.0): ГЕЙТ РАЗНООБРАЗИЯ ПРИМЕРОВ —
СОВПАДЕНИЕ БОЛЬШЕ НЕ ПРИНИМАЕТСЯ ЗА СМЫСЛ.

ШАГ 1 задачи «программа пишет программы» (Наработки/ЗАДАЧА_
программы_из_программ.md, рана 4 замера пробы 398). Живые пробы
ДО кода — tools/probe399_before.py (сцены А–Г: вырожденная
батарея «8 3 = 2, 12 5 = 2» звучала «остатком чисел», на
контрастном вопросе «дом и лес» молчала) и tools/probe399b_
before.py (замер по коду: ТРИ программы одной пары — «остаток»,
«частное», «число слов»).

МОНТАЖ: НОВЫЙ модуль agi/core/syngate.py (candidates/ambiguous/
reply — кирпичики по методике) + стык в synthesis.reply ПОСЛЕ
«уже есть» (принятая способность главнее — человек уже дал
контраст при учении).

КРИТЕРИЙ ПО ЗАМЕРАМ (две павшие редакции — в шапке syngate.py):
К = числу кирпичей уровня 1, проходящих ВСЮ батарею. К = 1 —
правда одна («мир = 3, соль = 4» — только «длина»); К >= 2 —
правда и совпадение неразличимы («8 3 = 2, 12 5 = 2» — три
смысла одной пары). Пара-различитель снимает кандидатов.

Что проверяется:

1. РАЗВЕДКА БЫЛА — обе пробы живут в tools/.
2. ГЕЙТ РАНЫ: «посчитай слова: 8 3 = 2, 12 5 = 2» — ответ
   называет кандидатов («остаток»/«частное»/«число слов»),
   НЕ вычисляет ложь, просит пару-различитель.
3. ЧЕСТНЫЕ БАТАРЕИ ПРОХОДЯТ: «посчитай буквы» (К=1), «сложи
   числа» с различителем «20 30 = 50» (К=1 после пары) — гейт
   молчит, «НАШЛА сама поиском».
4. АРИФМЕТИКА К=2: «сложи числа: 2 3 = 5, 4 6 = 10» — два
   кандидата («сумма цифр», «сумма чисел»), гейт просит
   различитель — совпадение НЕ принимается.
5. ПОИСК НЕ ТРОНУТ: search над вырожденной парой прежний —
   «остаток чисел» (гейт — ветвь мышления; проверки этапов
   зовут search прямо, им гейт не мешает).
6. «УЖЕ ЕСТЬ» ГЛАВНЕЕ ГЕЙТА: после живого учения «посчитай
   слова» вырожденный вопрос не опровергает и не требует
   пары — способность уже принята с контрастом.
7. ЖИВОЙ ОБОРОТ ПОЛНЫЙ: учение с различителем → применение.
8. КАНДИДАТЫ ЧЕСТНО СЧИТАЮТСЯ: candidates() — алфавит, вся
   батарея, пустая батарея — пустой список.

Запуск: python tools/stage399_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from agi.core import synthesis, syngate  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402


def expect_399(name: str, ok: bool, problem: str) -> None:
    """Кирпичик проверки этапа 399 (обёртка checklib.expect)."""
    from tools.checklib import expect

    expect("399-" + name, ok, problem)


def scouting_was_measured() -> None:
    """1: разведка была — обе пробы живут в tools/."""
    ok = (Path(ROOT / "tools" / "probe399_before.py").exists()
          and Path(ROOT / "tools" / "probe399b_before.py").exists())
    expect_399("разведка была (пробы 399/399b — tools/)", ok,
               "обе пробы обязаны жить в tools/")


def gate_names_candidates() -> None:
    """2: батарея раны — кандидаты названы, различитель попрошен."""
    state = AppState(ram=True)
    answer = synthesis.reply(
        "посчитай слова: 8 3 = 2, 12 5 = 2", state)
    ok = (answer is not None
          and "остаток чисел" in answer[0]
          and "частное чисел" in answer[0]
          and "число слов" in answer[0]
          and "пару" in answer[0]
          and answer[1].startswith("синтез: гейт"))
    expect_399("гейт раны: три кандидата названы, ложь не звучит",
               ok, "ответ: {}".format(
                   answer[0][:90] if answer else "МОЛЧИТ"))


def honest_batteries_pass() -> None:
    """3: честные батареи (К=1) — гейт молчит, синтез жив."""
    state = AppState(ram=True)
    # ЭТАП 400 (прецедент починки контролей этапа 398: словарь вырос,
    # «длины слов» совпадает с «длиной» на однословных входах —
    # различитель «мама мыла = 9» честно отличает смыслы):
    letters = synthesis.reply(
        "посчитай буквы: мир = 3, соль = 4, мама мыла = 9", state)
    ok1 = (letters is not None and "нашла" in letters[0].lower())
    expect_399("честная батарея «посчитай буквы» (К=1) — прежний путь",
               ok1, "ответ: {}".format(
                   letters[0][:70] if letters else "МОЛЧИТ"))
    summed = synthesis.reply(
        "сложи числа: 2 3 = 5, 20 30 = 50", state)
    ok2 = (summed is not None and "нашла" in summed[0].lower())
    expect_399("«сложи числа» с различителем (К=1 после пары) — "
               "прежний путь", ok2, "ответ: {}".format(
                   summed[0][:70] if summed else "МОЛЧИТ"))


def arithmetic_asks_too() -> None:
    """4: арифметика К=2 — тоже просит различитель (рана общая)."""
    state = AppState(ram=True)
    answer = synthesis.reply(
        "сложи числа: 2 3 = 5, 4 6 = 10", state)
    ok = (answer is not None
          and "сумма цифр" in answer[0]
          and "сумма чисел" in answer[0]
          and "пару" in answer[0])
    expect_399("арифметика К=2: «сумма цифр»/«сумма чисел» — гейт "
               "просит различитель", ok, "ответ: {}".format(
                   answer[0][:90] if answer else "МОЛЧИТ"))


def search_untouched() -> None:
    """5: поиск не тронут — search над вырожденной парой прежний."""
    made = synthesis.search([("8 3", "2"), ("12 5", "2")])
    expect_399("поиск не тронут: search над «8 3 = 2, 12 5 = 2» "
               "прежнему («остаток чисел»)", made == ("остаток чисел",),
               "поиск -> {!r}".format(made))


def known_beats_gate() -> None:
    """6: принятая способность главнее гейта («уже есть» живо)."""
    state = AppState(ram=True)
    taught = repl_turn(
        "посчитай слова: мама мыла раму = 3, кот = 1, "
        "8 3 = 2", state)
    ok_teach = "нашла" in taught.lower()
    expect_399("учение с различителем живо", ok_teach,
               "ответ: {}".format(taught.splitlines()[0][:70]))
    answer = synthesis.reply(
        "посчитай слова: 8 3 = 2, 12 5 = 2", state)
    ok = (answer is not None and "уже есть" in answer[0])
    expect_399("«уже есть» главнее гейта (вырожденный вопрос не "
               "опровергает принятое)", ok,
               "ответ: {}".format(
                   answer[0][:80] if answer else "МОЛЧИТ"))


def live_turn_full() -> None:
    """7: живой оборот — учение с различителем, применение."""
    state = AppState(ram=True)
    taught = repl_turn(
        "посчитай слова: мама мыла раму = 3, кот = 1, "
        "дом и лес = 3, 8 3 = 2", state)
    ok_teach = "нашла" in taught.lower()
    expect_399("живой оборот: учение с различителем", ok_teach,
               "ответ: {}".format(taught.splitlines()[0][:70]))
    used = repl_turn("посчитай слова: торт и чай", state)
    expect_399("живой оборот: применение живо", "3" in used,
               "ответ: {}".format(used.splitlines()[0][:70]))


def candidates_measure_honest() -> None:
    """8: candidates() — алфавит, вся батарея, пустая — пусто."""
    made = syngate.candidates([("8 3", "2"), ("12 5", "2")])
    # ЭТАП 400: батарея «мир = 3, соль = 4» стала К=2 («длины слов»
    # совпадает на однословных) — честная К=1 батарея проверки теперь
    # «гласные» (различитель этапа 400 в проверке 3: «мама мыла = 9»).
    # ЭТАП 415: гейт видит глубину 2 — на этой батарее настоящие
    # вторые правды «произведение чисел → длина» (24 -> 2), «сумма
    # чисел → длина» (11 -> 2), «чётное число → длина» (да -> 2):
    # список честно вырос, порядок — алфавит; разные смыслы —
    # различитель разведёт (замер пробы 415).
    # ЭТАП 421 (гигиена данных, прецедент 206): хвост «длина» на
    #   домене «чётное число» неотличим от «буквы без пробелов» —
    #   склейка синонимов берёт первого по алфавиту, имя новое.
    ok = (made == ["остаток чисел", "частное чисел", "число слов",
                   "произведение чисел → длина",
                   "сумма чисел → длина",
                   "чётное число → буквы без пробелов"]
          and syngate.ambiguous([]) is False  # пустая — не вырождена
          and syngate.ambiguous([("мир", "и"), ("море", "ое")]) is False
          and syngate.ambiguous([("8 3", "2"), ("12 5", "2")]) is True)
    expect_399("кандидаты честно считаются (алфавит, вся батарея)",
               ok, "candidates -> {!r}".format(made))


CHECKS = (
    scouting_was_measured,
    gate_names_candidates,
    honest_batteries_pass,
    arithmetic_asks_too,
    search_untouched,
    known_beats_gate,
    live_turn_full,
    candidates_measure_honest,
)


def run_all() -> None:
    """Все проверки этапа 399 одним вызовом (для selfcheck)."""
    for one in CHECKS:
        one()


def main() -> int:
    print("= Проверки этапа 399: гейт разнообразия примеров =")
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
