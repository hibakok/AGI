# -*- coding: utf-8 -*-
"""Один оборот выбора ответа: что было предложено, что показано, чем закончилось.

Choice живёт только между двумя репликами. Исход ставит choice.close по следующей
реплике. Явная поправка обучает сразу две вещи: показанный ответ неудачен, а ответ
учителя, совпавший с альтернативой ума, — удачная альтернатива. Обычный переспрос
штрафует только показанный ответ: непоказанный учитель ещё не доказал свою правоту.

Кирпичики: remember(...) — запомнить показанное; close(state, reaction, corrected)
-> исход или None. Долгосрочные числа хранит Policy, а не этот временный объект.
"""
from __future__ import annotations

from typing import List, Optional

from . import text
from .policy import Candidate


class Choice:
    """Кандидаты и фактически показанный голос одного оборота."""

    def __init__(self, question: str, candidates: List[Candidate], selected: Optional[Candidate],
                 teacher: str, spoke: bool, unanswered: bool) -> None:
        self.question = question
        self.candidates = candidates
        self.selected = selected
        self.teacher = teacher
        self.spoke = spoke
        self.unanswered = unanswered


def remember(state, question: str, candidates: List[Candidate], selected: Optional[Candidate],
             teacher: str, spoke: bool, unanswered: bool) -> None:
    """Сохранить оборот в состоянии до следующей реплики."""
    state.mind_spoken = spoke
    state.mind_choice = Choice(question, candidates, selected, teacher, spoke, unanswered)


def _same(left: str, right: str) -> bool:
    """Текстовое совпадение без регистра и знаков препинания."""
    return text.words(left) == text.words(right)


def close(state, reaction: str, corrected: bool) -> Optional[bool]:
    """Закрыть прошлый оборот исходом и обучить политику; None — оборота не было."""
    choice = getattr(state, "mind_choice", None)
    state.mind_choice = None
    if choice is None:
        return None
    repeated = _same(choice.question, reaction)
    good = not corrected and not repeated and not choice.unanswered
    changed = False
    if choice.selected:
        state.mind.policy.note(choice.question, choice.selected[0], choice.selected[3], good)
        changed = True
    # Непоказанный учитель — доказанная альтернатива только при явной поправке.
    if corrected and choice.spoke and choice.teacher:
        for one in choice.candidates:
            if (not choice.selected or one[0] != choice.selected[0]) and _same(one[0], choice.teacher):
                state.mind.policy.note(choice.question, one[0], one[3], True)
                changed = True
                break
    # Учитель был показан: совпавший с ним кандидат получает тот же исход.
    if not choice.spoke and choice.teacher:
        for one in choice.candidates:
            if _same(one[0], choice.teacher):
                state.mind.policy.note(choice.question, one[0], one[3], good)
                changed = True
                break
    if changed:
        state.mind.dirty = True
    return good
