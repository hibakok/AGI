# -*- coding: utf-8 -*-
"""Тексты показа причин: как модуль причин говорит с человеком (этап 274).

Гигиена потолка 500 строк (прецедент — sanstext.py этапа 174 и
reltalk.py этапа 250): тексты показа причин жили внутри causelisten.py;
этап 274 (три новые дороги причины) довёл файл до 583 строк — выше
потолка кода этапа 268. Тексты переезжают сюда дословно; вызовы —
causetext.<имя>, ни один текст не изменился.

Кирпичики (по методике):

- heard(subject, link, value, reason) — показ выслушанной причины:
  «Услышала причину: «X» — R — «Y» — потому что «Z». Причину
  запомнила; утверждение — знанием»;
- again(subject, link, value) — повтор причины: не спор (та же
  правда);
- pending(portion, reason) — причина-кандидат ДО выученной связи:
  причина запомнена, связь ещё не знаю (этап 274);
- bare(subject, relation, value, reason) — голая причина закрывает
  ждущую зону (показ hear_bare);
- why(subject, relation, value, reason_value) — ответ на «почему
  X R Y» из памяти причин.

Этап 271/274: пустое значение и пустая связь не печатаются —
«камень — падает — потому что», «вода — мокрая — потому что»,
без «— —» из пустых сторон ключа.

Модуль — часть причин: знает только строки показа; ни про консоль,
ни про хранение, ни про порядок мышления.
"""
from __future__ import annotations


def _sides(subject: str, link: str, value: str) -> str:
    """Стороны порции для показа: пустая связь/значение молчат.

    Этап 271: пустое значение (бесхвостая связь) не печатается.
    Этап 274: пустая связь (предикат-порция «вода мокрая») тоже
    не печатается — «вода — «мокрая»», без «— —» из пустой связи.
    """
    shown_link = " — {}".format(link) if link else ""
    shown_value = " — «{}»".format(value) if value else ""
    return "«{}»{}{}".format(subject, shown_link, shown_value)


def heard(subject: str, link: str, value: str, reason: str) -> str:
    """Показ выслушанной причины: причина и порция одним ответом."""
    return ("Услышала причину: {} — потому что «{}». "
            "Причину запомнила; утверждение — знанием."
            .format(_sides(subject, link, value), reason))


def again(subject: str, link: str, value: str) -> str:
    """Повтор причины — не спор: та же правда."""
    return "Причину «{} — {} — {}» я уже слышала — повтор." \
        .format(subject, link, value)


def pending(portion: str, reason: str) -> str:
    """Причина-кандидат ДО выученной связи (этап 274)."""
    return ("Услышала причину: «{}» — потому что «{}». "
            "Причину запомнила; связь «{}» ещё не знаю — "
            "повторите её, и она родится."
            .format(portion, reason, portion))


def bare(subject: str, relation: str, value: str, reason: str) -> str:
    """Показ голой причины, закрывшей ждущую зону (hear_bare)."""
    shown_value = " — «{}»".format(value) if value else ""
    return ("Поняла причину: «{}» — {}{} — потому что «{}». "
            "Причина запомнена — спросите «почему» снова."
            .format(subject, relation, shown_value, reason))


def why(subject: str, relation: str, value: str, reason_value: str) -> str:
    """Ответ на «почему X R Y» причиной из разговора."""
    return ("Почему {} — потому что «{}» (из разговора)."
            .format(_sides(subject, relation, value), reason_value))
