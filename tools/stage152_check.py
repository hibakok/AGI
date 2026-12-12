# -*- coding: utf-8 -*-
"""Проверки этапа 152 (знание по смыслу — второй перевод ветви на поле).

Этап 151 перевёл на поле сводку и карту незнания; этап 152 переводит
ГЛАВНЫЙ путь вопросов: «что такое X» без прямого знания о X раньше
получал безликий запасной отказ — теперь, когда опыт уже связал X
со знакомыми словами, сосед по полю честно делится знанием
(«Слова «зуквуф» я напрямую не знаю, но рядом встречалось «море»,
про которое знаю: море = много воды — вывод, не факт»). Молчать
при живом смысле нечестно: способность системы отвечать растёт
с опытом — впервые в главном пути вопросов (разрыв 3 разбора).

Честность этапа: ветвь зовётся ПОСЛЕ аналогии и наследования (их
вывод по структуре — настоящее рассуждение, сосед по полю —
периферия встречаемости) и ДО запасного ответа; фраза остаётся
слепой зоной (причина начинается «знакомые слова» — правило
no_answer): ассоциация — не знание о самом слове, зона живёт до
настоящего научения; сосед без факта не выдаётся за знание.

Правки этапа: agi/core/wordfacts.py — meaning_reply (первое
незнакомое слово со знаемым соседом по полю, один сосед, число
встреч, «вывод, не факт»); agi/core/mind.py — ветвь после аналогии,
до запасного (лимит 500 строк — docstring сжат без потери порядка);
identity — 0.145.0; skills — умение расширено.

Что проверяется:

1. КИРПИЧИК: без поля и без соседей — None (запасной честен);
   сосед с фактом — ответ с числом встреч и значением; знакомые
   слова — None (word_reply ответил своим путём);
2. ЖИВОЙ ОБОРОТ: «что такое X» отвечает соседом по смыслу, причина
   «знакомые слова по ассоциации поля», фраза остаётся зоной
   (no_answer), уверенность «не уверен»;
3. ЧЕСТНОСТЬ: свежее состояние — прежний запасной до буквы;
   сосед без факта — запасной (знание не выдумано); аналогия
   и наследование главнее (список «города» отвечает наследованием,
   а не соседом);
4. ЖИВАЯ ПРОГРАММА: двойной клик — ассоциация отвечает в живом
   диалоге, версия 0.145.0.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil

from checklib import expect, isolated_data_dir, repl_turn, run_program


def check_meaning_brick() -> None:
    """Кирпичик: сосед со знанием отвечает, без соседа — честно пусто."""
    from agi.core import wordfacts
    from agi.core.state import AppState

    fresh = AppState(ram=True)
    ok = wordfacts.meaning_reply("что такое зуквуф", fresh) is None
    # Сосед с фактом: ответ несёт число встреч и значение факта.
    state = AppState(ram=True)
    repl_turn("море это много воды", state)
    repl_turn("зуквуф живёт в море", state)
    answer = wordfacts.meaning_reply("что такое зуквуф", state)
    ok = ok and answer is not None
    if answer is not None:
        reply, reason, confidence = answer
        ok = ok and "«зуквуф»" in reply and "«море» (1 встреча рядом)" in reply
        ok = ok and "море = много воды" in reply
        ok = ok and "вывод, не факт" in reply
        ok = ok and reason.startswith("знакомые слова по ассоциации поля")
        ok = ok and confidence == "не уверен"
    # Знакомые слова есть — ветвь молчит: word_reply ответил раньше.
    known = wordfacts.meaning_reply("что такое море", state)
    ok = ok and known is None
    expect("смысл: кирпичик соседа со знанием", ok,
           "сосед с фактом отвечает; без соседа и при знакомых — честно")


def check_live_meaning() -> None:
    """Живой оборот: вопрос без знания отвечает соседом по смыслу."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("море это много воды", state)
    repl_turn("зуквуф живёт в море", state)
    answer = repl_turn("что такое зуквуф", state)
    ok = "Слова «зуквуф» я напрямую не знаю" in answer
    ok = ok and "рядом встречалось со словом «море»" in answer
    ok = ok and "море = много воды" in answer and "вывод, не факт" in answer
    ok = ok and state.last_reason == \
        "знакомые слова по ассоциации поля: «море»"
    ok = ok and state.last_confidence == "не уверен"
    # Ассоциация — не знание о слове: фраза остаётся слепой зоной
    # (правило no_answer, как у знакомых слов и аналогии).
    ok = ok and any("что такое зуквуф" in phrase
                    for phrase, _count in state.gaps.items())
    expect("смысл: вопрос без знания видит соседа", ok,
           "«что такое зуквуф» — знание о «море»; зона живёт")


def check_honesty() -> None:
    """Честность: запасной прежний; сосед без факта не выдуман."""
    from agi.core.state import AppState

    fresh = AppState(ram=True)
    answer = repl_turn("что такое зуквуф", fresh)
    ok = answer.startswith("Мне пока нечего ответить на это")
    ok = ok and fresh.last_reason == "ничего не подошло — запасной ответ"
    # Сосед есть, факта о нём нет — знание не выдумывается.
    other = AppState(ram=True)
    repl_turn("слопс фуфло рядом", other)
    plain = repl_turn("что такое слопс", other)
    ok = ok and plain.startswith("Мне пока нечего ответить на это")
    # Аналогия и наследование главнее соседа: список «города»
    # отвечает наследованием (настоящее рассуждение по структуре),
    # а не периферией встречаемости.
    state = AppState(ram=True)
    repl_turn("города это москва париж берлин", state)
    repl_turn("москва это столица", state)
    repl_turn("париж это столица", state)
    inherited = repl_turn("что такое берлин", state)
    ok = ok and "наследование" in state.last_reason
    ok = ok and "ассоциации поля" not in state.last_reason
    ok = ok and "по наследованию" in inherited
    expect("смысл: честность и приоритет рассуждения", ok,
           "запасной прежний; выдумки нет; наследование главнее")


def check_live_program() -> None:
    """Живая программа: ассоциация отвечает двойным кликом; версия."""
    from agi.core import identity

    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        run = run_program(
            "море это много воды\n"
            "зуквуф живёт в море\n"
            "что такое зуквуф\n"
            "выход\n")
        out = run.stdout
        ok = "море = много воды" in out and "вывод, не факт" in out
        # Версия — в баннере живой программы (identity.VERSION —
        # ростобезопасно: версия растёт, проверка следует за ней).
        ok = ok and identity.VERSION in out
    finally:
        shutil.rmtree(data, ignore_errors=True)
        # Восстановление, а не удаление: общая папка selfcheck
        # (ставится в его main) обязана пережить изолированную
        # проверку — прежний шаблон «del» снимал переменную
        # для ВСЕХ последующих live-проверок, и они начинали
        # писать в data/ репозитория (спящий баг порядка).
        os.environ.pop("AGI_DATA", None)
        if saved:
            os.environ["AGI_DATA"] = saved
    expect("смысл: живая программа двойным кликом", ok,
           "«что такое зуквуф» — соседом по смыслу, версия {}".format(
               identity.VERSION))


def run_all() -> None:
    """Открывает проверки этапа 152 одной функцией (прецедент — этапы)."""
    check_meaning_brick()
    check_live_meaning()
    check_honesty()
    check_live_program()
