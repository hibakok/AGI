# -*- coding: utf-8 -*-
"""Проверки этапа 271: причина бесхвостой связи + вырожденные основы.

Этап родила живая проба ДО кода (tools/probe271_before.py — ревизия 71
«Критического разбора», честные остатки ревизий 53 и 67). Здесь
проверяется ПОВЕДЕНИЕ ПОСЛЕ правки (живые сценарии — AppState,
настоящие обороты реплики через checklib.repl_learn; тот же путь,
что у пользователя).

Что проверяется (все — на живом обороте):

1. ПРИЧИНА БЕСХВОСТОЙ СВЯЗИ: «камень падает вниз» + «перо падает
   вниз» (связь «падает») → «камень падает потому что земля тянет» —
   причина записана видом «причина», порция — фактом СВОИМ ключом
   «камень падает» (без двойного пробела), вопрос «почему камень
   падает» отвечает причиной «из разговора»;
2. ЧИСТОТА КЛЮЧЕЙ: пустое значение не рождает двойных пробелов
   ни в ключе причины, ни в ключе факта порции;
3. ПОВТОР ПРИЧИНЫ: то же высказывание — «я уже слышала», не спор
   и не дубль записи;
4. ПУТЬ 253 НЕ ТРОНУТ: причина связи С дополнением («кот ест рыбу
   потому что кот любит рыбу») пишется и отвечает как прежде;
5. КОНТУР ЗОНЫ НЕ ТРОНУТ: «почему камень падает» до урока — зона,
   голая причина «потому что земля тянет» закрывает её уроком,
   повтор вопроса — знанием (живая петля этапа 253 жива);
6. ВЫРОЖДЕННЫЕ ОСНОВЫ: «оса это насекомое» → «что такое осы» —
   знание находится с пометкой «похоже на форму слова»;
7. МОРФОЛОГИЯ ЧЕСТНА: «оса»/«осы»/«осам» — одна вырожденная корзина
   «~ос»; «еда»/«еды» — «~ед»; «осёл» — своя корзина (не «оса»),
   однобуквенные обрывки — честно None;
8. КЛАССИКА НЕ ТРОНУТА: краткие формы этапа 267 живут («кит»/
   «кита» — корзина «кит»), длинные — прежним порядком.

Запуск: python tools/stage271_check.py (или из selfcheck).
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


def check_cause_objectless() -> None:
    """1-3: причина бесхвостой связи пишется и отвечает."""
    from agi.core import factkind

    state = _fresh()
    _say("камень падает вниз", state)
    _say("перо падает вниз", state)  # связь «падает» родилась
    heard = _say("камень падает потому что земля тянет", state)
    expect("271-причина: прямое высказывание услышано",
           "причину" in heard.lower(), heard[:90])
    key = "камень падает потому что земля тянет"
    expect("271-причина: причина записана видом «причина»",
           state.memory.get_fact(key) == "земля тянет"
           and state.memory.kind(key) == factkind.CAUSE,
           str(state.memory.items())[:120])
    expect("271-причина: порция — фактом своего ключа без пробела",
           state.memory.get_fact("камень падает") is not None,
           str(state.memory.items())[:120])
    expect("271-причина: двойных пробелов в ключах нет",
           all("  " not in k for k, _v in state.memory.items()),
           str([k for k, _v in state.memory.items() if "  " in k]))
    answer = _say("почему камень падает", state)
    expect("271-причина: вопрос «почему» отвечает причиной",
           "потому что" in answer and "земля тянет" in answer,
           answer[:90])
    again = _say("камень падает потому что земля тянет", state)
    expect("271-повтор: повтор причины — не спор",
           "спор" not in again.lower(), again[:90])


def check_cause_with_value_untouched() -> None:
    """4: путь этапа 253 (связь с дополнением) не тронут."""
    state = _fresh()
    _say("кот ест рыбу", state)
    _say("пёс ест мясо", state)  # связь «ест» родилась
    _say("кот ест рыбу потому что кот любит рыбу", state)
    expect("271-классика: причина с дополнением записана",
           state.memory.get_fact("кот ест рыбу потому что кот любит рыбу")
           == "кот любит рыбу", str(state.memory.items())[:120])
    answer = _say("почему кот ест рыбу", state)
    expect("271-классика: вопрос отвечает причиной",
           "потому что" in answer and "кот любит рыбу" in answer,
           answer[:90])


def check_zone_loop_untouched() -> None:
    """5: контур зоны причин (этап 253) жив."""
    state = _fresh()
    _say("камень падает вниз", state)
    _say("перо падает вниз", state)
    question = _say("почему камень падает", state)
    expect("271-контур: зона вопроса причины живёт",
           ("почему камень падает", 1) in state.gaps.items()
           or "не знаю" in question, str(state.gaps.items())[:90])
    lesson = _say("потому что земля тянет", state)
    expect("271-контур: голая причина закрыла зону уроком",
           "поняла причину" in lesson.lower(), lesson[:90])
    answer = _say("почему камень падает", state)
    expect("271-контур: повтор вопроса — знанием причины",
           "земля тянет" in answer and "потому что" in answer,
           answer[:90])


def check_degenerate_forms() -> None:
    """6: вырожденные основы слышатся падежами."""
    state = _fresh()
    _say("оса это насекомое", state)
    answer = _say("что такое осы", state)
    expect("271-осы: «осы» находят знание «оса»",
           "насекомое" in answer, answer[:90])
    expect("271-осы: пометка честности — форма слова",
           "форм" in answer, answer[:120])


def check_degenerate_morphology() -> None:
    """7-8: морфология вырожденных корзин честна."""
    from agi.core import morph

    expect("271-морфология: «оса»/«осы» — одна корзина",
           morph.brief_basket("оса") == morph.brief_basket("осы")
           and morph.brief_basket("оса") is not None)
    expect("271-морфология: «оса»/«осам»/«осой» — та же корзина",
           morph.brief_basket("осам") == morph.brief_basket("оса")
           and morph.brief_basket("осой") == morph.brief_basket("оса"),
           "{}/{}/{}".format(morph.brief_basket("оса"),
                             morph.brief_basket("осам"),
                             morph.brief_basket("осой")))
    expect("271-морфология: «еда»/«еды» — своя корзина",
           morph.brief_basket("еда") == morph.brief_basket("еды")
           and morph.brief_basket("еда") not in (None,
                                                morph.brief_basket("оса")))
    expect("271-морфология: «осёл» — не «оса»",
           morph.brief_basket("осёл") != morph.brief_basket("оса"))
    expect("271-морфология: обрывки молчат («я», «о»)",
           morph.brief_basket("я") is None and morph.brief_basket("о") is None)
    expect("271-морфология: классика 267 жива («кит»/«кита»)",
           morph.brief_basket("кит") == morph.brief_basket("кита")
           and morph.brief_basket("кит") == "кит")
    expect("271-морфология: классика 267 жива («море»/«моря»)",
           morph.brief_basket("море") == morph.brief_basket("моря")
           and morph.brief_basket("море") == "мор")


def run_all() -> None:
    """Все проверки этапа 271 (вызывается selfcheck через stages)."""
    check_cause_objectless()
    check_cause_with_value_untouched()
    check_zone_loop_untouched()
    check_degenerate_forms()
    check_degenerate_morphology()


if __name__ == "__main__":
    run_all()
