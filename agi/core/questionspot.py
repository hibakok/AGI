# -*- coding: utf-8 -*-
"""Положение вопросного слова: любое место фразы (этап 244).

Гигиена потолка 500 строк roleparse.py: чистые кирпичики ПОЛОЖЕНИЯ
вопросного слова переехали сюда по прецеденту mindimports.py
(перенос без изменения смысла; вызовы zonelesson._zone_head
и tailask.tail_question работают через переэкспорт roleparse —
старый код и проверки зовут roleparse.question_head как раньше).

ЭТАП 244 (ревизия 48 «Критического разбора», блокатор 1 — формы
вопросов: данные, не код; живая проба ДО кода —
tools/probe244_qmiddle.py): вопросное слово в СЕРЕДИНЕ фразы
(«кит дышит каким органом», «кит каким органом дышит») не
слышалось вовсе — ни зоной (голова зоны брала слово только
с краёв), ни вопросом по связи (tailask: последнее слово).
Положение — функция поиска, не список позиций. Один источник
правды для зоны (zonelesson._zone_head) и вопроса по связи
(tailask): обе ветви зовут ЭТИ функции, копий не держат.

Правила честности (как у спорящих ролей, этап 65):
- несколько вопросных слов в фразе — спорят, о чём спросили:
  честное молчание (None);
- голова короче двух слов — не вопрос (не несёт ни субъекта,
  ни связи);
- заполнители с краёв головы срезаются, как у зон прежде.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import text


def question_at(words: List[str]) -> Optional[Tuple[int, str]]:
    """Позиция вопросного слова: (индекс, слово) / None.

    Ищет ВОПРОСНОЕ слово (врождённый словарь QUESTION_WORDS — одно
    место правды) в любом месте фразы. Несколько вопросных слов —
    спорят, о чём спросили: честное молчание (None), как у спорящих
    ролей (этап 65). Пустая фраза — None.
    """
    found: List[int] = []
    for index, word in enumerate(words):
        if _is_question_word(word):
            found.append(index)
    if len(found) != 1:
        return None
    return found[0], words[found[0]]


def _is_question_word(word: str) -> bool:
    """Слово — вопросное (врождённый словарь roleparse).

    Обратный вызов вместо импорта словаря: модуль положения
    не тянет весь roleparse (тот же договор, что у чистого
    понимания против ветвей фактов).
    """
    from . import roleparse  # лениво: словарь — у понимания

    return word in roleparse.QUESTION_WORDS


def question_head(words: List[str]) -> Optional[List[str]]:
    """Голова вопроса без вопросного слова: список слов / None.

    Вопросное слово узнаётся в любом месте (question_at) и вырезается
    из фразы: «кит каким органом дышит» -> [кит, органом, дышит];
    «кит дышит чем» -> [кит, дышит]; «чем дышит кит» -> [дышит, кит].
    Порядок слов вокруг вопросного сохраняется как сказали — голова
    живёт в порядке живой речи. Заполнители с краёв (FILLERS) честно
    срезаются, как у зон прежде. Голова короче двух слов — не вопрос
    (не несёт ни субъекта, ни связи); второе вопросное слово в голове
    после среза — спорный вопрос, честное молчание.
    """
    from . import roleparse  # лениво: FILLERS — у понимания

    place = question_at(words)
    if place is None:
        return None
    index, _word = place
    head = words[:index] + words[index + 1:]
    while head and head[0] in roleparse.FILLERS:
        head = head[1:]
    while head and head[-1] in roleparse.FILLERS:
        head = head[:-1]
    if len(head) < 2:
        return None
    for word in head:
        if _is_question_word(word):
            return None
    return head
