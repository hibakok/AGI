# -*- coding: utf-8 -*-
"""Связи в мышлении: вопрос -> ответ по памяти «слова, сказанные вместе» (этап 519).

Шов обучаемой памяти agi/stream/bindings.py в реестр ветвей (skillreg, ветвь
«связи», ярус 1 — знание из разговора, как память эпизодов). Вопрос фразы
(знак «?» или вопросное слово — делитель эпизодов) словами идёт в память;
уверенный ответ показывается с предложением-источником в причине. Вопрос
без уверенного ответа молчит — фраза идёт дальше по реестру.

Вход — фраза и состояние; выход — (ответ, причина, уверенность, вид) или None.
Кирпичики: reply (фраза -> ответ или None), measure (фраза + вид ответившей
ветви -> счётчик «связи могли ответить»).
"""
from __future__ import annotations

from typing import Optional, Tuple

from ..stream.episodes import Episodes

KIND = "связи"
SAFE = (MemoryError, OverflowError, ValueError, RuntimeError, KeyError, AttributeError)


def measure(phrase: str, state, kind: str) -> None:
    """Мера замещения ветвей (этап 520): ответила ли другая ветвь там, где связи могли бы ответить.

    Счётчик bindings.could[вид ветви] растёт, когда память связей уверенно
    отвечает на вопрос, на который только что ответила рукописная ветвь kind.
    По росту этой меры ветвь становится только учителем и удаляется.
    """
    stream = state.stream
    try:
        for ids, asked, _ in Episodes.sentences(phrase, stream.vocab, stream.question_word):
            if not asked:
                continue
            stream.bindings.skip = frozenset(stream.question_word or ())
            if stream.bindings.ask(stream.vocab.decode(ids), probe=True) is not None:
                stream.bindings.could[kind] = stream.bindings.could.get(kind, 0) + 1
    except SAFE:
        return


def reply(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Ответ по памяти связей: первое предложение-вопрос фразы, на которое память уверенно отвечает."""
    stream = state.stream
    try:
        for ids, asked, _ in Episodes.sentences(phrase, stream.vocab, stream.question_word):
            if not asked:
                continue
            stream.bindings.skip = frozenset(stream.question_word or ())
            found = stream.bindings.ask(stream.vocab.decode(ids))
            if found is None:
                continue
            return found.text(), found.reason(), found.confidence(), KIND
    except SAFE:
        return None
    return None
