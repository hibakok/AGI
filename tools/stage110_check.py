# -*- coding: utf-8 -*-
"""Проверки этапа 110 (ссылка на свой рост в диалоге — R15: шаг 3).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage109_check.py. Способность ступени R15 (docs/Лестница
AGI.md, этаж 5 «Личность») — «целостность: непрерывная модель себя»,
шаг 3: система ССЫЛАЕТСЯ НА СВОЙ РОСТ в диалоге — момент, когда
отвечаемый факт младше вопроса о нём: «в прошлую встречу я этого
не знал, теперь знаю». Опоры честные, обе из собственных данных:
журнал (вопрос звучал в прошлой встрече) и летопись роста (знание
появилось в текущей). Нет хоть одной опоры — честное молчание.

Что проверяется (свежая тема «фарватер»/«мачта» — слов нет ни
в данных, ни в проверках, правило свежей темы с R12):

1. Ядро (growth.reference): нет былого вопроса — None; вопрос был
   в прошлой встрече + знание текущее — строка «тогда я этого не
   знал, теперь знаю (вид)»; знание старше этой встречи — честное
   молчание (летопись двух встреч); пустой ключ — None.
2. Диалог (ОЗУ): вопрос прошлой встречи + выученное теперь — ответ
   фактом дописывает ссылку на рост; без былого вопроса ответ
   чистый; сводная запись файлов опыта ключом не притворяется.
3. Живой запуск (ритуал ступени): встреча 1 спрашивает без ответа —
   встреча 2 учит (без команды) и спрашивает снова — ответ
   называет факт И ссылку на рост; встреча 3 спрашивает ещё раз —
   знания уже старше встречи, ссылки нет (честное молчание).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
import time
from pathlib import Path

from checklib import expect, flat, mind_reply, run_program

from agi.core import bio, growth
from agi.core.state import AppState


def check_reference_unit() -> None:
    """Ядро ссылки на рост: опоры, честные молчания, пустой ключ."""
    state = AppState(ram=True)
    expect("ссылка: пустой ключ — None",
           growth.reference("", "", state) is None)
    # Знание есть, былого вопроса нет — ссылки нет.
    mind_reply(state, "фарватер это путь для судов")
    expect("ссылка: без былого вопроса — молчание",
           growth.reference("фарватер это путь для судов",
                            "путь для судов", state) is None)
    # Былой вопрос (журнал прошлой встречи) + текущее знание — строка.
    state.journal.write_user("что такое фарватер")
    state.journal.write_note("=== сессия 01.12.2026 10:00:00 ===")
    note = growth.reference("фарватер это путь для судов",
                            "путь для судов", state)
    expect("ссылка: былой вопрос + новое знание — строка",
           note is not None and "тогда я этого не знал" in note
           and "теперь знаю" in note)
    expect("ссылка: вид научения назван",
           "из разговора" in note)
    # Знание о ключе старше этой встречи — «не знал» было бы ложью.
    folder = Path(tempfile.mkdtemp(prefix="growth_ref_"))
    try:
        old = bio.Bio(path=folder / "bio.json", meet="01.12.2026 10:00:00")
        old.note("из разговора", "«мачта» — это — «вертикальный столб»")
        state.bio = bio.Bio(path=folder / "bio.json")
        state.journal.write_user("что такое мачта")
        state.journal.write_note("=== сессия 01.12.2026 10:00:00 ===")
        expect("ссылка: знание старше встречи — честное молчание",
               growth.reference("мачта", "вертикальный столб",
                                state) is None)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_reference_dialog() -> None:
    """Ссылка на рост в диалоге: ответ фактом дописывает строку."""
    state = AppState(ram=True)
    # Вопрос прошлой встречи, знание — этой: ссылка в ответе.
    state.journal.write_user("что такое фарватер")
    state.journal.write_note("=== сессия 01.12.2026 10:00:00 ===")
    mind_reply(state, "фарватер это путь для судов")
    asked = mind_reply(state, "что такое фарватер")
    flat_asked = flat(asked)
    expect("диалог: ответ называет факт", "путь для судов" in flat_asked)
    expect("диалог: ответ дописывает ссылку на рост",
           "тогда я этого не знал" in flat_asked
           and "теперь знаю" in flat_asked)
    expect("диалог: вид научения назван", "из разговора" in flat_asked)
    # Без былого вопроса ответ чистый — ссылка не выдумывается.
    fresh = AppState(ram=True)
    mind_reply(fresh, "мачта это вертикальный столб")
    answer = mind_reply(fresh, "что такое мачта")
    expect("диалог: без былого вопроса — чистый ответ",
           "вертикальный столб" in flat(answer)
           and "не знал" not in flat(answer))


def check_reference_live() -> None:
    """Живой запуск (ритуал ступени): спросили без ответа — выучили —
    спросили снова; свежая тема «фарватер» (правило свежей темы с R12).
    """
    folder = Path(tempfile.mkdtemp(prefix="growth_ref_live_"))
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = str(folder)
    try:
        # Встреча 1: вопрос без ответа (зона + строка журнала).
        first = run_program("что такое фарватер\nвыход\n")
        expect("живой запуск: встреча 1 прошла",
               first.returncode == 0, first.stderr.strip()[:200])
        # Метка встречи — секунды запуска: перезапуски честно
        # различаются только через секунду.
        time.sleep(1.1)
        # Встреча 2: знание из разговора (без команды) + вопрос снова.
        second = run_program(
            "фарватер это путь для судов\n"
            "что такое фарватер\n"
            "выход\n")
        expect("живой запуск: встреча 2 прошла",
               second.returncode == 0, second.stderr.strip()[:200])
        flat_answer = flat(second.stdout)
        expect("живой запуск: ответ называет факт",
               "путь для судов" in flat_answer)
        expect("живой запуск: ответ ссылается на рост",
               "тогда я этого не знал" in flat_answer
               and "теперь знаю" in flat_answer)
        # Встреча 3: знание уже старше встречи — ссылки честно нет.
        time.sleep(1.1)
        third = run_program("что такое фарватер\nвыход\n")
        expect("живой запуск: встреча 3 прошла",
               third.returncode == 0, third.stderr.strip()[:200])
        expect("живой запуск: старое знание — честное молчание ссылки",
               "путь для судов" in flat(third.stdout)
               and "не знал" not in flat(third.stdout))
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 110 одной функцией (правила мастерской)."""
    check_reference_unit()
    check_reference_dialog()
    check_reference_live()
