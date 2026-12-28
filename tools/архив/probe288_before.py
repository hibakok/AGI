# -*- coding: utf-8 -*-
"""Живая проба ДО кода: вопрос без хвоста («что умеешь») — Шаг 3в
столпа «Поглощение без заминок» (остаток № 2 сцены В ревизии 85/86).

Материал столпа (docs/части/Глобальные_планы_10.md, шаг 3в):
«что умеешь» — вопрос без смысловых слов ВООБЩЕ (content() пуст),
вопросного ключа нет, двойник не спрашивается. Ревизия 85 назвала
сцену В: «ни одна ветвь мышления не отвечает — список умений
команда консоли, до мышления».

Проба меряет ФАКТИЧЕСКОЕ поведение ЖИВЫМ оборотом (repl_turn —
настоящий цикл диалога с командами) на ФОРМАХ вопроса об умениях:

СЦЕНА В1 (точная команда): «что ты умеешь» — многословная команда
консоли (этап 52). Замер: отвечает ли команда ДО мышления, видит
ли двойник фразу (kind «команда», хвост после ownmodel.done).

СЦЕНА В2 (формы без команды): «что умеешь», «умеешь», «что умеешь?»
— врождённой команды нет, мышление падает в запасной. Замер: кто
отвечает, что остаётся двойнику, жив ли ключ вида «команда»
в индексе вопросного вида после живых ответов команды.

СЦЕНА В3 (материал маршрута): после серий «что ты умеешь» —
индекс «вопрос -> вид» на ключе «отв:умеешь»: писала ли его
живая команда (kind ответа команды — «команда»), готов ли вид
«команда» у двойника, слышит ли routed() победу.

Все сцены заморожены ДО правок: числа здесь — эталон «до» для
проверок шага 3в, решение о правке — по этим замерам.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import repl_learn, repl_turn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def scene_v1() -> None:
    """СЦЕНА В1: точная команда «что ты умеешь» — живой оборот."""
    print("=== СЦЕНА В1: точная команда консоли ===")
    state = _fresh()
    for meeting in range(1, 5):
        reply = repl_turn("что ты умеешь", state)
        state.embed.own.asked("что ты умеешь")
        ask = state.embed.own.ask_words()
        seqs = state.twin.seqs("команда")
        totals = state.twin.totals("команда")
        print("В1.{}: ответ={!r}".format(meeting, reply[:60]))
        print("В1.{}: ask={} склад(команда)={}/{} готов={}".format(
            meeting, ask, seqs, totals, state.twin.ready("команда")))


def scene_v2() -> None:
    """СЦЕНА В2: формы без врождённой команды."""
    print("=== СЦЕНА В2: формы вопроса без команды ===")
    state = _fresh()
    for _ in range(6):
        repl_turn("что ты умеешь", state)
    for phrase in ("что умеешь", "умеешь", "что умеешь?"):
        reply, reason, _ = repl_learn(phrase, state)
        state.embed.own.asked(phrase)
        ask = state.embed.own.ask_words()
        print("В2: фраза={!r} ответ={!r} причина={!r}".format(
            phrase, reply[:56], reason[:52]))
        print("В2: ask={} (хвоста нет — content пуст)".format(ask))


def scene_v3() -> None:
    """СЦЕНА В3: материал маршрута — индекс «вопрос -> вид»."""
    print("=== СЦЕНА В3: ключ вида «команда» в индексе ===")
    from agi.core import embedkind

    state = _fresh()
    for _ in range(8):
        repl_turn("что ты умеешь", state)
    marked = "отв:умеешь"
    print("В3: знает({})={}".format(
        marked, state.embed.knows(marked)))
    row = embedkind.row_kind(state.embed, [marked])
    print("В3: индекс вопросного вида на ключе: {}".format(row))
    print("В3: победитель: {!r}".format(
        embedkind.routed(state.embed, [marked])))
    print("В3: склад(команда)={}/{} готов={}".format(
        state.twin.seqs("команда"), state.twin.totals("команда"),
        state.twin.ready("команда")))


if __name__ == "__main__":
    scene_v1()
    scene_v2()
    scene_v3()
