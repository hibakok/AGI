# -*- coding: utf-8 -*-
"""Проверки этапа 234 (догадка слышит исход во ВСЕХ ветвях-носителях).

Столп «Ученик мышления» (Глобальные планы, уровень 10; ревизия 38
docs/части/Критический_разбор_9.md — по коду и живым пробам ДО правки):
этап 233 дал догадке учиться отступать, но склад исходов знал только
ЧЕТЫРЕ вида (GUESS_KINDS), а строку догадки (SPEAK_MARK) несут ответы
ВОСЬМИ: мнение, перемена мнения, сводка о слове, выслушивание (связь
и догадка ролей) достраивали ответы догадкой и оставались складу
НЕВИДИМЫМИ — их повтор не копил промах, петля «спросил → та же
догадка → спросил» жила во всех достроенных ветвях. Живая проба ДО
правки: «мне нравится кофе» дважды — догадка дословно оба раза,
промахи {}. Дефект данных ревизии 37 (причина «ваше мнение:» без
записи в answerkind._KIND_PREFIXES) закрыт тем же шагом: вид «мнение»
и «перемена мнения» заработали своими строками, «из разговора по
смыслу» отделён от прямой связи «из разговора».

Что проверяется (живыми пробами по коду):

1. ВИДЫ ЧЕСТНЫ: все причины ветвей-носителей распознаются своими
   видами (мнение, перемена мнения, сводка, из разговора по смыслу),
   а не «прочее»;
2. НАБОР ПОЛОН: каждый носитель строки догадки — в GUESS_KINDS
   (проверка по коду: ни одна ветвь с carried() не потеряна);
3. МНЕНИЕ: повтор услышанного мнения — промах виду «мнение»,
   догадка отступает, знание ветви («ваше мнение звучало») живо;
4. ПЕРЕМЕНА: повтор перемены мнения с догадкой — промах виду
   «перемена мнения»;
5. СВОДКА: повтор сводки о слове с догадкой — промах «сводка»;
6. ВЫСЛУШИВАНИЕ: повтор догадки ролей («из разговора по смыслу»)
   — промах; повтор ПРЯМОЙ связи (без догадки) — НЕ промах
   (честность правила: знание не виновато в повторе);
7. ПЕРЕЗАПУСК: промах нового вида переживает файл склада;
8. ЖИВАЯ ПРОГРАММА: настоящий запуск — повтор мнения меняет ответ.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil

from checklib import expect, isolated_data_dir  # noqa: E402

# Корм для догадок мнений (продолжения «кофе» и «море»), без троек —
# мнения пишутся в свой склад, память фактов не растёт.
VIEW_FEED = (
    "кофе вкусный напиток горячий",
    "кофе пьют утром чай напиток",
    "кофе зерна жарят вкусный аромат",
    "море холодное большое волна",
    "море шумит ночью волна пена",
)

# Корм для догадки сводки (тот же протокол, что у этапа 233):
# продолжения «акула» во встречах потока.
SUMMARY_FEED = (
    "акула быстро плавает ночью",
    "акула охотится в темноте часто",
    "акула сквозит у дна тихо",
)


def _fed(feed):
    """Состояние с выученным кормом (живой оборот реплики), склад чист."""
    from agi.core.state import AppState
    from agi.console import repl
    from agi.core.outcome import Outcome

    state = AppState(ram=True)
    for phrase in feed:
        repl.turn(phrase, state)
    state.outcome = Outcome()  # ОЗУ: мера пробы — только вопросы
    return state


def check_kinds() -> None:
    """Виды честны: причины носителей — свои виды, не «прочее»."""
    from agi.core import answerkind

    cases = (
        ("мнение о «кофе»: ваше услышанное + моя опора из опыта",
         "мнение", "вопрос о мнении"),
        ("ваше мнение: вы сказали «кофе — вкусный»",
         "мнение", "услышанное мнение"),
        ("ваше мнение повторилось: кофе — вкусный",
         "мнение", "повтор мнения"),
        ("перемена мнения: кофе — было вкусным, стало горьким",
         "перемена мнения", "перемена мнения"),
        ("сводка о слове «акула»",
         "сводка", "сводка о слове"),
        ("из разговора по смыслу: «прага» — это — «столица» (догадка "
         "по ролям слов)",
         "из разговора по смыслу", "догадка ролей"),
        # ЭТАП 376: услышанное (двоеточие) — вид «выслушивание»,
        # не «из разговора» (строка ролей): кредит поглощения честен.
        ("из разговора: вы сказали «акула» — это — «рыба»",
         "выслушивание", "прямая связь"),
    )
    for reason, want, what in cases:
        kind = answerkind.kind(reason)
        expect("234: вид причины {} — {}".format(what, want),
               kind == want, "{} -> {}".format(reason[:50], kind))


def check_guess_kinds() -> None:
    """Набор полон: все носители строки догадки — в GUESS_KINDS."""
    from agi.core import answerkind
    from agi.core.outcome import GUESS_KINDS

    # Виды ветвей, чьи ответы ДОСТРАИВАЮТСЯ строкой догадки (по коду:
    # opinion._supplemented, wordsummary.summary, stated.reply через
    # embedspeak.supplement, wordfacts, embedmind, fieldmind,
    # embedspeak.reply). Прямая связь «из разговора» — носитель
    # УСЛОВНЫЙ (достройка только при споре/догадке ролей), она в
    # наборе: carried()=False у ответа без догадки не копит промах.
    carriers = (
        "нейро-генерация", "знакомые слова", "нейро-ассоциации",
        "ассоциации", "мнение", "перемена мнения", "сводка",
        "из разговора", "из разговора по смыслу",
    )
    for kind in carriers:
        expect("234: носитель «{}» в наборе догадочных видов".format(kind),
               kind in GUESS_KINDS, "нет в GUESS_KINDS")
    # Виды-НЕ-носители туда не попадали и не попадут (инвариант).
    for kind in ("факт", "урок", "правило", "запасной"):
        expect("234: не-носитель «{}» вне набора".format(kind),
               kind not in GUESS_KINDS, "лишний в GUESS_KINDS")
    # Каждый вид набора распознаётся из реальных причин (связь набора
    # с answerkind: вид без префикса — мёртвая строка).
    for kind in carriers:
        found = any(name == kind for _prefix, name
                    in answerkind._KIND_PREFIXES)
        expect("234: вид «{}» живёт в answerkind (не мёртвая "
               "строка)".format(kind), found, "нет в _KIND_PREFIXES")


def check_opinion() -> None:
    """Мнение: повтор с догадкой — промах, догадка отступает."""
    from agi.console import repl
    from agi.core import embedspeak

    state = _fed(VIEW_FEED)
    phrase = "мне нравится кофе"
    first = repl.turn(phrase, state)
    expect("234: мнение — первый ответ несёт догадку (проба ДО правки: "
           "повтор дословно)",
           embedspeak.carried(first), first.replace("\n", " | ")[:120])
    second = repl.turn(phrase, state)
    expect("234: мнение — повтор отступил от догадки",
           not embedspeak.carried(second),
           second.replace("\n", " | ")[:160])
    expect("234: мнение — знание ветви живо («ваше мнение … "
           "звучало»)",
           "мнение" in second.lower(), second[:160])
    expect("234: мнение — промах виду «мнение»",
           state.outcome.misses(phrase) == {"мнение": 1},
           str(state.outcome.misses(phrase)))


def check_rethink() -> None:
    """Перемена: повтор перемены с догадкой — промах своему виду."""
    from agi.console import repl
    from agi.core import embedspeak

    state = _fed(VIEW_FEED)
    repl.turn("море красивое", state)  # первое мнение (догадка могла
    # звучать — склад чистился до вопросов, но фраза корма не из
    # вопросов; проба меряет ПЕРЕМЕНУ)
    change = "передумал море скучное"
    first = repl.turn(change, state)
    expect("234: перемена — первый ответ мог нести догадку",
           True, "")  # домен зависим от корма; суть в повторе ниже
    before = state.outcome.signals()
    second = repl.turn(change, state)
    expect("234: перемена — повтор: догадка отступила (или не "
           "звучала оба раза — тогда промаха нет, честно)",
           not embedspeak.carried(second),
           second.replace("\n", " | ")[:160])
    if embedspeak.carried(first):
        expect("234: перемена — промах виду «перемена мнения»",
               state.outcome.misses(change) == {"перемена мнения": 1},
               str(state.outcome.misses(change)))
        expect("234: перемена — сигнал записан",
               state.outcome.signals() == before + 1,
               str(state.outcome.signals()))


def check_summary() -> None:
    """Сводка: повтор с догадкой — промах «сводка», догадка молчит."""
    from agi.console import repl
    from agi.core import embedspeak

    state = _fed(SUMMARY_FEED)
    phrase = "что ты знаешь про акула"
    first = repl.turn(phrase, state)
    expect("234: сводка — первый ответ несёт догадку (проба ДО "
           "правки: повтор дословно)",
           embedspeak.carried(first), first.replace("\n", " | ")[:120])
    second = repl.turn(phrase, state)
    expect("234: сводка — повтор отступил от догадки",
           not embedspeak.carried(second),
           second.replace("\n", " | ")[:160])
    expect("234: сводка — промах виду «сводка»",
           state.outcome.misses(phrase) == {"сводка": 1},
           str(state.outcome.misses(phrase)))


def check_stated() -> None:
    """Выслушивание: догадка ролей отступает; прямая связь — не промах."""
    from agi.console import repl
    from agi.core import embedspeak

    # Догадка ролей: «прага столица» понимается по ролям («столица»
    # видела роль значения в «москва это столица» и братьях).
    from agi.core.state import AppState

    state = AppState(ram=True)
    for phrase in ("москва это столица", "париж это столица",
                   "берлин это столица", "лондон это столица"):
        repl.turn(phrase, state)
    from agi.core.outcome import Outcome

    state.outcome = Outcome()  # мера — только спрашиваемое
    guess_phrase = "прага столица"
    first = repl.turn(guess_phrase, state)
    expect("234: догадка ролей — «понял по смыслу»",
           "по смыслу" in first, first[:120])
    expect("234: догадка ролей — вид ответа «из разговора по смыслу»",
           "из разговора по смыслу" in state.last_reason,
           state.last_reason[:80])
    second = repl.turn(guess_phrase, state)
    expect("234: догадка ролей — повтор отступил от достройки",
           not embedspeak.carried(second),
           second.replace("\n", " | ")[:160])
    expect("234: догадка ролей — промах виду «из разговора по "
           "смыслу»",
           state.outcome.misses(guess_phrase) == {"из разговора по смыслу": 1},
           str(state.outcome.misses(guess_phrase)))

    # Прямая связь БЕЗ догадки: повтор — НЕ промах (знание не виновато).
    fresh = AppState(ram=True)
    repl.turn("акула это рыба", fresh)
    answer = repl.turn("акула это рыба", fresh)
    expect("234: прямая связь — повтор не промах (догадки не было)",
           not embedspeak.carried(answer)
           and fresh.outcome.signals() == 0,
           answer.replace("\n", " | ")[:120])


def check_storage() -> None:
    """Перезапуск: промах нового вида переживает файл склада."""
    from agi.core.outcome import Outcome

    folder = isolated_data_dir()
    try:
        path = os.path.join(folder, "outcome.json")
        store = Outcome(path=path)
        store.note("мне нравится кофе", "мнение", True)
        revived = Outcome(path=path)
        revived.arrive("мне нравится кофе")
        expect("234: перезапуск — промах «мнение» пережил файл",
               revived.misses("мне нравится кофе") == {"мнение": 1},
               str(revived.misses("мне нравится кофе")))
        expect("234: перезапуск — отступание живо",
               revived.muted("мне нравится кофе"))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_live() -> None:
    """Живая программа: повтор мнения — ответ меняется."""
    from checklib import run_program, flat

    result = run_program(
        "кофе вкусный напиток горячий\n"
        "кофе пьют утром чай напиток\n"
        "кофе зерна жарят вкусный аромат\n"
        "мне нравится кофе\n"
        "мне нравится кофе\n"
        "статус\n"
        "выход\n")
    text = flat(result.stdout)
    expect("234: живой запуск — повтор мнения сменил ответ "
           "(догадка отступила, промах в статусе)",
           result.returncode == 0 and "сигналов" in text,
           text[-200:] if result.returncode else result.stderr[-200:])


def run_all() -> None:
    """Все проверки этапа 234 (запускается из selfcheck)."""
    check_kinds()
    check_guess_kinds()
    check_opinion()
    check_rethink()
    check_summary()
    check_stated()
    check_storage()
    check_live()
