"""Мышление: ответы на свободную речь (всё, что не команды).

Кирпичики-рефлексы: каждый рефлекс — маленькая функция ответа и одна
строка в списке REFLEXES. Новый рефлекс добавляется в одном месте.
"""
from __future__ import annotations

import re
from collections import namedtuple
from typing import Callable, List

from . import identity
from .state import AppState

# Рефлекс: any_of — слова-синонимы (в речи должно быть хотя бы одно),
# all_of — слова, которые должны быть в речи все сразу (для фраз вроде «как дела»),
# respond — функция ответа.
Reflex = namedtuple("Reflex", ["any_of", "all_of", "respond"])


def normalize(text: str) -> str:
    """Приводит текст к нижнему регистру и убирает знаки препинания."""
    cleaned = re.sub(r"[^\w\s]", " ", text.lower())
    return " ".join(cleaned.split())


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
    Reflex(frozenset({"привет", "здравствуй", "здравствуйте", "хай", "hello", "hi"}),
           frozenset(), _greeting),
    Reflex(frozenset(), frozenset({"как", "дела"}), _mood),
    Reflex(frozenset({"спасибо", "благодарю", "спс", "thanks"}),
           frozenset(), _thanks),
    Reflex(frozenset({"пока", "свидания", "прощай", "bye"}),
           frozenset(), _farewell),
]


def _matches(reflex: Reflex, words: set) -> bool:
    """Рефлекс подходит, если есть все слова all_of и хотя бы одно из any_of."""
    if not reflex.all_of <= words:
        return False
    if reflex.any_of and not (reflex.any_of & words):
        return False
    return True


def fallback(text: str) -> str:
    """Ответ, когда ни один рефлекс не подошёл."""
    return (
        "Мне пока нечего ответить на это — я на ранней стадии развития. "
        "Напиши «помощь», чтобы увидеть, что я уже умею."
    )


def think(text: str, state: AppState) -> str:
    """Главный кирпичик мышления: подбирает ответ на свободную речь."""
    words = set(normalize(text).split())
    for reflex in REFLEXES:
        if _matches(reflex, words):
            return reflex.respond(text)
    return fallback(text)
