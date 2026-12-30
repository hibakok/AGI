# -*- coding: utf-8 -*-
"""Разведка 492: связывание «предмет → определение» после одного урока школы.

Строит ОЗУ-состояние с 12 определениями (как проверка 491), учит один
урок и печатает: доли взглядов в смеси, для каждого самовопроса —
предложение ученика с вероятностями слов против ответа учителя, а для
вопроса о вороне — разбор порождения слово за словом (масса и
сосредоточенность связки, вентиль). До этапа 492 тот же замер давал
дословно 2 из 12 и связующее слово с вероятностью 0,002–0,01.

Запуск: python3 scripts/probe492_bind.py
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

os.environ.setdefault("AGI_STREAM_TINY", "1")

from agi.core import apprentice, mind, school  # noqa: E402
from stage491_check import _taught  # noqa: E402


def _exact(state, question: str) -> bool:
    """Дословно ли предложение ученика повторяет ответ учителя на вопрос."""
    teacher, _reason, _confidence = mind.think_with_source(question, state)
    proposal = apprentice.propose(question, state)
    if proposal is None:
        return False
    return apprentice.words(" ".join(proposal[0])) == apprentice.words(teacher)


def _line(state, question: str) -> str:
    """Одна строка замера: вопрос, ответ ученика, уверенность, вероятности слов."""
    proposal = apprentice.propose(question, state)
    text = " ".join(proposal[0]) if proposal else "—"
    mark = "ОК " if _exact(state, question) else "МИМ"
    sure = "уверенно" if proposal and apprentice._sure(proposal[1]) else "неуверенно"
    probs = " ".join("{:.2f}".format(one) for one in proposal[1]) if proposal else ""
    return "{} {:<22} {:<58} {} {}".format(mark, question, text, sure, probs)


def main() -> None:
    """Замер: до урока и после — дословно, уверенность, пошаговый разбор."""
    state = _taught()
    asked = school.questions(state)
    before = sum(_exact(state, one) for one in asked)
    school.lesson(state)
    after = sum(_exact(state, one) for one in asked)
    stream = state.stream
    print("дословно: до урока {} из {} / после {} из {}".format(before, len(asked), after, len(asked)))
    print("доли: куски {:.2f} веса {:.2f} глубина {:.2f} кора {:.2f} повтор {:.2f} связка {:.2f}; связей {}".format(
        stream.share, stream.wshare, stream.dshare, stream.nshare, stream.cshare, stream.ashare, len(stream.assoc)))
    for question in asked:
        print(_line(state, question))
    ctx = stream.context("что такое ворона?")
    found = stream.forecast(ctx)
    if found is None:
        return
    ids, probs, _ended = found
    for step in range(len(ids) + 1):
        so_far = ids[:step]
        spread = stream._assoc_spread(ctx + so_far)
        text = " ".join(stream.vocab.word_of(one) or "?" for one in so_far[-3:])
        if step < len(ids):
            sym = ids[step]
            base, focus = (spread[0].get(sym, 0.0), spread[1].get(sym, 0.0)) if spread else (0.0, 0.0)
            print("после [{:}] -> {:<9} p={:.2f} связка: масса {:.2f} сосредоточенность {:.2f} вентиль {:.2f}".format(
                text, stream.vocab.word_of(sym), probs[step], base, focus, stream._assoc_gate(ctx + so_far)))
        else:
            print("после [{:}] -> конец".format(text))


if __name__ == "__main__":
    main()
