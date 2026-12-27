#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАМЕР 461 (ДО кода) — АЛЬТЕРНАТИВЫ В ХВОСТЕ вопроса выбора.

Фронт «петля мысли», шаг 4 планов части 12 («АЛЬТЕРНАТИВЫ В ХВОСТЕ»):
сцена В пробы 459 честно замерила границу — «дышит жабрами или
лёгкими» («или» НЕ второе слово) живёт прежним путём. Но человек
спрашивает выбор и ТАК: стороны в голове, альтернативы — в хвосте.
Живая речь: учим «кот дышит лёгкими», «акула дышит жабрами»,
спрашиваем «кто дышит жабрами или лёгкими». Человек перебирает
обе альтернативы хвоста по знанию. Программа ДО этапа: форма петли
не узнаётся («или» — третье слово хвоста... на самом деле второе
слово хвоста «дышит жабрами или лёгкими» → words[1] = «дышит»,
не «или») → конвейер молчит на форму → угаданные дороги.

СЦЕНА А (главная рана, КРАСНАЯ ДО): память знает обе связи
   («кот дышит лёгкими», «акула дышит жабрами»); вопрос
   «кто дышит жабрами или лёгкими» — отвечает ли система
   перебором альтернатив хвоста (кот по лёгким + акула по
   жабрам = оба) или падает в запасной ответ?
СЦЕНА Б (одна альтернатива, материал): та же память; вопрос
   «кто дышит жабрами» (одиночная альтернатива) — контроль,
   что одиночная форма прежним путём (хвостовой вопрос) жива.
СЦЕНА В (честность пустоты, зелёная ДО и ПОСЛЕ): «кто дышит
   жабрами или лёгкими» БЕЗ знания — запасной ответ + слепая
   зона: петля обязана молчать.
СЦЕНА Г (чистота памяти): вопрос выбора с альтернативами в хвосте
   не пишет фантомов в связи/факты.

Валюта замера: дословные ответы repl_turn (как в пробы 459/460).
Маркеры: выдуманные герои (грепом ДО прогона — урок 452/252:
«зонтик/ложка» заняты, «кто» — слово формы, не маркер).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)




def _unknown(reply: str) -> bool:
    lowered = reply.lower()
    return any(m in lowered for m in
               ("не знаю", "нечего", "догад", "научи", "подскажи"))


def scene_a() -> None:
    """Главная рана: выбор по альтернативам хвоста."""
    state = _state()
    repl_turn("кот дышит лёгкими", state)
    repl_turn("акула дышит жабрами", state)
    # Урок живого оборота 459/460: связь рождается ПОВТОРОМ структуры —
    # третья реплика при живом кандидате пишет факт (двух реплик мало:
    # ошибка данных пробы, урок 421 — система честна, проба ошибалась).
    repl_turn("кот дышит лёгкими", state)
    reply = repl_turn("кто дышит жабрами или лёгкими", state)
    print("СЦЕНА А: ответ: {!r}".format(reply))
    ok = ("акула" in reply.lower() and "кот" in reply.lower())
    print("  {} (ожидали обоих сторон: акула И кот)".format(
        "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ"))


def scene_b() -> None:
    """Контроль одиночной альтернативы (путь хвостового вопроса)."""
    state = _state()
    repl_turn("кот дышит лёгкими", state)
    repl_turn("акула дышит жабрами", state)
    reply = repl_turn("кто дышит жабрами", state)
    print("СЦЕНА Б: ответ: {!r}".format(reply))
    ok = "акула" in reply.lower()
    print("  {} (одиночная альтернатива — прежним путём)".format(
        "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ"))


def scene_c() -> None:
    """Честность пустоты: без знания — запасной ответ."""
    state = _state()
    reply = repl_turn("кто дышит жабрами или лёгкими", state)
    print("СЦЕНА В: ответ: {!r}".format(reply))
    ok = _unknown(reply)
    print("  {} (петля молчит, материал научения не крадётся)".format(
        "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ"))


def scene_d() -> None:
    """Чистота памяти: вопрос не пишет фантомов."""
    state = _state()
    repl_turn("кот дышит лёгкими", state)
    repl_turn("акула дышит жабрами", state)
    repl_turn("кот дышит лёгкими", state)
    before_facts = state.memory.count()
    before_rels = state.relations.count_relations()
    before_cands = state.relations.count_candidates()
    before_lessons = state.memory.count_kind("урок") if hasattr(
        state.memory, "count_kind") else 0
    repl_turn("кто дышит жабрами или лёгкими", state)
    after_facts = state.memory.count()
    after_rels = state.relations.count_relations()
    after_cands = state.relations.count_candidates()
    after_lessons = state.memory.count_kind("урок") if hasattr(
        state.memory, "count_kind") else 0
    clean = (after_facts == before_facts
             and after_rels == before_rels
             and after_cands == before_cands
             and after_lessons == before_lessons)
    print("СЦЕНА Г: факты {}->{} связи {}->{} кандидаты {}->{} уроки {}->{}".format(
        before_facts, after_facts, before_rels, after_rels,
        before_cands, after_cands, before_lessons, after_lessons))
    print("  {} (фантомов нет)".format("ЗЕЛЁНАЯ" if clean else "КРАСНАЯ"))


def main() -> None:
    print("=== ЗАМЕР 461 (ДО кода): альтернативы в хвосте ===")
    scene_a()
    scene_b()
    scene_c()
    scene_d()


if __name__ == "__main__":
    main()
