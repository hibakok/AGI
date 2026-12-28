#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ОКНО 474 — относительные понятия сам-сеятеля.

Этап 474 (0.459.0): грамматика тел v2 — ДИНАМИЧЕСКИЕ предикаты
(ссылка «первый/последний/средняя» из самого входа; арность 0) и
разборщик «СПИСОК» (тела-вторые-шаги цепочек, род входа «список»);
сам-сеятель v2 сажает тела, доказанные цепочкой «префикс → тело»
(префиксы — живые примитивы строка→список, открытие живьём).
Каскады: экран иммунитета зовёт записи СВОЕЙ арностью (рана
ложной «мины» на арности-0); ФАКТ монтажа кузницы (НОВЫЙ
agi/core/forge_fact.py) больше не затеняется спором кандидатов
синтеза.

Проверки окна (метода этапа: грамматика → тела → посадка →
композиция → полный живой контур → границы честности):

- А грамматика: новые композиции живы, render 4-местен;
- Б тела: живой вызов, честный ноль у «счёт», None на чужом роде
  (входа И константы), страж элементов списка;
- В экран: арность-0 проходит зонд (рана каскада излечена);
- Г посадка: экран иммунитета принимает, род входа в KIND,
  запись в словаре переживает проверку полей;
- Д композиция: поиск сочиняет «слова → длины → тело» живыми
  шагами (apply_steps), свежая батарея — применением;
- Е полный контур: батарея → ночь ×2 → свежая батарея «уже есть»
  (список-тело, префикс живого языка — без человека);
- Ж границы: повторный посев того же тела — честный отказ;
  спор правд — посадки нет; факт монтажа — «уже есть» в точке
  спора, опровергнутый факт — None;
- З тишина и стена маркеров.

Маркеры яруса (стена новизны, греп в обе стороны ДО прогона):
квод, плимв, бамс, трумв («плим»
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Маркеры яруса (грепом проверено: чисты в обе стороны).
MARKERS = ("квод", "плимв", "бамс", "трумв")


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def scene_grammar() -> None:
    """А: новые композиции грамматики живы; render 4-местен."""
    from agi.core import forge_grammar

    names = {forge_grammar.name_of(*combo)
             for combo in forge_grammar.combos()}
    for wanted in ("счёт_слов_равных_первому",
                   "счёт_слов_длиннее_среднего",
                   "сумма_цифр_больших_первой",
                   "счёт_списка_меньших_первого",
                   "сумма_списка_больших_первого",
                   "номер_слов_равных_последнему"):
        expect("474-А: композиция «{}» жива".format(wanted),
               wanted in names, "в грамматике: {}".format(len(names)))
    combo = ("список", "меньшие_первого", "счёт")
    code, arity, kind, input_kind = forge_grammar.render(*combo)
    expect("474-А: render 4-местен (род входа «список»)",
           input_kind == "список" and arity == 0 and kind == "",
           "арность={}, константа={!r}, вход={}".format(
               arity, kind, input_kind))
    expect("474-А: тело списка стережёт род элементов",
           "isinstance(i, int)" in code and
           "isinstance(x, list)" in code, code[:90])


def scene_bodies() -> None:
    """Б: тела ведут себя честно (живой вызов; ноль; None на чужом)."""
    from agi.core import forge_grammar, forge_lang, forge_metasow

    cases = [
        (("слова", "равные_первому", "счёт"),
         "квод квод плим", "2"),
        (("слова", "равные_последнему", "счёт"),
         "квод плимв плимв", "2"),
        (("слова", "длиннее_среднего", "счёт"),
         "бамс трумв квод", "1"),
        (("цифры", "большие_первой", "сумма"), "239", "12"),
        (("цифры", "меньшие_первой", "счёт"), "523", "2"),
        (("список", "меньшие_первого", "счёт"), [5, 6, 4], "1"),
        (("список", "большие_среднего", "сумма"), [2, 8, 9], "17"),
        (("список", "равные", "счёт"), None, None),
    ]
    for combo, probe, want in cases:
        if probe is None:
            continue
        code, _arity, kind, _input = forge_grammar.render(*combo)
        name = forge_grammar.name_of(*combo)
        func = forge_metasow._compile(code, name)
        got = forge_lang.to_text(func(probe))
        expect("474-Б: {}({!r}) = {}".format(
            name, probe if not isinstance(probe, list) else "…",
            want), got == want, "получилось: {!r}".format(got))
    # честный ноль у «счёт» (прецедент 441), None у остальных
    code, _a, _k, _i = forge_grammar.render(
        "список", "меньшие_первого", "счёт")
    func = forge_metasow._compile(code, "счёт_списка_меньших_первого")
    expect("474-Б: пустой отбор «счёт» — честный ноль",
           forge_lang.to_text(func([7, 7, 7])) == "0",
           "получилось: {!r}".format(func([7, 7, 7])))
    code, _a, _k, _i = forge_grammar.render(
        "список", "большие_первого", "сумма")
    func = forge_metasow._compile(code, "сумма_списка_больших_первого")
    expect("474-Б: пустой отбор свёртки — None (не выдумка)",
           func([7, 7, 7]) is None, "получилось: {!r}".format(
               func([7, 7, 7])))
    # чужие роды: входа и константы
    expect("474-Б: тело списка честно молчит на строке",
           func("квод плим") is None, "строка в список-тело")
    code, _a, _k, _i = forge_grammar.render("список", "равные", "счёт")
    func = forge_metasow._compile(code, "счёт_списка_равных")
    expect("474-Б: чужой род константы — None",
           func(["квод", "плим"], 3) is None, "число в строковую k")
    expect("474-Б: чужой род элементов — None",
           func([1, 2], "квод") is None, "числа в строковый страж")


def scene_screen() -> None:
    """В: экран иммунитета зовёт записи СВОЕЙ арностью (каскад)."""
    from agi.core import forge_grammar, immunescreen

    code, _a, _k, _i = forge_grammar.render(
        "слова", "равные_первому", "счёт")
    verdict = immunescreen.screen_vocab(
        "счёт_слов_равных_первому", "грамматика", code, 0, "строка")
    expect("474-В: арность-0 проходит зонд экрана (рана каскада)",
           verdict.accept, "причины: {}".format(verdict.reasons))
    code, _a, _k, _i = forge_grammar.render(
        "список", "меньшие_первого", "счёт")
    verdict = immunescreen.screen_vocab(
        "счёт_списка_меньших_первого", "грамматика", code, 0, "список")
    expect("474-В: тело списка проходит зонд экрана",
           verdict.accept, "причины: {}".format(verdict.reasons))


def scene_plant() -> None:
    """Г: посадка жива — экран, род входа в KIND, поля записи."""
    from agi.core import (forge_grammar, forge_lang, forge_metasow,
                          forge_vocab)

    forge_vocab.reset()
    code, arity, kind, input_kind = forge_grammar.render(
        "список", "меньшие_первого", "счёт")
    state = _state()
    ok = forge_metasow._plant("счёт_списка_меньших_первого", code,
                              arity, input_kind, kind, state)
    expect("474-Г: посадка тела списка жива (экран иммунитета)",
           ok, "apply отверг")
    expect("474-Г: род входа «список» в KIND языка",
           forge_lang.KIND.get("счёт_списка_меньших_первого")
           == "список", forge_lang.KIND.get(
               "счёт_списка_меньших_первого"))
    # ОЗУ-песочница файла не пишет (валюта реестров): живой язык —
    # факт посадки; поля записи проверены экраном и KIND выше.
    expect("474-Г: арность и род константы зарегистрированы",
           forge_lang.ARITY.get("счёт_списка_меньших_первого") == 0
           and "счёт_списка_меньших_первого"
           not in forge_lang.CONST_KIND,
           "ARITY={!r}".format(
               forge_lang.ARITY.get("счёт_списка_меньших_первого")))
    # повторный посев того же тела — честный отказ (имя занято)
    again = forge_metasow._plant("счёт_списка_меньших_первого", code,
                                 arity, input_kind, kind, state)
    expect("474-Г: повторный посев — отказ (дубль не работа)",
           not again, "посадился повторно")
    forge_vocab.reset()


def scene_compose() -> None:
    """Д: поиск сочиняет «префикс → тело» живыми шагами."""
    from agi.core import (forge_grammar, forge_lang, forge_metasow,
                          forge_vocab)

    forge_vocab.reset()
    code, arity, kind, input_kind = forge_grammar.render(
        "список", "меньшие_первого", "счёт")
    forge_metasow._plant("счёт_списка_меньших_первого", code, arity,
                         input_kind, kind, _state())
    steps = (("слова", ()), ("длины", ()),
             ("счёт_списка_меньших_первого", ()))
    expect("474-Д: цепочка «слова → длины → тело» жива",
           forge_lang.to_text(forge_lang.apply_steps(
               steps, "трумв квод и")) == "2",
           "получилось: {!r}".format(forge_lang.apply_steps(
               steps, "трумв квод и")))
    prefixes = forge_metasow._prefixes()
    expect("474-Д: префиксы открыты живьём (слова и длины после слов)",
           ("слова",) in prefixes and ("слова", "длины") in prefixes,
           "префиксов: {}".format(len(prefixes)))
    forge_vocab.reset()


def scene_live_loop() -> None:
    """Е: полный контур без человека — список-тело из молчания."""
    from agi.core import forge_night, forge_vocab

    forge_vocab.reset()
    state = _state()
    subject = "длин меньше первой у слов"
    battery = ("длин меньше первой у слов: трумв квод и = 2, "
               "квод трумв и = 1, трумв трумв квод = 1, "
               "квод и и = 2, квод трумв трумв = 0")
    fresh = ("длин меньше первой у слов: трумв и = 1, "
             "квод и трумв = 1")
    repl_turn(battery, state)
    first = forge_night.practice(state)
    second = forge_night.practice(state)
    from agi.core import forge_lang
    grown = [n for n in forge_lang.PRIMITIVES
             if n not in forge_lang._SOURCE]
    expect("474-Е: ночь-1 сама вырастила примитив (баннер честен)",
           first is not None and "написала исходник" in first
           and bool(grown),
           "выращены: {}".format(sorted(grown)[:3]))
    expect("474-Е: ночь-2 смонтировала способность",
           subject in state.sandbox.subjects(),
           "баннер: {!r}".format((second or "")[:60]))
    reply = repl_turn(fresh, state)
    expect("474-Е: свежая батарея — применением («уже есть»)",
           "уже есть" in reply, reply[:70])
    forge_vocab.reset()


def scene_fact_and_dispute() -> None:
    """Ж: факт монтажа главнее спора; опровергнутый факт — не тень."""
    from agi.core import forge_fact, forge_night, forge_vocab

    forge_vocab.reset()
    state = _state()
    subject = "длин меньше первой у слов"
    battery = ("длин меньше первой у слов: трумв квод и = 2, "
               "квод трумв и = 1, трумв трумв квод = 1, "
               "квод и и = 2, квод трумв трумв = 0")
    repl_turn(battery, state)
    forge_night.practice(state)
    forge_night.practice(state)
    good = forge_fact.mounted_reply(
        subject, [("трумв и", "1"), ("квод и трумв", "1")],
        state)
    expect("474-Ж: факт монтажа отвечает «уже есть»",
           good is not None and "уже есть" in good[0],
           "ответ: {!r}".format((good or ("",))[0][:60]))
    bad = forge_fact.mounted_reply(
        subject, [("трумв и", "7")], state)
    expect("474-Ж: опровергнутый факт — None (тень не жива)",
           bad is None, "ответ: {!r}".format(bad))
    absent = forge_fact.mounted_reply(
        "несуществующий предмет", [("квод", "1")], state)
    expect("474-Ж: несмонтированный предмет — None",
           absent is None, "ответ: {!r}".format(absent))
    # спор правд — посадки нет (материал с двумя правдами)
    from agi.core import forge_metasow

    survivor = forge_metasow._survivor(
        "счёт чётных цифр",
        [("48", "8"), ("19", "9"), ("6", "6"), ("24", "4")])
    expect("474-Ж: спор правд — посадки нет (валюта 470 жива)",
           survivor is None, "выживший: {}".format(survivor))
    forge_vocab.reset()


def scene_quiet_and_markers() -> None:
    """З: тишина и стена маркеров яруса."""
    from agi.core import forge_metasow
    from agi.core.state import AppState

    banner = forge_metasow.practice(AppState(ram=True))
    expect("474-З: молчаний нет — сеятель молчит",
           banner is None, "баннер: {!r}".format((banner or "")[:50]))
    expect("474-З: потолки смены названы числами",
           forge_metasow.SOW_MAX > 0 and forge_metasow.SOW_SECONDS > 0,
           "SOW_MAX={}, SOW_SECONDS={}".format(
               forge_metasow.SOW_MAX, forge_metasow.SOW_SECONDS))
    import exam_facts

    leaks = exam_facts.marker_leaks(MARKERS,
                                    skip=("stage474_check.py",))
    agi_leaks = exam_facts.agi_marker_leaks(MARKERS)
    expect("474-З: стена маркеров батарей чиста", not leaks,
           "утечки: {}".format(leaks[:3]))
    expect("474-З: код программы чист", not agi_leaks,
           "утечки: {}".format(agi_leaks[:3]))


def run_all() -> None:
    """Все проверки окна (детерминизм: грамматика прежде контура)."""
    scene_grammar()
    scene_bodies()
    scene_screen()
    scene_plant()
    scene_compose()
    scene_live_loop()
    scene_fact_and_dispute()
    scene_quiet_and_markers()


if __name__ == "__main__":
    run_all()
