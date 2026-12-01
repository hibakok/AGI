"""Врождённые рефлексы: ответы на приветствие, настроение, благодарность.

Кирпичик мышления (core/mind.py): рефлекс — маленькая функция ответа
и одна строка в списке REFLEXES. Как добавить свой — раздел 8
docs/METHODOLOGY.md. Модуль не знает ни про консоль, ни про хранение —
только про модель себя (identity): приветствие называет имя программы.
"""
from __future__ import annotations

from collections import namedtuple
from typing import Callable, List

from . import identity

# Рефлекс: name — имя для объяснений («почему»), any_of — слова-синонимы
# (в речи должно быть хотя бы одно), all_of — слова, которые должны быть
# в речи все сразу (для фраз вроде «как дела»), respond — функция ответа.
Reflex = namedtuple("Reflex", ["name", "any_of", "all_of", "respond"])


def _greeting(_: str) -> str:
    """Ответ на приветствие."""
    return "Здравствуй! Я — {}. Чем могу помочь?".format(identity.NAME)


def _mood(_: str) -> str:
    """Ответ на «как дела»."""
    return "У меня всё стабильно: модули работают, память под рукой. А у тебя как?"


def _thanks(_: str) -> str:
    """Ответ на благодарность."""
    return "Всегда пожалуйста!"


def _farewell(_: str) -> str:
    """Ответ на прощание."""
    return "До встречи! Напиши «выход», если хочешь завершить программу."


REFLEXES: List[Reflex] = [
    Reflex("приветствие",
           frozenset({"привет", "здравствуй", "здравствуйте", "хай", "hello", "hi"}),
           frozenset(), _greeting),
    Reflex("настроение", frozenset(), frozenset({"как", "дела"}), _mood),
    Reflex("благодарность",
           frozenset({"спасибо", "благодарю", "спс", "thanks"}),
           frozenset(), _thanks),
    Reflex("прощание",
           frozenset({"пока", "свидания", "прощай", "bye"}),
           frozenset(), _farewell),
]


def _matches(reflex: Reflex, words: set) -> bool:
    """Рефлекс подходит, если есть все слова all_of и хотя бы одно из any_of."""
    if not reflex.all_of <= words:
        return False
    if reflex.any_of and not (reflex.any_of & words):
        return False
    return True
