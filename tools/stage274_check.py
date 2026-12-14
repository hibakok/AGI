# -*- coding: utf-8 -*-
"""Проверки этапа 274: причина живёт всякий раз, когда её сказали.

Этап родила живая проба ДО кода (tools/probe274_before.py — сто
четырнадцатая сессия, независимый анализ по коду и живому диалогу):
контур причин (этапы 253/271) понимал причину ТОЛЬКО при разобранной
порции — тройка «это» или ВЫУЧЕННАЯ связь. Живая речь несёт причину
в остальные моменты: пара-кандидат («акула дышит жабрами» → «кит
дышит лёгкими потому что …»), причина ДО выученной связи, предикат-
порция прилагательным («вода мокрая»). До этапа все эти фразы
умирали запасным отказом — НИЧЕГО не писалось (ни связь, ни причина,
ни порция). Прямое попрание требований 2/3 цели: пользователь,
объясняющий причины живой речью, терял уроки.

Закрыто этапом 274 (0.265.0) тремя кирпичиками причин-модуля:
(1) _portion_parts — НОВАЯ третья дорога: предикат-порция из двух
слов («вода мокрая») — субъект, ПУСТАЯ связь, значение (порция
длиннее двух слов без тройки и связи — честная граница);
(2) heard — порция без разбора больше НЕ убивает причину:
_pending — порция уходит КАНДИДАТОМ склада связей (повтор
структуры родит связь из порций, как из чистых фраз), причина
живёт КАНДИДАТОМ причины (вид CAUSE, ключ — сырая порция
+ оборот); когда связь родится, parse_known разберёт порцию,
честный ключ причины будет написан с первой встречи;
(3) cause_question понимает предикат-хвост («почему вода мокрая»)
и cause_reply ищет префикс без пустой связи в середине; ключи
cause_key/_portion_key чисты от двойных пробелов пустой связи
(та же валюта, что у пустого значения этапа 271).

Что проверяется (все — на живом обороте repl_learn):

1. ПАРА: причина на второй фразе пары — связь рождается, факт
   о ките пишется, причина пишется;
2. ПАРА-ОБРАТНО: причина на первой фразе — вторая фраза
   находит свидетеля, связь рождается, причина акулы записана;
3. ПРИЧИНА-ДО-СВЯЗИ: причина ДО выученной связи записывается,
   «почему» отвечает причиной, повтор причины — не спор;
4. ПРЕДИКАТ: «вода мокрая потому что молекулы липкие» — причина
   и порция пишутся чистыми ключами, «почему вода мокрая»
   отвечает причиной;
5. ЧИСТОТА: двойных пробелов в ключах нет, показ без «— —»;
6. КОНТРОЛЬ: классика 271 (связь выучена — причина работает)
   и 253 (тройка-причина) живы побитово.

Запуск: python tools/stage274_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живая реплика: ответ текстом (плоские строки для поиска)."""
    return flat(repl_learn(phrase, state)[0])


def check_pair_second() -> None:
    """1: причина на второй фразе пары — связь и причина живы."""
    state = _fresh()
    _say("акула дышит жабрами", state)
    answer = _say("кит дышит лёгкими потому что лёгкие достают кислород", state)
    expect("274-пара: связь «дышит» родилась из порции",
           ("дышит",) in [tuple(rel) for rel in
                          state.relations.list_relations()],
           str(state.relations.list_relations()))
    expect("274-пара: факт о ките записан",
           state.memory.get_fact("кит дышит лёгкими") is not None,
           str([k for k, _ in state.memory.items()][:4]))
    expect("274-пара: причина записана",
           state.memory.get_fact(
               "кит дышит лёгкими потому что лёгкие достают кислород")
           is not None, answer[:90])


def check_pair_first() -> None:
    """2: причина на первой фразе пары — свидетель находит порцию."""
    state = _fresh()
    _say("акула дышит жабрами потому что жабры полезные", state)
    answer = _say("кит дышит лёгкими", state)
    expect("274-пара-обратно: связь родилась",
           ("дышит",) in [tuple(rel) for rel in
                          state.relations.list_relations()],
           str(state.relations.list_relations()))
    expect("274-пара-обратно: причина акулы записана",
           state.memory.get_fact(
               "акула дышит жабрами потому что жабры полезные")
           is not None, answer[:90])


def check_before_relation() -> None:
    """3: причина ДО выученной связи — кандидат живёт и закрывается."""
    state = _fresh()
    answer = _say("кит дышит лёгкими потому что кит зверь", state)
    expect("274-до-связи: причина-кандидат записана",
           state.memory.get_fact(
               "кит дышит лёгкими потому что кит зверь") is not None,
           answer[:90])
    _say("акула дышит жабрами", state)
    expect("274-до-связи: связь родилась парой",
           ("дышит",) in [tuple(rel) for rel in
                          state.relations.list_relations()],
           str(state.relations.list_relations()))
    question = _say("почему кит дышит лёгкими", state)
    expect("274-до-связи: вопрос отвечает причиной",
           "потому что" in question and "кит зверь" in question,
           question[:90])
    again = _say("кит дышит лёгкими потому что кит зверь", state)
    expect("274-до-связи: повтор причины — не спор",
           "спор" not in again.lower(), again[:90])


def check_predicate_portion() -> None:
    """4: предикат-порция — причина прилагательным живёт."""
    state = _fresh()
    answer = _say("вода мокрая потому что молекулы липкие", state)
    expect("274-предикат: причина записана",
           state.memory.get_fact(
               "вода мокрая потому что молекулы липкие") is not None,
           answer[:90])
    expect("274-предикат: порция записана чистым ключом",
           state.memory.get_fact("вода мокрая") is not None,
           str([k for k, _ in state.memory.items()][:4]))
    question = _say("почему вода мокрая", state)
    expect("274-предикат: вопрос отвечает причиной",
           "потому что" in question and "липкие" in question,
           question[:90])
    expect("274-предикат: двойных пробелов в ключах нет",
           all("  " not in k for k, _ in state.memory.items()),
           str([k for k, _ in state.memory.items()
                if "  " in k]))


def check_shown_clean() -> None:
    """5: показ причины без пустых тире пустой связи."""
    state = _fresh()
    answer = _say("вода мокрая потому что молекулы липкие", state)
    expect("274-показ: нет «— —» из пустой связи",
           "—  —" not in answer and "— —" not in answer,
           answer[:90])
    question = _say("почему вода мокрая", state)
    expect("274-показ-вопрос: нет «— —» из пустой связи",
           "—  —" not in question and "— —" not in question,
           question[:90])


def check_classics_alive() -> None:
    """6: классика этапов 271 и 253 жива побитово."""
    state = _fresh()
    _say("камень падает вниз", state)
    _say("перо падает вниз", state)
    answer = _say("камень падает потому что земля тянет", state)
    expect("274-контроль 271: причина при выученной связи жива",
           "причину" in answer.lower(), answer[:90])
    question = _say("почему камень падает", state)
    expect("274-контроль 271: вопрос отвечает причиной",
           "потому что" in question and "земля тянет" in question,
           question[:90])
    state = _fresh()
    answer = _say("кит это зверь потому что кит кормит детей молоком",
                  state)
    expect("274-контроль 253: тройка-причина жива",
           "причину" in answer.lower(), answer[:90])


def check_pending_gate() -> None:
    """7: границы честности — порция из одного слова не кандидат."""
    state = _fresh()
    from agi.core import causelisten

    silent = causelisten.heard("падает потому что земля тянет", state)
    expect("274-граница: порция из одного слова молчит",
           silent is None, str(silent))
    asked = causelisten.heard("вода мокрая потому что молекулы липкие?", state)
    expect("274-граница: «?»-фраза — не причина", asked is None,
           str(asked))


def run_all() -> None:
    """Все проверки этапа 274 одним запуском."""
    check_pair_second()
    check_pair_first()
    check_before_relation()
    check_predicate_portion()
    check_shown_clean()
    check_classics_alive()
    check_pending_gate()


if __name__ == "__main__":
    run_all()
