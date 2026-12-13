# -*- coding: utf-8 -*-
"""Предикаты свидетеля связей: чистая проверка для ворот (этап 257).

ЭТАП 257 (столп «Понимание — данные», живая проба ДО кода —
tools/probe257_before.py): разрыв, который не видела ни одна
ревизия. В ЕСТЕСТВЕННОМ порядке обучения — ВЫСКАЗЫВАНИЯ ВПЕРЁД,
вопросы потом — вторая фраза пары СЪЕДАЛАСЬ МНЕНИЕМ раньше
выслушивания связей («кит дышит лёгкими» — мнение о предмете
«кит дышит»: корень «лёгк» оценочного «лёгкий» совпал с «лёгками»
— творительным падежом «лёгкое», органом дыхания), и связь
не рождалась вовсе, знание не писалось нигде — попрание
требований 2/3 цели (обучение скармливанием данных): пользователь
не обязан знать, что его урок умрёт в чужом словаре ветви мнений.

Модуль — предикаты (та же философия, что zonelesson.waiting
этапа 238: чистая проверка, ничего не меняет): stated.reply
спрашивает ДО мнения и смысла ролей, поняла бы ли ветвь связей
эту фразу; запись остаётся в relationlisten.heard — одно место
на все живые пути. Гигиена потолка 500 строк relationlisten.py:
три кирпичика переехали сюда целиком (прецеденты — reltalk.py
и relquestion.py из relationlisten.py этапов 177/250).

Кирпичики модуля (по методике: вход, выход, функция):

- evidence(фраза, state) -> bool — поняла бы ли ветвь связей:
  «не»-отрицание при известной связи, установленная связь
  или пара кандидатов (ворота stated.reply);
- witness(слова, state) -> разбор / None — пара «свежая фраза +
  кандидат склада»: (субъект, значение, субъект свидетеля,
  значение свидетеля); чистый предикат, ничего не пишет;
- match(слова, state) -> разбор-пары / None — один поиск
  на две дороги (ворота и запись в relationlisten._learn_by_
  repeat): (связь, ключ кандидата, субъект, значение, слова
  свидетеля ДО, слова ПОСЛЕ); дубль фразы и одинаковые стороны
  — не свидетель; «?»-расспрос и «не» не разбираются вовсе.

Свидетельство ПОЗИТИВНО (правило этапа): ворота не пропускают
мимо мнения фразу, которую связи не поняли бы. Детерминизм:
перебор кандидатов в порядке прихода, длиннее — главнее.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

from . import relatenegate, roleparse, text
# Гигиена этапа 257: константы и разборы — общие с ветвью
# выслушивания (relationlisten); импорт вниз, как у всех ветвей.
from .relationlisten import (
    MIN_WORDS, MAX_WORDS, _speakable, _words, parse_known, segment)

if TYPE_CHECKING:  # AppState — только аннотации
    from .state import AppState


def evidence(phrase: str, state: "AppState") -> bool:
    """Свидетельство выслушивания связей: фраза будет понята / bool.

    Правда, если хоть одна дорога relationlisten.heard поняла бы
    фразу: «не»-отрицание при известной связи (relatenegate.
    negation — свой путь, но он СВЯЖЕТ фразу: «кит не дышит
    лёгкими» — отрицание, а не мнение о предмете «кит не дышит»);
    установленная связь (parse_known: «сова дышит лёгкими»
    при выученной «дышит» — разбор, а не мнение); пара кандидатов
    (witness: «кит дышит лёгкими» после «акула дышит жабрами» —
    готовое рождение). Ложь — ни одна дорога не поняла бы
    (мнение и смысл живут прежним порядком). Предикат ничего
    не пишет: чистка филлеров и ворот — та же, что у heard
    (одно правило на оба входа).
    """
    words = _words(phrase)
    while words and words[0] in roleparse.FILLERS:
        words = words[1:]
    if not (MIN_WORDS <= len(words) <= MAX_WORDS):
        return False
    if not _speakable(words):
        return False
    if text.asked(phrase):
        return False
    if relatenegate.negation(words, state.relations) is not None:
        return True
    if parse_known(words, state.relations) is not None:
        return True
    return witness(words, state) is not None


def witness(words: List[str], state: "AppState"
            ) -> Optional[Tuple[str, str, str, str]]:
    """Пара «свежая фраза + кандидат»: (субъект, значение,
    субъект свидетеля, значение свидетеля) / None.

    Пара — как урок зоны (этап 237): свежая фраза-высказывание
    + кандидат склада с той же структурой (общий строго
    внутренний кусок segment, непустые стороны у обеих) —
    готовое рождение связи. Чистый предикат: ничего не пишет
    (запись — в relationlisten.heard, одно место); зовётся
    воротами evidence и проверками этапа.
    """
    if not (MIN_WORDS <= len(words) <= MAX_WORDS):
        return None
    if not _speakable(words):
        return None
    found = match(words, state)
    if found is None:
        return None
    _piece, _candidate, subject, value, other_before, other_after = found
    return (subject, value, " ".join(other_before),
            " ".join(other_after))


def match(words: List[str], state: "AppState"
          ) -> Optional[Tuple[Tuple[str, ...], str, str, str,
                              List[str], List[str]]]:
    """Поиск пары: (связь, ключ кандидата, субъект, значение,
    слова свидетеля ДО, слова свидетеля ПОСЛЕ) / None.

    Тот же перебор, что и раньше жил внутри _learn_by_repeat
    (один порядок честности: общий кусок длиннее — главнее,
    при равных — раньше; дубль фразы и одинаковые стороны —
    не свидетель), но ЧИСТЫЙ: ничего не пишет, не учит,
    не забывает — только находит. Один поиск на две дороги
    этапа 257: ворота stated.reply (witness) и запись (heard
    через _learn_by_repeat) — задвоения перебора нет.
    """
    best: Optional[Tuple[Tuple[str, ...], str, str, str, str]] = None
    for candidate in state.relations.candidates():
        other = _words(candidate)
        if not (MIN_WORDS <= len(other) <= MAX_WORDS):
            continue
        if other == words:
            continue  # дубль фразы: не доказательство повтора (себя)
        found = segment(words, other)
        if found is None:
            continue
        piece, before, after, other_before, other_after = found
        subject = " ".join(before)
        value = " ".join(after)
        witness_subject = " ".join(other_before)
        witness_value = " ".join(other_after)
        if not subject or not value:
            continue
        if not witness_subject or not witness_value:
            continue
        if subject == witness_subject and value == witness_value:
            continue  # один и тот же разбор — нового повтора нет
        if best is None or len(piece) > len(best[0]):
            best = (piece, candidate, subject, value,
                    witness_subject, witness_value)
    if best is None:
        return None
    piece, candidate, subject, value, witness_subject, witness_value = best
    return (piece, candidate, subject, value,
            witness_subject.split(), witness_value.split())
