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
  «не»-отрицание при известной связи, установленная связь,
  пара кандидатов (ворота stated.reply) или свидетель подлежащего
  (этап 259);
- witness(слова, state) -> разбор / None — пара «свежая фраза +
  кандидат склада»: (субъект, значение, субъект свидетеля,
  значение свидетеля); чистый предикат, ничего не пишет;
- match(слова, state) -> разбор-пары / None — один поиск
  на две дороги (ворота и запись в relationlisten._learn_by_
  repeat): (связь, ключ кандидата, субъект, значение, слова
  свидетеля ДО, слова ПОСЛЕ); дубль фразы и одинаковые стороны
  — не свидетель; «?»-расспрос и «не» не разбираются вовсе;
- subject_witness(фраза, state) -> bool (этап 259) — свидетель
  подлежащего: правдоподобный ПЕРВЫЙ урок новой связи о предмете,
  о котором уже есть знание, при хрупком сигнале мнения в хвосте
  (корень совпал, форма косвенная); чистый предикат.

Свидетельство ПОЗИТИВНО (правило этапа): ворота не пропускают
мимо мнения фразу, которую связи не поняли бы. Детерминизм:
перебор кандидатов в порядке прихода, длиннее — главнее.

ЭТАП 259 (столп «Понимание — данные», живая проба ДО кода —
tools/probe259_before.py; главный остаток ревизии 58): ПЕРВОЕ
высказывание новой связи с оценочным корнем хвоста («кит дышит
лёгкими» ДО всякой пары) падало в МНЕНИЕ — свидетельство этапа
257 требует пары или известной связи, у первого высказывания их
нет, корень «лёгк» совпал с «лёгкими» (творительный падеж
«лёгкое», орган дыхания) — и урок умирал молча: факт не писался,
кандидат не хранился, связь «дышит» не рождалась НИКОГДА (вторая
фраза пары оставалась без свидетеля). Попрание требований 2/3
цели: пользователь, первый раз говорящий новую связь о предмете,
чьей формой хвоста владеет словарь оценок, терял урок молча —
и в телеграфной речи тоже. Новый свидетель — подлежащее: у головы
фразы УЖЕ есть знание (subject_lookup — предмет разговора знаком
памяти) + хвост-оценка ХРУПКА (opinionhear.fragile_tail: корень
совпал, а форма — косвенный падеж, не предикат мнения) — связям
эту фразу понимать правдоподобнее, чем мнению: фраза идёт
кандидатом склада и переживает встречу второй фразы пары. Мнение
при этом НЕ тронуто: сильные сигналы (глагол — verb_led,
номинативный предикат — «кофе вкусный») живут у мнения, батарея
настоящих мнений обязательна проверкой этапа.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

from . import factindex, relatenegate, roleparse, text
# Гигиена этапа 257: константы и разборы — общие с ветвью
# выслушивания (relationlisten); импорт вниз, как у всех ветвей.
from .opinionhear import fragile_tail
from .relationlisten import (
    MIN_WORDS, MAX_WORDS, _speakable, _words, parse_known, segment)

if TYPE_CHECKING:  # AppState — только аннотации
    from .state import AppState

# Личные местоимения — не подлежащие фактов (этап 259): знание
# «про я» не рождается, свидетель подлежащего про них молчит.
# Список СВОЙ — изоляция ветвей (прецедент NON_SUBJECT у anaphora:
# чужие фильтры не переиспользуются).
PERSONAL_PRONOUNS = frozenset((
    "я", "ты", "он", "она", "оно", "мы", "вы", "они",
    "меня", "тебя", "его", "её", "ею", "нас", "вас", "их",
    "мне", "тебе", "ему", "ей", "нам", "вам", "им",
))


def evidence(phrase: str, state: "AppState") -> bool:
    """Свидетельство выслушивания связей: фраза будет понята / bool.

    Правда, если хоть одна дорога relationlisten.heard поняла бы
    фразу: «не»-отрицание при известной связи (relatenegate.
    negation — свой путь, но он СВЯЖЕТ фразу: «кит не дышит
    лёгкими» — отрицание, а не мнение о предмете «кит не дышит»);
    установленная связь (parse_known: «сова дышит лёгкими»
    при выученной «дышит» — разбор, а не мнение); пара кандидатов
    (witness: «кит дышит лёгкими» после «акула дышит жабрами» —
    готовое рождение); свидетель подлежащего (этап 259: «кит
    дышит лёгкими» ПЕРВОЙ фразой — у «кит» уже есть знание,
    хвост хрупок корнем — фразе жить кандидатом, а не мнением).
    Ложь — ни одна дорога не поняла бы (мнение и смысл живут
    прежним порядком). Предикат ничего не пишет: чистка филлеров
    и ворот — та же, что у heard (одно правило на оба входа).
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
    if witness(words, state) is not None:
        return True
    return subject_witness(phrase, state)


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


def subject_witness(phrase: str, state: "AppState") -> bool:
    """Свидетель подлежащего: первый урок новой связи о ЗНАКОМОМ
    предмете при хрупком сигнале мнения / bool (этап 259).

    Правда, если ВСЁ сразу: фраза — правдоподобный кандидат связей
    (3–8 слов, высказывание без маркеров, без «?»-интонации);
    голова — подлежащее фактов (слово с буквами, не местоимение
    и не «не»); хвост несёт ХРУПКИЙ сигнал оценки (opinionhear.
    fragile_tail: корень совпал с оценкой, а форма слова —
    косвенный падеж, не предикат мнения); и главное — подлежащему
    УЖЕ ЕСТЬ ЗНАНИЕ (factindex.subject_lookup: предмет разговора
    знаком памяти как субъект факта). Тогда связям понимать фразу
    правдоподобнее, чем мнению: урок живёт кандидатом склада,
    вторая фраза пары рождает связь, факт пишется с ПЕРВОЙ встречи.

    Честные границы (живой пробой этапа): без знания о подлежащем
    свидетель молчит — мнение слышит, как раньше (знание о предмете
    и есть довод, что говорят УРОК о нём, а не оценку); сильные
    сигналы мнения не тронуты вовсе — глагольный оборот ловит
    verb_led ДО этих ворот, номинативный предикат («кофе вкусный»)
    хрупким не бывает. Предикат чист: ничего не пишет.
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
    head = words[0]
    if head in PERSONAL_PRONOUNS or head == relatenegate.NOT:
        return False
    if not any(char.isalpha() for char in head):
        return False
    if not fragile_tail(words[-1]):
        return False
    return factindex.subject_lookup(state.memory, head) is not None
