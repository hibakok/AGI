# -*- coding: utf-8 -*-
"""Слова связи: какие слова предложения несут знание и как называть их кратко.

Знание предложения — его ЗНАЧИМЫЕ слова: настоящие слова из букв или цифр
не короче MIN_LEN (предлоги, союзы и знаки короче — не знание), не вопросные
слова (их даёт ядру словарь вопросных слов). Ключ значимого слова — основа из
трёх знаков (stems.stem): «коты», «котов» и «котиков» — один ключ «кот»,
поэтому услышанное один раз отвечает на вопрос в другой грамматической форме.
Точность даёт сверка основ (stems.alike): «море» и «морковь» делят ключ «мор», но не
основу — разными словами их считает сверка основ (novel), а не ключ.

СЛУЖЕБНЫЕ слова программа выучивает счётом (Functions): ключ, который встретился
в STOP_DF предложениях и не реже чем в STOP_SHARE всех предложений, весит в
четыре раза меньше («это», «зна», «могу» есть почти в каждой фразе — совпадение
по ним мало что говорит). В коротком разговоре служебных слов нет — все совпадения
строгие; чем больше программа слышит, тем точнее различает.

Вход — слова предложения; выход — значимые слова, их ключи и веса.
Кирпичики: is_word (слово -> несёт ли знание), key (слово -> ключ основы),
keys_of (слова -> ключи значимых), novel (слово и слова вопроса -> нет ли
в вопросе сходного), Functions (счёт предложений -> служебные ключи и их вес).
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence

from .stems import RESERVED_WORDS, alike, stem

MIN_LEN = 3          # слово короче — знак, предлог или союз: не знание
STOP_DF = 8          # служебным ключ становится не раньше стольких предложений с ним
STOP_SHARE = 0.10    # ...и если он не реже чем в доле STOP_SHARE всех предложений
FUNCTION_WEIGHT = 0.25   # вес совпадения по служебному ключу


def is_word(word: Optional[str]) -> bool:
    """Слово несёт знание: есть буква или цифра, не короче MIN_LEN, не маркер Потока."""
    if word is None or len(word) < MIN_LEN or word in RESERVED_WORDS:
        return False
    return any(ch.isalnum() for ch in word)


def key(word: str) -> str:
    """Ключ слова — основа из трёх знаков («котов» -> «кот»)."""
    return stem(word)


def keys_of(words: Iterable[str]) -> List[str]:
    """Ключи значимых слов в порядке речи (повторы сохранены — это вес слова)."""
    return [key(word) for word in words if is_word(word)]


def content_of(words: Sequence[str], skip=()) -> List[str]:
    """Значимые слова фразы в порядке речи: не вопросные слова из skip."""
    return [word for word in words if is_word(word) and word not in skip]


def novel(target: str, asked: Sequence[str]) -> bool:
    """Нет ли в вопросе слова, сходного с target (тот же ключ или общая основа)?
    Сходное слово ответом не бывает: вопрос о нём уже знает его."""
    for word in asked:
        if is_word(word) and alike(word, target):
            return False
    return True


class Functions:
    """Служебные ключи, выученные счётом предложений."""

    def __init__(self) -> None:
        self._df: Dict[str, int] = {}   # ключ -> в скольких предложениях встретился
        self.heard = 0                  # предложений прослушано

    def hear(self, keys: Iterable[str]) -> None:
        """Посчитать предложение: каждый его ключ — одна встреча в этом предложении."""
        self.heard += 1
        df = self._df
        for one in set(keys):
            df[one] = df.get(one, 0) + 1

    def is_function(self, one: str) -> bool:
        """Ключ служебный: встретился в STOP_DF предложениях и не реже STOP_SHARE всех."""
        met = self._df.get(one, 0)
        return met >= STOP_DF and met >= STOP_SHARE * max(self.heard, 1)

    def weight(self, one: str) -> float:
        """Вес ключа в счёте совпадений: служебный — FUNCTION_WEIGHT, прочий — 1."""
        return FUNCTION_WEIGHT if self.is_function(one) else 1.0

    def rows(self) -> list:
        """Счёт как данные файла: [[ключ, предложения], ...]."""
        return [[one, met] for one, met in self._df.items()]

    def load(self, rows) -> None:
        """Прочитать счёт из данных файла (чужой формат — пустой счёт)."""
        self._df = {}
        if isinstance(rows, list):
            for row in rows:
                try:
                    self._df[str(row[0])] = int(row[1])
                except (TypeError, ValueError, IndexError):
                    continue
