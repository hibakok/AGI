# -*- coding: utf-8 -*-
"""Проверки этапа 261: многословный предмет нити анафоры.

Этап родила живая проба ДО кода (tools/probe261_before.py — честный
остаток ревизии 58, нить этапов 258–260): нить предмета разговора
запоминала только ПЕРВОЕ слово фразы — «красное море это море»
знакомило нить «красное», и местоимения разрешались ФАНТОМНЫМ
предметом «красное» (живая речь знакомит предмет ГРУППОЙ слов).
Здесь проверяется ПОВЕДЕНИЕ ПОСЛЕ правки (живые обороты реплики
через checklib.repl_learn — тот же путь, что у пользователя).

Что проверяется (все — на живом обороте):

1. НИТЬ ЗНАКОМИТСЯ ГРУППОЙ: определение «красное море это море»
   даёт нити «красное море» (писатель фактов — свидетель группы).
2. МЕСТОИМЕНИЕ РАЗРЕШАЕТСЯ ГРУППОЙ: «оно глубокое» → «красное
   море глубокое» — факт о ГРУППЕ, не о фантомном «красное».
3. ФРАЗА С ГРУППОЙ НЕ СБРАСЫВАЕТ НИТЬ: «красное море тёплое»
   после определения держит группу (продолжение о том же —
   не смена предмета).
4. ОДНОСЛОВНЫЙ ПРЕДМЕТ ПРЕЖЕН: «кит это зверь» → «он дышит
   лёгкими» — кандидат с настоящим предметом (этап 258 жив).
5. ИЗВЕСТНАЯ СВЯЗЬ ЗНАКОМИТ СУБЪЕКТА-ГРУППУ: «красное море
   находится в египте» при связи — нить «красное море».
6. ПОРЦИЯ ПРИЧИНЫ С ВЫУЧЕННОЙ СВЯЗЬЮ ЗНАКОМИТ ГРУППУ:
   «красное море тёплое потому что солнце греет воду» — нить
   «красное море»; без выученной связи — прежнее первое слово.
7. ФРАЗЫ-НЕ-ПРЕДМЕТЫ МОЛЧАТ: «привет» и вопрос «что такое
   красное море» нить не трогают (спрос не знакомит).
8. ЧИСТОТА ПРЕДИКАТА: subject_group ничего не пишет — склад
   кандидатов и фактов не тронут.
9. ПРЕДЕЛ ГРУППЫ: субъект длиннее GROUP_CAP слов — группа
   не рождается (нить берёт первое слово, прежний путь).

Запуск: python tools/stage261_check.py (или из selfcheck).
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


def check_group_thread() -> None:
    """1-3: группа в нити, местоимение — группой, удержание группы."""
    state = _fresh()
    _say("красное море это море", state)
    expect("261-нить: определение знакомит группу",
           state.thread.last() == "красное море")
    # Местоимение без пары живёт кандидатом (честность ветви связей:
    # факт рождается известной связью или парой) — нить дала кандидату
    # НАСТОЯЩИЙ предмет-группу, не фантом: в этом суть этапа.
    lesson = _say("оно глубокое", state)
    expect("261-разрешение: кандидат с настоящей группой",
           "красное море глубокое" in state.relations.candidates()
           and state.memory.get_fact("красное глубокое") is None)
    # Пара замыкает контур: факт о ГРУППЕ с первой встречи.
    _say("чёрное море холодное", state)
    expect("261-пара: местоимение дало факт о группе (задним числом)",
           state.memory.get_fact("красное море глубокое") == "глубокое")
    expect("261-разрешение: фантомного факта нет",
           state.memory.get_fact("красное глубокое") is None)
    keep = _fresh()
    _say("красное море это море", keep)
    _say("красное море тёплое", keep)
    expect("261-удержание: фраза с группой не сбрасывает нить",
           keep.thread.last() == "красное море")
    deep = _say("оно тёплое и глубокое", keep)
    expect("261-удержание: местоимение после урока — группой",
           "красное море" in keep.thread.last()
           and "мнение" not in deep.lower())


def check_single_word_control() -> None:
    """4: однословный предмет этапа 258 прежен."""
    state = _fresh()
    _say("кит это зверь", state)
    lesson = _say("он дышит лёгкими", state)
    expect("261-контроль 258: однословная нить прежняя",
           state.thread.last() == "кит"
           and "кит дышит лёгкими" in state.relations.candidates()
           and "мнение" not in lesson.lower())


def check_known_relation_subject() -> None:
    """5-6: известная связь и порция причины знакомят группу."""
    state = _fresh()
    _say("париж находится в франции", state)
    _say("москва находится в россии", state)
    _say("красное море находится в египте", state)
    expect("261-известная связь: субъект-группа в нити",
           state.thread.last() == "красное море")
    # Порция причины знакомит группу, когда её связь УЖЕ выучена
    # (subject_group: parse_known порции) — честная граница этапа:
    # без выученной связи группы нет, первое слово берёт subject_head.
    cause = _fresh()
    _say("париж находится в франции", cause)
    _say("москва находится в россии", cause)
    _say("красное море находится в египте потому что африка рядом",
         cause)
    expect("261-причина: порция с выученной связью знакомит группу",
           cause.thread.last() == "красное море")
    bare = _fresh()
    _say("красное море тёплое потому что солнце греет воду", bare)
    expect("261-причина без связи: прежнее первое слово",
           bare.thread.last() == "красное")


def check_quiet_and_pure() -> None:
    """7-9: не-предметы молчат, предикат чист, предел группы."""
    from agi.core.anaphora import GROUP_CAP, subject_group

    quiet = _fresh()
    _say("привет", quiet)
    expect("261-привет: нить не тронута", quiet.thread.last() is None)
    asked = _fresh()
    _say("что такое красное море", asked)
    expect("261-вопрос: спрос не знакомит предмет",
           asked.thread.last() is None)
    state = _fresh()
    _say("красное море это море", state)
    before_facts = sorted(state.memory.items())
    before_candidates = list(state.relations.candidates())
    found = subject_group("красное море тёплое", state)
    expect("261-предикат чист: subject_group ничего не пишет",
           found is None
           and sorted(state.memory.items()) == before_facts
           and list(state.relations.candidates()) == before_candidates)
    long_state = _fresh()
    _say("красное море это море", long_state)
    long_subject = "очень большое красное море"  # 4 слова — выше потолка
    group = subject_group(
        "очень большое красное море это море", long_state)
    expect("261-предел: субъект длиннее GROUP_CAP — не группа",
           group is None and GROUP_CAP == 3)


def run_all() -> None:
    """Все проверки этапа 261 (живые обороты, ОЗУ-состояние)."""
    check_group_thread()
    check_single_word_control()
    check_known_relation_subject()
    check_quiet_and_pure()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    if FAIL:
        raise SystemExit(1)
    print("stage261_check: все проверки пройдены")
