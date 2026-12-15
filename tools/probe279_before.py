# -*- coding: utf-8 -*-
"""Живая проба ДО кода этапа 279 (сто восемнадцатая сессия, 14.12.2026).

МАТЕРИАЛ для следующей сессии: шаг 4 столпа «Поглощение порождением»
продолжается — РОСТ ПОКРЫТИЯ ВИДОВ (остаток № 1 ревизии 78): доля
дословных живёт пока только на повторяющихся рефлексах; какие виды
поглощаемы ВООБЩЕ (показы, сводки, факты) — решает мера склада
двойника по видам, живой пробой.

Проба меряет ФАКТИЧЕСКУЮ поглощаемость трёх кандидатов живым оборотом
(checklib.repl_learn — настоящий путь реплики):

1. ВИД «СВОДКА» — вопрос «что ты знаешь про X» после урока:
   ответ ветви длинный и переменный (шапка + факты), проход двойника
   ограничен потолком TWIN_STEPS=10 слов.
2. ВИД «ФАКТ» — вопрос «что такое X» после определения: ответ короче,
   но содержит предмет урока переменным числом слов.
3. ВИД «УРОК» — подтверждение выслушанного «X — это Y»: шаблон
   «Услышал и запомнил: …» с переменными X и Y.

Замеры самодостаточны и НЕ зависят от кода будущего этапа.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import repl_learn  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from agi.core import absorbtwin  # noqa: E402


def _probe_summary() -> None:
    """Вид «сводка»: повторные вопросы о выученном слове."""
    state = AppState(ram=True)
    repl_learn("мурена — это рыба", state)
    repl_learn("мурена живёт в реке", state)
    for turn in range(1, 9):
        reply, reason, _ = repl_learn("что ты знаешь про мурену", state)
        walked = absorbtwin.walk(state.embed, state.embed.own.tail_words())
        words = absorbtwin._reply_words(state.embed, reply)
        same = walked == words
        print("  сводка {:>2}: дословно={} (walk {} слов / ответ {} слов)".format(
            turn, same, len(walked), len(words)))
    row = state.twin.rows().get("сводка") or {}
    print("  склад «сводка»: {}".format(row))


def _probe_fact() -> None:
    """Вид «факт»: повторные вопросы «что такое X»."""
    state = AppState(ram=True)
    repl_learn("лангуст — это рак", state)
    for turn in range(1, 9):
        reply, reason, _ = repl_learn("что такое лангуст", state)
        walked = absorbtwin.walk(state.embed, state.embed.own.tail_words())
        words = absorbtwin._reply_words(state.embed, reply)
        same = walked == words
        print("  факт {:>2}: дословно={} (walk {} / ответ {})".format(
            turn, same, len(walked), len(words)))
    row = state.twin.rows().get("факт") or {}
    print("  склад «факт»: {}".format(row))


def _probe_lesson() -> None:
    """Вид «урок»: повторные выслушивания одного определения."""
    state = AppState(ram=True)
    for turn in range(1, 9):
        reply, reason, _ = repl_learn("тайга — это лес", state)
        walked = absorbtwin.walk(state.embed, state.embed.own.tail_words())
        words = absorbtwin._reply_words(state.embed, reply)
        same = walked == words
        print("  урок {:>2}: дословно={} (walk {} / ответ {})".format(
            turn, same, len(walked), len(words)))
    row = state.twin.rows().get("урок") or {}
    print("  склад «урок»: {}".format(row))


def main() -> None:
    print("== Проба 1: вид «сводка» (длинный переменный ответ)")
    _probe_summary()
    print("== Проба 2: вид «факт» (короткий ответ с переменным предметом)")
    _probe_fact()
    print("== Проба 3: вид «урок» (подтверждение с переменными X/Y)")
    _probe_lesson()
    print()
    print("ВЕРДИКТ ПРОБЫ (записан ревизией 78 разбора, живым замером):")
    print("(1) ЧЕСТНАЯ кривая вида «из разговора» (сверка ВНУТРИ оборота):")
    print("    0,0,1,2,3,4,5,6 из 8 — ГОТОВНОСТЬ на 8-й встрече, живой")
    print("    оборот ПОДТВЕРДИЛ поглощение БЕЗ нового кода (готовность")
    print("    параметризована видом с этапа 277): «тайга — это лес»")
    print("    с 8-й встречи звучит «сказали разговоре тайга лес».")
    print("(2) ВИД «СВОДКА» поглощаем (кривая та же), НО поглощённый")
    print("    ответ — «всё знаю мурену»: ПЕРВАЯ строка ответа ветви,")
    print("    факты сводки ТЕРЯЮТСЯ (сверка двойника — по первой")
    print("    строке, валюта модели себя; поглощение отдаёт работу")
    print("    ЦЕЛИКОМ) — честная граница, материал этапа 279:")
    print("    порождение длинных ответов обязано быть полным или НЕ")
    print("    БРАТЬ работу длинных ответов.")
    print("(3) Прямой замер walk ПОСЛЕ учёбы (как в пробах 1–3 выше)")
    print("    даёт 8/8 — это мера обученной цепи, НЕ поглощаемость:")
    print("    анти-самоэхо жив, сверка всегда ДО учёбы.")


if __name__ == "__main__":
    main()
