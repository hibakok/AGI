# -*- coding: utf-8 -*-
"""Проверки этапа 413 (гейт одиночной стороны дерева: спор правд — не правда).

Задача «программа пишет программы» (Наработки/ЗАДАЧА_программы_
из_программ.md, раздел «РАНА 413»), уровень 10 — фронт столпа
«Самоулучшение структуры». Рана сессии 208, замер — tools/
probe413_before.py: батарея из ДВУХ пар делится любым различающим
предикатом 1-на-сторону, каждая сторона дерева подгоняется на
ОДНОЙ паре — недоопределённость «семья на одном примере», от
которой семьи честно отказывают MIN_EXAMPLES=2, а дерево — нет.
Опечатанная батарея «сосчитай все буквы о в фразе: молоко море
= 4, дом = 0» монтировала «если одинаковые последние → (число
заглавных), иначе → (длины слов → меньшее)» — применение врало
живым оборотом («молоко» -> 0 при правде 3).

ЛЕЧЕНИЕ (вариант «б» раны — гейт кандидатов стороны): synbranch.
gate — дерево с одиночной стороной честно, только если линейный
перебор на её единственной паре находит ОДНУ работу; две
расходящиеся работы — совпадение не доказано, дерево вырезано
(стык — agi/core/syndoors.py, отказ — synreply.refuse_tree:
честная просьба ещё пары в ту же просьбу). КРИТЕРИЙ СИНОНИМОВ
(synbranch._same_work): синонимы работы не спорят (прецедент
409); спор — расхождение на материале пары (вход и слова входа);
молчание (None) — не расхождение; ответ пары — не материал
(слова ответа не учили). Границы лечения замерены сценами Б/В:
честное дерево 164 (2 примера, заморожено stage164_check) живо
побитово, дерево 2-на-сторону живо, вложенное дерево 164 живо.

Правки этапа: agi/core/synbranch.py — гейт (gate/_side_examples/
_single_truth/_same_work); agi/core/syndoors.py — НОВЫЙ модуль
дверей поиска (гигиена потолка 500 synthesis.py, прецедент
synreply 399; порядок этапа 401 жив), agi/core/synthesis.py —
reply зовёт syndoors.doors, отказ cut_tree — synreply.refuse_tree,
agi/core/synreply.py — refuse_tree; identity 0.400.0.

Генерационная честность: та же просьба словарём ДО этапа —
дерево монтировалось и врало применением (доказано пробой
probe413_before, сцены А/Д). Прошлая версия решала эту задачу
ЛОЖЬЮ; текущая честно отказывает и просит материал.

Что проверяется:

1. ГЕЙТ РЕЖЕТ ЛОЖЬ: дерево сцены А gate=False; живой оборот
   сцены Д — отказ с просьбой пары, применение больше не врёт;
2. ЧЕСТНЫЕ ДЕРЕВЬЯ ЖИВЫ: дерево 164 (2 примера) gate=True и
   сходится на свежих входах; вложенное дерево 164 gate=True;
   дерево 2-на-сторону gate=True;
3. СИНОНИМЫ НЕ СПОРЯТ: «заглавными» против «без цифр →
   заглавными» на «кот кот = КОТ КОТ» — одна работа;
4. СПОР ДОКАЗАН МАТЕРИАЛОМ: «длины слов → меньшее» против
   «номер буквы → последний» на «молоко море = 4» — расходятся
   на слове входа «молоко» (6 против 4);
5. ЛИНЕЙНЫЙ ПОИСК НЕ ТРОНУТ: «длина» на «мир = 3, соль = 4»
   находится, как раньше (гейт — только про деревья);
6. ДВЕРИ ПОИСКА: syndoors.doors возвращает то же, что нашли
   прежние двери по порядку 401 (линейная → дерево → семьи →
   дерево): линейная программа, честное дерево, cut-флаг;
7. ЖИВАЯ ПЕТЛЯ ЧЕСТНОСТИ: правдивая батарея с различителем
   монтирует честную «сколько букв о», применение правдиво;
8. ЖИВАЯ ПРОГРАММА: двойной клик — отказ лживому дереву
   в живом диалоге (не молчание, не ложь).

Запускается всё вместе:  python tools/selfcheck.py --stages 413
"""
from __future__ import annotations

import os
import shutil
import tempfile

from checklib import expect, repl_turn


def check_gate_cuts_lie() -> None:
    """1: гейт режет лживое дерево сцены А (замер раны)."""
    from agi.core import synbranch, synthesis
    from agi.core.state import AppState

    examples = [("молоко море", "4"), ("дом", "0")]
    vocab = synthesis.vocabulary(AppState(ram=True))
    program = synbranch.search(examples, vocab)
    expect("гейт 413: лживое дерево найдено поиском (рана жива "
           "в механизме)",
           program is not None and synbranch.is_branching(program),
           synbranch.describe(program) if program else "нет")
    expect("гейт 413: лживое дерево вырезано",
           program is not None
           and not synbranch.gate(program, examples, vocab),
           synbranch.describe(program) if program else "нет")


def check_honest_trees_alive() -> None:
    """2: честные деревья 164 живы (границы лечения)."""
    from agi.core import synbranch, synthesis
    from agi.core.state import AppState

    vocab = synthesis.vocabulary(AppState(ram=True))
    flat = [("кот кот", "КОТ КОТ"), ("кот пес", "сеп ток")]
    program = synbranch.search(flat, vocab)
    ok = program is not None and synbranch.gate(program, flat, vocab)
    expect("гейт 413: честное дерево 164 живо (2 примера)", ok,
           synbranch.describe(program) if program else "нет")
    if program is not None:
        fresh = all(
            synbranch.apply(program, given) == expected
            for given, expected in [("кот кот", "КОТ КОТ"),
                                    ("кот пес", "сеп ток"),
                                    ("гроза гроза", "ГРОЗА ГРОЗА"),
                                    ("зима лето", "отел амиз")])
        expect("гейт 413: честное дерево сходится на свежих входах",
               fresh, synbranch.describe(program))
    nested = [("кот кот", "КОТ КОТ"), ("кот пес", "сеп ток"),
              ("гроза гром", "морг азорг")]
    tree = synbranch.search(nested, vocab)
    ok = tree is not None and synbranch.gate(tree, nested, vocab)
    expect("гейт 413: вложенное дерево 164 живо", ok,
           synbranch.describe(tree) if tree else "нет")
    four = [("кот кот", "КОТ КОТ"), ("пес пес", "ПЕС ПЕС"),
            ("кот пес", "сеп ток"), ("дом кот", "ток мод")]
    side = synbranch.search(four, vocab)
    ok = side is not None and synbranch.gate(side, four, vocab)
    expect("гейт 413: дерево 2-на-сторону живо", ok,
           synbranch.describe(side) if side else "нет")


def check_synonyms_do_not_argue() -> None:
    """3: синонимы работы не спорят (прецедент 409)."""
    from agi.core import synbranch, synthesis
    from agi.core.state import AppState

    vocab = synthesis.vocabulary(AppState(ram=True))
    pair = ("кот кот", "КОТ КОТ")
    one = ("заглавными",)
    two = ("без цифр", "заглавными")
    expect("гейт 413: синонимы одной работы не спорят",
           synbranch._same_work(one, two, vocab, pair),
           "«без цифр» на входе без цифр — тождество")


def check_argue_on_material() -> None:
    """4: спор доказан материалом (слово входа)."""
    from agi.core import synbranch, synthesis
    from agi.core.state import AppState

    vocab = synthesis.vocabulary(AppState(ram=True))
    pair = ("молоко море", "4")
    one = ("длины слов", "меньшее")
    two = ("номер буквы", "последний")
    expect("гейт 413: расходящиеся правды спорят на материале",
           not synbranch._same_work(one, two, vocab, pair),
           "на слове «молоко»: 6 против 4")


def check_linear_untouched() -> None:
    """5: линейный поиск не тронут (гейт — только про деревья).

    ЭТАП 421 (гигиена данных, прецедент 206; арифметика кодом):
    кирпич «буквы без пробелов» решает однословные пары той же
    работой («мир» -> 3), пара «12 = 2» различает правды (как в
    проверке 156: букв в «12» ноль, длина — 2) — «длина» снова
    единственная правда батареи.
    """
    from agi.core import synthesis

    expect("гейт 413: линейный поиск прежний",
           synthesis.search([("мир", "3"), ("соль", "4"), ("12", "2")])
           == ("длина",), "«длина» находится, как раньше")


def check_doors() -> None:
    """6: двери поиска — порядок 401 жив, cut-флаг честен."""
    from agi.core import syndoors, synthesis
    from agi.core.state import AppState

    vocab = synthesis.vocabulary(AppState(ram=True))
    program, _vocab, cut = syndoors.doors(
        "посчитай буквы",
        [("мир", "3"), ("соль", "4"), ("12", "2")], dict(vocab))
    expect("двери 413: линейная программа первой дверью",
           program == ("длина",) and not cut, str(program))
    tree, _vocab, cut = syndoors.doors(
        "преобразуй пары", [("кот кот", "КОТ КОТ"),
                            ("кот пес", "сеп ток")], dict(vocab))
    expect("двери 413: честное дерево — не вырезано",
           tree is not None and not cut,
           "дерево нашлось, гейт молчал")
    none, _vocab, cut = syndoors.doors(
        "сосчитай все буквы о в фразе",
        [("молоко море", "4"), ("дом", "0")], dict(vocab))
    expect("двери 413: лживое дерево — вырезано (cut)",
           none is None and cut, "програма {}, вырезано {}".format(
               none, cut))
    miss, _vocab, cut = syndoors.doors(
        "непостижимая просьба",
        [("зщлшт", "17"), ("щйфк", "23")], dict(vocab))
    expect("двери 413: не нашлось — честный None без cut",
           miss is None and not cut,
           "ни одна дверь не нашла, гейт молчал")


def check_live_honesty_loop() -> None:
    """7: живая петля честности — отказ лжи, правда с различителем."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    lie = repl_turn("сосчитай все буквы о в фразе: "
                    "молоко море = 4, дом = 0", state)
    expect("гейт 413: живой оборот отказал лживому дереву",
           "правда не доказана" in lie and "Дайте ещё одну пару"
           in lie, lie.splitlines()[0])
    honest = repl_turn("сосчитай все буквы о в фразе: "
                       "молоко море = 4, дом = 1", state)
    expect("гейт 413: правдивая батарея — прежний путь гейта 409",
           "двум моим правдам" in honest, honest.splitlines()[0])
    full = repl_turn("сосчитай все буквы о в фразе: молоко море = 4, "
                     "дом = 1, осётр = 0", state)
    expect("гейт 413: с различителем — честная программа",
           "НАШЛА" in full and "сколько букв о" in full,
           full.splitlines()[0])
    used = repl_turn("сосчитай все буквы о в фразе: молоко", state)
    expect("гейт 413: применение правдиво",
           used.strip() == "3", used)


def check_e2e() -> None:
    """8: живая программа — отказ лжи в диалоге двойного клика."""
    from checklib import run_program

    folder = tempfile.mkdtemp(prefix="agi_stage413_e2e_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "сосчитай все буквы о в фразе: молоко море = 4, дом = 0\n"
            "сосчитай все буквы о в фразе: молоко\n"
            "выход\n")
        expect("сквозная 413: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная 413: лживое дерево не принято",
               "правда не доказана" in live.stdout,
               live.stdout[-400:])
        expect("сквозная 413: применение не врёт (способности нет)",
               "0\n" not in live.stdout or "правда не доказана"
               in live.stdout, live.stdout[-200:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 413 — одной строкой для tools/selfcheck.py."""
    check_gate_cuts_lie()
    check_honest_trees_alive()
    check_synonyms_do_not_argue()
    check_argue_on_material()
    check_linear_untouched()
    check_doors()
    check_live_honesty_loop()
    check_e2e()
