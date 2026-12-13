# -*- coding: utf-8 -*-
"""Тексты выслушивания связей: ответы «из разговора» (гигиена этапов 250–251).

До этой гигиены кирпичики жили в relationlisten.py (этапы 177+218);
этап 250 добавил ворота интонации, и файл перешагнул потолок методики
500 строк. Прецедент деления — statetalk из stated тем же шагом
(а до него embedwords из embed, этап 188): сюда переезжают кирпичики
ТЕКСТОВ ответов, разбор и склад остаются в relationlisten. Перенос
без изменения смысла: одно и то же поведение, проверено полным
selfcheck.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

if TYPE_CHECKING:  # только для подсказок типов — цикла импортов нет
    # (reltalk зовётся из relationlisten, которого зовёт state:
    # прямой импорт AppState создал бы цикл; прецедент — factanswer)
    from .state import AppState


def dispute(state: AppState, subject: str,
            relation: Tuple[str, ...]) -> str:
    """Строка спора фактов-связей при записи (мост к relquestion) / «».

    Спор называется в момент записи — как dispute_note у «это»-троек
    (этап 61). Текст живёт в relquestion (модуль отображения связей);
    импорт ленивый (relquestion импортирует parse_known из
    relationlisten — прямой создал бы цикл; прецедент — ленивые
    opinion/meaninglisten в stated).
    """
    from . import relquestion

    return relquestion.dispute_note(state, subject, relation)


def known_reply(subject: str, relation: Tuple[str, ...],
                value: str) -> Tuple[str, str, str]:
    """Ответ услышанной связью: тот же тон, что у talk_reply (statetalk)."""
    link = " ".join(relation)
    return ("Услышал и запомнил: «{}» — {} — «{}»."
            .format(subject, link, value),
            "из разговора: вы сказали «{}» — {} — «{}»"
            .format(subject, link, value),
            "скорее уверен")


def learned_reply(piece: Tuple[str, ...], witness: str, subject: str,
                  value: str, applied: int) -> Tuple[str, str, str]:
    """Ответ с честной пометкой научения: связь — вывод из повтора.

    Пометка звучит только при ВЫУЧИВАНИИ (первая встреча связи);
    сам факт — услышанный человеком («скорее уверен»), выводом
    является понимание СВЯЗИ, не факта.
    """
    link = " ".join(piece)
    note = (" Связь «{}» я поняла сама: она повторилась в двух ваших "
            "фразах («{}») — вывод, не факт.".format(link, witness))
    if applied == 1:
        note += " И ещё одну прошлую фразу поняла задним числом."
    elif applied > 1:
        note += " И ещё {} прошлых фраз поняла задним числом.".format(applied)
    return ("Услышал и запомнил: «{}» — {} — «{}»."
            .format(subject, link, value) + note,
            "из разговора: вы сказали «{}» — {} — «{}»"
            .format(subject, link, value),
            "скорее уверен")
