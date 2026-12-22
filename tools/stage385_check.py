# -*- coding: utf-8 -*-
r"""Проверки этапа 385 — «МУСОРНЫЙ СВИДЕТЕЛЬ: СЛОВО ЯЗЫКА
НЕ ПРИТВОРЯЕТСЯ ПРЕДМЕТОМ» (0.375.0).

Материал (б) Наработок сессии 196 (замер — tools/probe385_before.py,
сцены А–Г): тело примера объяснения «кит зверь который дышит
лёгкими», став кандидатом-свидетелем, рождало МУСОРНЫЙ факт
с составным предметом «кит зверь который» — слово языка
притворялось предметом, мусор звучал пользователю и переживал
рестарт. Попутная рана (протухшая проверка 259, невидимая до
окна этой сессии): расспрос «кит дышит лёгкими?» слышался
мнением — вопрос суждением не бывает.

ЛЕЧЕНИЕ — НОВЫЙ модуль agi/core/relationlearn.py (гигиена потолка
500 relationlisten, прецедент relationstore/relationwitness):
запись повтора структуры + ДВА гейта В ТОЧКЕ ЗАПИСИ (не в воротах
heard — тело примера остаётся честным свидетелем: пара «тело +
высказывание» рождает связь и факт честной стороны): (1) КУСОК
со словом языка («который дышит») — не связь; (2) СТОРОНА со
словом языка в предмете — не факт, ответ говорит честной
стороной. Гейт (2) жив и в заднем счёте. Расспрос — не мнение
(ворота opinion.heard, прецедент relationlisten этапа 250).

Проверки:

1. МУСОРА НЕТ: пример в свежей памяти + факт — связь рождается,
   честный факт пишется, факта со словом языка в предмете НЕТ;
2. ОТВЕТ ЧЕСТНОЙ СТОРОНОЙ: реплика факта говорит «кит» — дышит —
   «лёгкими», не «кит зверь который»;
3. МУСОР НЕ ЗВУЧИТ: вопрос по мусорному предмету не отвечает
   мусором;
4. МУСОР НЕ ПЕРЕЖИВАЕТ: после «рестарта» (то же состояние
   данными) мусорного факта нет;
5. ЧЕСТНЫЙ КАНДИДАТ ЖИВ: фраза без знания остаётся кандидатом
   (уборка не трогает настоящий пробел);
6. ГЕЙТ КУСКА: два тела примеров не рождают связь «который
   дышит» (язык не становится отношением);
7. ГЕЙТ ЗАДНЕГО СЧЁТА: старый мусорный кандидат (записанный
   прошлой версией в склад) не понимается в мусорный факт;
8. РАССПРОС — НЕ МНЕНИЕ: «кит дышит лёгкими?» — ни мнения,
   ни кандидата (рана протухшей проверки 259);
9. ПОРЯДОК «ФАКТЫ→ПРИМЕР» ЖИВ: связь рождается и пример
   учится, как до этапа (контроль окна 366).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

EXAMPLE_WHALE = "объясни кит = зверь который дышит лёгкими"
FACTS = ("кит это зверь", "кит дышит лёгкими")
HONEST_GAP = "мох растёт в тундре"


def _garbage_keys(state) -> list:
    """Ключи фактов со словом языка в предмете (мусор этапа)."""
    from agi.core.relationlearn import RELATIVE_PRONOUNS

    return [key for key, _value in state.memory.items()
            if any(word in RELATIVE_PRONOUNS for word in key.split())]


def no_garbage_fact() -> None:
    """1: пример + факт — связь рождается, мусора нет."""
    state = AppState(ram=True)
    repl_turn(EXAMPLE_WHALE, state)
    for phrase in FACTS:
        repl_turn(phrase, state)
    expect("385-мусор: факта со словом языка в предмете нет",
           _garbage_keys(state) == [],
           "мусор: {}".format(_garbage_keys(state)))
    expect("385-мусор: связь честной пары жива",
           ("дышит",) in state.relations.list_relations(),
           "связи: {}".format(state.relations.list_relations()))
    expect("385-мусор: честный факт написан",
           state.memory.get_fact("кит дышит лёгкими") is not None,
           "факт «кит дышит лёгкими»: отсутствует")


def honest_side_speaks() -> None:
    """2: реплика факта говорит честной стороной."""
    state = AppState(ram=True)
    repl_turn(EXAMPLE_WHALE, state)
    reply = repl_turn("кит дышит лёгкими", state)
    expect("385-ответ: честная сторона («кит» — дышит — «лёгкими»)",
           "Услышал и запомнил" in reply and "«кит» — дышит" in reply,
           "ответ: {}".format(reply[:90]))
    expect("385-ответ: мусорная сторона не звучит выученным фактом",
           "«кит зверь который»" not in reply.split(".")[0],
           "первое предложение: {}".format(reply.split(".")[0]))


def garbage_does_not_speak() -> None:
    """3: вопрос по мусорному предмету — не мусор."""
    state = AppState(ram=True)
    repl_turn(EXAMPLE_WHALE, state)
    for phrase in FACTS:
        repl_turn(phrase, state)
    ask = repl_turn("что делает кит зверь который", state)
    expect("385-мусор: мусорный предмет не отвечает фактом",
           "дышит лёгкими" not in ask or "кит зверь который —" not in ask,
           "ответ: {}".format(ask[:90]))


def garbage_does_not_survive() -> None:
    """4: мусор не переживает перечитывание состояния."""
    import os
    import shutil

    from tools.checklib import isolated_data_dir

    folder = isolated_data_dir()
    try:
        state = AppState()
        repl_turn(EXAMPLE_WHALE, state)
        for phrase in FACTS:
            repl_turn(phrase, state)
        second = AppState()
        expect("385-переживание: мусорного факта нет после рестарта",
               _garbage_keys(second) == [],
               "мусор: {}".format(_garbage_keys(second)))
        expect("385-переживание: честное знание живо",
               second.memory.get_fact("кит это зверь") is not None,
               "факт «кит это зверь»: отсутствует")
    finally:
        os.environ.pop("AGI_DATA", None)
        shutil.rmtree(folder, ignore_errors=True)


def honest_candidate_lives() -> None:
    """5: честный кандидат без знания живёт кандидатом."""
    state = AppState(ram=True)
    repl_turn(HONEST_GAP, state)
    expect("385-кандидат: настоящий пробел живёт кандидатом",
           HONEST_GAP in state.relations.candidates(),
           "кандидаты: {}".format(state.relations.candidates()))


def piece_gate_blocks_language() -> None:
    """6: два тела примеров не рождают связь со словом языка."""
    state = AppState(ram=True)
    repl_turn("объясни кит = зверь который дышит лёгкими", state)
    repl_turn("объясни акула = рыба которая дышит жабрами", state)
    # Тела — кандидаты; третье тело с той же структурой языка
    # не может родить связь «который дышит»: кусок — язык.
    repl_turn("объясни щука = рыба которая дышит жабрами", state)
    garbage_relations = [
        relation for relation in state.relations.list_relations()
        if "который" in relation or "которая" in relation]
    expect("385-гейт(1): связь со словом языка не рождается",
           garbage_relations == [],
           "связи с языком: {}".format(garbage_relations))


def backlog_gate_blocks_old_garbage() -> None:
    """7: старый мусорный кандидат не понимается в мусорный факт."""
    state = AppState(ram=True)
    # Мусорный кандидат, записанный «прошлой версией» напрямую
    # в склад: связь «дышит» известна — задний счёт обязан
    # пропустить его (слово языка в предмете — не факт).
    state.relations.remember("кит зверь который дышит лёгкими")
    state.relations.learn(("дышит",), "кит дышит лёгкими")
    from agi.core import relationlearn
    understood = relationlearn._apply_backlog(state)
    expect("385-гейт(2): старый мусор не понят задним числом",
           understood == 0 and _garbage_keys(state) == [],
           "понято: {}, мусор: {}".format(understood, _garbage_keys(state)))
    expect("385-гейт(2): мусорный кандидат не потреблён в факт",
           "кит зверь который дышит лёгкими"
           in state.relations.candidates(),
           "кандидаты: {}".format(state.relations.candidates()))


def question_is_not_opinion() -> None:
    """8: расспрос — не мнение и не кандидат (рана 259)."""
    state = AppState(ram=True)
    repl_turn("кит это зверь", state)
    reply = repl_turn("кит дышит лёгкими?", state)
    expect("385-расспрос: мнения нет",
           "мнение" not in reply.lower(),
           "ответ: {}".format(reply[:90]))
    expect("385-расспрос: кандидата нет",
           "кит дышит лёгкими" not in state.relations.candidates(),
           "кандидаты: {}".format(state.relations.candidates()))


def facts_first_flow_alive() -> None:
    """9: порядок «факты → пример» рождает связь (контроль 366)."""
    state = AppState(ram=True)
    for phrase in FACTS:
        repl_turn(phrase, state)
    reply = repl_turn(EXAMPLE_WHALE, state)
    expect("385-порядок: факты раньше — пример учится связью",
           "Услышал и запомнил" in reply,
           "ответ: {}".format(reply[:90]))
    expect("385-порядок: мусора нет и тут",
           _garbage_keys(state) == [],
           "мусор: {}".format(_garbage_keys(state)))


def main() -> int:
    print("= Проверки этапа 385: мусорный свидетель =")
    no_garbage_fact()
    honest_side_speaks()
    garbage_does_not_speak()
    garbage_does_not_survive()
    honest_candidate_lives()
    piece_gate_blocks_language()
    backlog_gate_blocks_old_garbage()
    question_is_not_opinion()
    facts_first_flow_alive()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 385 (машина ярусов зовёт без выхода)."""
    no_garbage_fact()
    honest_side_speaks()
    garbage_does_not_speak()
    garbage_does_not_survive()
    honest_candidate_lives()
    piece_gate_blocks_language()
    backlog_gate_blocks_old_garbage()
    question_is_not_opinion()
    facts_first_flow_alive()


if __name__ == "__main__":
    sys.exit(main())
