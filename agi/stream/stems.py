# -*- coding: utf-8 -*-
"""Сходство слов по основе: одно правило для любого языка.

Два слова сходны, если равны или делят основу: общий префикс не короче
MIN_STEM знаков и покрывает не меньше половины КАЖДОГО из двух слов
(«дышит»/«дышат» — основа «дыш», «кит»/«киты», «москва»/«москве»).
«кот» и «который» основу не делят: префикс «кот» короче половины
длинного слова. Никаких словарей и правил языка — только буквы.

Вход — два слова (или их номера через словарь); выход — да/нет.
Matcher запоминает ответ по паре номеров, чтобы не считать повторно.

Кирпичики: stem (слово -> ключ основы), alike (два слова -> сходны ли),
Matcher (номера -> сходны ли, с кэшем и словарём).
"""
from __future__ import annotations

from typing import Dict, Optional, Tuple

MIN_STEM = 3        # общая основа короче — слова разные
HALF = 2            # основа · HALF >= длина каждого слова
STEM_KEY = 3        # ключ основы для индекса: первые 3 знака длинного слова
CACHE_MAX = 200000  # потолок кэша пар (дальше кэш начинается заново)
RESERVED_WORDS = frozenset(("<пусто>", "<п>", "<а>", "<к>", "<ф>", "<с>", "<б>"))


def stem(word: str) -> str:
    """Ключ основы слова: первые STEM_KEY знаков длинного слова, короткое — целиком."""
    return word[:STEM_KEY] if len(word) > STEM_KEY else word


def alike(a: str, b: str) -> bool:
    """Слова сходны: равны или делят основу (префикс >= MIN_STEM и >= половины обоих)."""
    if a == b:
        return True
    shorter = min(len(a), len(b))
    if shorter < MIN_STEM or a[:MIN_STEM] != b[:MIN_STEM]:
        return False
    longer = max(len(a), len(b))
    if longer > shorter * HALF:
        return False   # даже вся короткая основа не покроет половину длинного слова
    at = MIN_STEM
    while at < shorter and a[at] == b[at]:
        at += 1
    return at * HALF >= longer


class Matcher:
    """Сходство номеров токенов по словам словаря, с кэшем ответов."""

    def __init__(self, vocab) -> None:
        self.vocab = vocab
        self._cache: Dict[Tuple[int, int], bool] = {}

    def real(self, one: int) -> bool:
        """Номер — настоящее слово (не служебный маркер и не корзина редких слов)?"""
        return self.vocab.word_of(one) is not None and self.vocab.word_of(one) not in RESERVED_WORDS

    def __call__(self, one: int, two: int) -> bool:
        """Номера сходны? Корзина редких слов (слова нет) не сходна ни с чем."""
        if one == two:
            return True
        key = (one, two) if one < two else (two, one)
        hit = self._cache.get(key)
        if hit is None:
            left, right = self.vocab.word_of(one), self.vocab.word_of(two)
            hit = left is not None and right is not None and alike(left, right)
            if len(self._cache) >= CACHE_MAX:
                self._cache.clear()
            self._cache[key] = hit
        return hit


def key_of(word: Optional[str]) -> Optional[str]:
    """Ключ основы слова для индекса; чужого (None) — None."""
    return None if word is None else stem(word)
