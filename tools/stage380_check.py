# -*- coding: utf-8 -*-
r"""Проверки этапа 380 — «МОСТ МНЕНИЙ К СВОЙСТВАМ» (0.370.0).

Фронт (6) ревизии 171 («мнение — не свойство: оценочные слова
не читаются запросами рода — материал моста мнений к свойствам»);
находка разведки этапа 377: «оценочные слова живут мнениями,
не памятью свойств»).

Живая проба ДО кода — tools/probe380_before.py (сцены А–Г):
оценка о ЗНАКОМОМ предмете («акула красивая» при живой тройке)
не писалась фактом (память по ключу пуста), explainquery.
property_of — None (род «программы над знанием» слеп к оценке),
вопрос «акула какая» молчал знанием; контроль — неоценочное
«акула хищная» писалось фактом, незнакомый предмет — мнением.

ЛЕЧЕНИЕ — НОВЫЙ модуль agi/core/opinionbridge.py: оценочная
фраза о знакомом предмете (гейт subject_witness / зона) пишется
свойством ДО записи мнения (факт «из разговора» ключом «X Y»);
ответ ветви мнений прежний до буквы. Мост зовётся из opinion.
heard — одна точка слышания мнений.

Проверки:

1. МОСТ ПИШЕТ: «акула красивая» при живой тройке — факт
   «из разговора» ключом «акула красивая», летопись «из
   разговора», ответ ветви мнений побитово прежний.
2. РОД ЧИТАЕТ: explainquery.property_of («акула») — «красивая»
   (род «программы над знанием» видит оценочное свойство;
   находка разведки 377 снята).
3. ВОПРОС ОТВЕЧАЕТ: «акула какая» после услышанной оценки
   отвечает знанием («красивая»), не молчит.
4. ГЕЙТЫ ЖИВЫ: незнакомый предмет («мурена красивая» без
   тройки) — мнением, факт НЕ пишется (мусор не льют); ждущая
   зона свойственного вопроса — мост открыт; повтор урока —
   без дубля; неоценочный хвост — не мост (обычный урок
   predicatesay).
5. КОНТРОЛИ: мнение о знакомом предмете живёт ОБА склада
   (views + факт) — различение «вы считаете — я думаю» цело;
   «что ты думаешь про акула» отвечает мнением (склад views
   цел); тройка не тронута (оценка НЕ перетекает в «X это Y»);
   память мнений доктрины: «что такое акула» отвечает классом,
   не оценкой.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import explainquery, factkind  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402


def bridge_writes() -> None:
    """1: мост пишет свойство о знакомом предмете."""
    state = AppState(ram=True)
    repl_turn("акула это рыба", state)
    reply = repl_turn("акула красивая", state)
    expect("380-мост: оценка о знакомом предмете — фактом",
           state.memory.kind("акула красивая") == factkind.TALK,
           state.memory.kind("акула красивая"))
    expect("380-мост: ответ ветви мнений прежний до буквы",
           reply.startswith("Услышал ваше мнение: «акула — красивая»"),
           reply[:40])
    kinds = [_meet for _meet, kind, _subject in state.bio.events()
             if kind == "из разговора"]
    expect("380-мост: летопись научения пишет «из разговора»",
           bool(kinds), str(state.bio.events()[:3]))


def kind_reads() -> None:
    """2: род «программы над знанием» читает оценочное свойство."""
    state = AppState(ram=True)
    repl_turn("акула это рыба", state)
    repl_turn("акула красивая", state)
    found = explainquery.property_of("акула", state)
    expect("380-род: property_of читает оценочное свойство",
           found == "красивая", str(found))


def question_answers() -> None:
    """3: вопрос «акула какая» отвечает знанием оценки."""
    state = AppState(ram=True)
    repl_turn("акула это рыба", state)
    repl_turn("акула красивая", state)
    reply = repl_turn("акула какая", state)
    expect("380-вопрос: «акула какая» отвечает знанием",
           "красивая" in reply and "из разговора" in reply,
           reply[:60])


def gates_whole() -> None:
    """4: гейты моста — свидетель, зона, повтор, неоценочный хвост."""
    state = AppState(ram=True)
    repl_turn("мурена красивая", state)
    expect("380-гейт: незнакомый предмет — мнением, не фактом",
           state.memory.kind("мурена красивая") is None,
           str(state.memory.kind("мурена красивая")))
    expect("380-гейт: склад мнений о незнакомом живёт",
           state.views.items("мурена") == ["красивая"],
           str(state.views.items("мурена")))
    zone = AppState(ram=True)
    repl_turn("акула какая", zone)
    reply = repl_turn("акула красивая", zone)
    expect("380-гейт: ждущая зона открывает мост",
           zone.memory.kind("акула красивая") == factkind.TALK,
           str(zone.memory.kind("акула красивая")))
    expect("380-гейт: ответ при зоне — прежний (мнение)",
           reply.startswith("Услышал ваше мнение"), reply[:30])
    repeat = AppState(ram=True)
    repeat.memory.set_fact("акула красивая", "красивая", factkind.TALK)
    reply = repl_turn("акула это рыба", repeat)
    reply2 = repl_turn("акула красивая", repeat)
    expect("380-гейт: повтор урока — прямой факт (без дубля)",
           "Я это помню" in reply2 or "помню" in reply2.lower(),
           reply2[:60])
    plain = AppState(ram=True)
    repl_turn("акула это рыба", plain)
    repl_turn("акула хищная", plain)
    expect("380-гейт: неоценочный хвост — прежний слух свойств",
           plain.memory.kind("акула хищная") == factkind.TALK,
           str(plain.memory.kind("акула хищная")))


def controls() -> None:
    """5: доктрина «мнение — не знание» цела."""
    state = AppState(ram=True)
    repl_turn("акула это рыба", state)
    repl_turn("акула красивая", state)
    expect("380-контроль: мнение живёт складом views поверх",
           state.views.items("акула") == ["красивая"],
           str(state.views.items("акула")))
    reply = repl_turn("что ты думаешь про акула", state)
    expect("380-контроль: вопрос о мнении отвечает различением",
           "красивая" in reply and "ваше" in reply.lower(),
           reply[:60])
    reply2 = repl_turn("что такое акула", state)
    expect("380-контроль: «что такое» — классом, не оценкой",
           "рыба" in reply2 and "красивая" not in reply2,
           reply2[:60])


def main() -> int:
    print("= Проверки этапа 380: мост мнений к свойствам =")
    bridge_writes()
    kind_reads()
    question_answers()
    gates_whole()
    controls()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 380 (машина ярусов зовёт без выхода)."""
    bridge_writes()
    kind_reads()
    question_answers()
    gates_whole()
    controls()


if __name__ == "__main__":
    sys.exit(main())
