# -*- coding: utf-8 -*-
"""Проверки этапа 269: формы глагола в повторе структуры.

Этап родила живая проба ДО кода (tools/probe269_before.py — честный
остаток ревизии 68: «формы глагола в повторе структуры — «акула
дышит жабрами» + «они дышат лёгкими» — «дышит»/«дышат» не
сводятся, пара не рождается»). Здесь проверяется ПОВЕДЕНИЕ ПОСЛЕ
правки (живые сценарии — AppState, настоящие обороты реплики через
checklib.repl_learn; тот же путь, что у пользователя).

Что проверяется (все — на живом обороте):

1. ПАРА С ФОРМОЙ ГЛАГОЛА: «акула дышит жабрами» + «киты дышат
   лёгкими» — связь «дышит» (слова ПЕРВОГО урока) рождается,
   ОБА факта пишутся с СВОИМИ глаголами и настоящими предметами
   («кит дышит лёгкими», «киты дышат лёгкими» — без мусора
   «кит дышат»);
2. МНЕНИЕ НЕ КРАДЁТ УРОК: «киты дышат лёгкими» — не мнение
   с мусорным предметом «киты дышат» (урок идёт связям, как
   у свидетеля этапа 259 в единственном);
3. ГЛАГОЛ НЕ В СУБЪЕКТЕ: «кит живёт в океане» + «они живут
   в океане» — связь «живёт в» с ЧИСТЫМИ субъектами («кит»
   и «они»: глагол не приклеивается к предмету — до этапа
   мусорная связь «в» рождала факт «они живут в океане»
   с глаголом в предмете);
4. РАЗБОР СПРЯЖЁННОЙ ФОРМЫ: parse_known узнаёт «киты дышат
   жабрами» связью «дышит» (conjugate-сравнение куска);
5. ВОПРОС — ЗНАНИЕМ: «кит живёт где» после честной пары —
   знанием «из разговора»;
6. МОРФОЛОГИЯ ЧЕСТНА: conjugate сводит спряжённые пары
   («дышит»/«дышат», «живёт»/«живут») и НЕ сводит существительные
   («море»/«моря», «кот»/«коты»), супплетивы («ест»/«едят»)
   и усечения («спит»/«спят») — чужие слова не сливаются;
7. КЛАССИКА НЕ ТРОНУТА: «акула дышит жабрами» + «кит дышит
   лёгкими» (точное совпадение) рождает связь «дышит» как прежде;
8. КОНТРАКТ СЕГМЕНТА: кусок несёт СВОИ слова в каждой фразе
   (piece, piece_other) — проверка этапа 262 обновлена тем же
   шагом (намеренная смена контракта).

Запуск: python tools/stage269_check.py (или из selfcheck).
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


def check_pair_verb_forms() -> None:
    """1-2: пара с формой глагола рождает связь с честными фактами."""
    state = _fresh()
    _say("акула дышит жабрами", state)
    lesson = _say("киты дышат лёгкими", state)
    expect("269-пара: связь «дышит» рождается формой глагола",
           "связь" in lesson.lower()
           and ("дышит",) in state.relations.list_relations())
    expect("269-пара: факт свидетеля — СВОИМ глаголом",
           state.memory.get_fact("акула дышит жабрами") == "жабрами")
    expect("269-пара: факт свежей фразы — СВОИМ глаголом",
           state.memory.get_fact("киты дышат лёгкими") == "лёгкими")
    expect("269-пара: мусора «киты дышат лёгкими» с чужим глаголом нет",
           state.memory.get_fact("кит дышат лёгкими") is None
           and state.memory.get_fact("киты дышит лёгкими") is None)
    expect("269-пара: урок не падает в мнение",
           "мнение" not in lesson.lower())


def check_subject_clean() -> None:
    """3, 5: глагол не в субъекте; вопрос — знанием."""
    state = _fresh()
    _say("кит это зверь", state)
    _say("кит живёт в океане", state)
    pair = _say("они живут в океане", state)
    expect("269-субъект: связь «живёт в» рождается",
           ("живёт", "в") in state.relations.list_relations())
    from agi.core import relationlisten, text

    known = relationlisten.parse_known(
        text.normalize("кит живёт в океане").split(),
        state.relations)
    expect("269-субъект: субъект чист — глагола в предмете нет",
           known is not None and known[0] == "кит")
    answer, _reason, _confidence = repl_learn("кит живёт где", state)
    expect("269-вопрос: «кит живёт где» — знанием из разговора",
           "«океане»" in flat(answer))


def check_parse_conjugated() -> None:
    """4: разбор спряжённой формы выученной связью."""
    state = _fresh()
    _say("кит это зверь", state)      # знакомство: свидетель 259 жив
    _say("кит дышит лёгкими", state)  # первый урок — кандидат
    _say("киты дышат жабрами", state)  # пара формой глагола — связь
    from agi.core import relationlisten, text

    known = relationlisten.parse_known(
        text.normalize("дельфины дышат воздухом").split(),
        state.relations)
    expect("269-разбор: спряжённая форма разбирается связью «дышит»",
           known is not None and known[1] == ("дышит",)
           and known[0] == "дельфины")


def check_morphology_honest() -> None:
    """6: conjugate — честные границы (живые пары слов)."""
    from agi.core import morph

    for a, b in (("дышит", "дышат"), ("живёт", "живут"),
                 ("плавает", "плавают"), ("видит", "видят"),
                 ("знает", "знают"), ("ловит", "ловят")):
        expect("269-морфология: {} / {} — формы одного глагола".format(a, b),
               morph.conjugate(a, b))
    for a, b in (("море", "моря"), ("гора", "горе"), ("кот", "коты"),
                 ("окно", "окна"), ("нога", "ноги"), ("кот", "код"),
                 ("море", "мороз"), ("ест", "едят"), ("спит", "спят"),
                 ("поёт", "поют"), ("пара", "пар")):
        expect("269-морфология: {} / {} — НЕ сводится".format(a, b),
               not morph.conjugate(a, b))


def check_classic_untouched() -> None:
    """7: классическая пара точного совпадения — как прежде."""
    state = _fresh()
    _say("акула дышит жабрами", state)
    lesson = _say("кит дышит лёгкими", state)
    expect("269-классика: точная пара рождает связь «дышит»",
           "связь" in lesson.lower()
           and ("дышит",) in state.relations.list_relations()
           and state.memory.get_fact("акула дышит жабрами") == "жабрами"
           and state.memory.get_fact("кит дышит лёгкими") == "лёгкими")


def check_segment_contract() -> None:
    """8: кусок несёт свои слова в каждой фразе пары."""
    from agi.core.relationlisten import segment

    fresh = ["киты", "дышат", "лёгкими"]
    witness = ["кит", "дышит", "лёгкими"]
    found = segment(fresh, witness)
    expect("269-контракт: piece — слова свежей, piece_other — свидетеля",
           found is not None and found[0] == ("дышат",)
           and found[1] == ("дышит",)
           and found[2] == ["киты"] and found[3] == ["лёгкими"]
           and found[4] == ["кит"] and found[5] == ["лёгкими"])
    classic = segment(["акула", "дышит", "жабрами"],
                      ["кит", "дышит", "лёгкими"])
    expect("269-контракт: точная пара — одинаковые куски",
           classic is not None and classic[0] == ("дышит",)
           and classic[1] == ("дышит",))


def run_all() -> None:
    """Все проверки этапа 269 (вызывается selfcheck через stages)."""
    check_pair_verb_forms()
    check_subject_clean()
    check_parse_conjugated()
    check_morphology_honest()
    check_segment_contract()
    check_classic_untouched()


if __name__ == "__main__":
    run_all()
