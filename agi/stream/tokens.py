# -*- coding: utf-8 -*-
"""Словарь Потока и токенайзер: любой текст — номера токенов.

Вход — текст; выход — список номеров; функция — одна валюта для всего
опыта. Слова (буквы и цифры подряд) и одиночные знаки, нижний регистр.
Знаки — канал смысла (вопрос, тире, равенство), поэтому остаются токенами.
Новое слово получает номер, пока словарь меньше vocab_max; дальше слово
попадает в корзину по crc32 — у редких слов общие векторы, но никакое
слово не теряется. Служебные номера — маркеры говорящих и концовок.

Кирпичики: tokenize (текст -> слова), Vocab.id_of (слово -> номер),
Vocab.encode (текст -> номера), Vocab.word_of (номер -> слово или None),
Vocab.count (учёт встреч для негативного сэмплирования), Vocab.log_prior
(априорный логит частоты), to_json/from_json.
"""
from __future__ import annotations

import re
import zlib
from math import log
from typing import Dict, List, Optional

from .config import Config

PAD = "<пусто>"     # номер 0: никогда не порождается
USER = "<п>"        # говорит человек
AGENT = "<а>"       # говорит программа
END = "<к>"         # конец реплики
FILE = "<ф>"        # канал файла/книги
EVENT = "<с>"       # канал событий (миры, восприятие)
BEGIN = "<б>"       # начало фрагмента после разрыва окна
RESERVED = (PAD, USER, AGENT, END, FILE, EVENT, BEGIN)
PAD_ID, USER_ID, AGENT_ID, END_ID = 0, 1, 2, 3
FILE_ID, EVENT_ID, BEGIN_ID = 4, 5, 6

_WORD = re.compile(r"\w+|[^\w\s]")


def tokenize(text: str) -> List[str]:
    """Слова и одиночные знаки в нижнем регистре («Сколько? Будет» -> 3)."""
    return _WORD.findall(text.lower())


class Vocab:
    """Словарь: слово -> номер, счётчики встреч, таблица частот."""

    def __init__(self, config: Config) -> None:
        self.config = config
        self._ids: Dict[str, int] = {}
        self._words: List[str] = []
        self._counts: Dict[int, int] = {}
        self.total = 0
        self._table: List[int] = []
        self._table_at = 0
        self._pow: Dict[int, float] = {}   # номер -> счёт^0.75 (веса сэмплирования)
        self._logn: Dict[int, float] = {}  # номер -> ln(счёт + 1/2) для априорной частоты
        self.pow_total = 0.0
        self._top: List[int] = []          # самые частые номера (кэш)
        self._top_at = 0                   # total на момент сортировки
        self._marks: Optional[frozenset] = None   # номера, начинающие фразу

    def size(self) -> int:
        """Полное число номеров (служебные + слова + корзины)."""
        return len(RESERVED) + len(self._words) + self.config.buckets

    def speakable(self) -> int:
        """Сколько номеров можно произнести (служебные и слова)."""
        return len(RESERVED) + len(self._words)

    def words(self) -> int:
        """Сколько разных слов получили собственный номер."""
        return len(self._words)

    def word_of(self, index: int) -> Optional[str]:
        """Слово по номеру; корзина редких — None."""
        if index < len(RESERVED):
            return RESERVED[index]
        known = index - len(RESERVED)
        if known < len(self._words):
            return self._words[known]
        return None

    def id_of(self, word: str) -> int:
        """Номер слова: новый, пока есть место, дальше — корзина."""
        index = self._ids.get(word)
        if index is None:
            if len(self._words) < self.config.vocab_max:
                index = len(RESERVED) + len(self._words)
                self._words.append(word)
            else:
                index = (len(RESERVED) + self.config.vocab_max
                         + zlib.crc32(word.encode("utf-8")) % self.config.buckets)
            self._ids[word] = index
        return index

    def encode(self, text: str) -> List[int]:
        """Текст -> номера (без учёта встреч)."""
        return [self.id_of(word) for word in tokenize(text)]

    def count(self, ids: List[int]) -> None:
        """Учесть встречи номеров и поднять таблицу частот."""
        counts = self._counts
        powers = self._pow
        for index in ids:
            before = counts.get(index, 0)
            counts[index] = before + 1
            was = powers.get(index, 0.0)
            now = (before + 1) ** 0.75
            powers[index] = now
            self.pow_total += now - was
            self._logn.pop(index, None)
        self.total += len(ids)
        if self.total >= self._table_at:
            self._rebuild_table()

    def _rebuild_table(self) -> None:
        """Таблица частот (степень 0.75 — как word2vec): частые чуть реже."""
        table: List[int] = []
        powers = self._pow
        for index, weight in powers.items():
            reps = max(1, int(weight))
            table.extend([index] * reps)
        self._table = table or [PAD_ID]
        self._table_at = max(64, int(self.total * 1.3))

    def log_prior(self, index: int) -> float:
        """Априорный логит номера: ln частоты со сглаживанием (этап 477).

        Частота берётся из счётчиков встреч (те же данные, что и сэмплы
        негативов), поэтому модель начинает с базовой линии частот слов
        и учится отклонению от неё — контексту. Счёт нулевой — как
        половина встречи.
        """
        value = self._logn.get(index)
        if value is None:
            value = self._logn[index] = log(self._counts.get(index, 0) + 0.5)
        return value - log(self.total + 0.5 * self.size())

    def weight_of(self, index: int) -> float:
        """Вероятность номера в таблице сэмплирования (счёт^0.75 / сумма)."""
        total = self.pow_total
        if total <= 0.0:
            return 1.0
        return self._pow.get(index, 0.0) / total

    def table(self) -> List[int]:
        """Таблица для негативного сэмплирования (номера по частоте)."""
        if not self._table:
            self._rebuild_table()
        return self._table

    def freq(self, index: int) -> float:
        """Априорная вероятность номера — доля встреч (до первого опыта — 0)."""
        return self._counts.get(index, 0) / self.total if self.total else 0.0

    def smooth(self, index: int) -> float:
        """Доля номера со сглаживанием «половина встречи»: невстреченный — не ноль."""
        return (self._counts.get(index, 0) + 0.5) / (self.total + 0.5 * self.size())

    def top(self, need: int) -> List[int]:
        """Самые частые номера (кэш пересортировывается при росте опыта на четверть)."""
        if not self._top or self.total > self._top_at * 1.25:
            self._top = [index for index, _ in sorted(self._counts.items(),
                                                      key=_second, reverse=True)[:max(need, 64)]]
            self._top_at = self.total
        return self._top[:need]

    def counts(self) -> Dict[int, int]:
        """Счётчики встреч номеров (только чтение — для классов слов)."""
        return self._counts

    def sentence_marks(self) -> frozenset:
        """Номера, начинающие фразу: служебные маркеры и концы предложений (. ! ?)."""
        if self._marks is None or len(self._words) > self._marks_at * 1.25 + 64:
            marks = {USER_ID, AGENT_ID, FILE_ID, EVENT_ID, BEGIN_ID}
            for sign in (".", "!", "?"):
                index = self._ids.get(sign)
                if index is not None:
                    marks.add(index)
            self._marks = frozenset(marks)
            self._marks_at = len(self._words)
        return self._marks

    def to_json(self) -> dict:
        """Словарь как данные файла."""
        return {"words": list(self._words),
                "counts": {str(k): v for k, v in self._counts.items()},
                "total": self.total}

    @classmethod
    def from_json(cls, data: dict, config: Config) -> "Vocab":
        """Словарь из данных файла (чужой формат — пустой словарь)."""
        vocab = cls(config)
        try:
            vocab._words = [str(w) for w in data["words"]][:config.vocab_max]
            vocab._ids = {w: len(RESERVED) + i for i, w in enumerate(vocab._words)}
            vocab._counts = {int(k): int(v) for k, v in data["counts"].items()}
            vocab.total = int(data["total"])
            vocab._pow = {k: v ** 0.75 for k, v in vocab._counts.items()}
            vocab.pow_total = sum(vocab._pow.values())
            vocab._logn = {}
        except (KeyError, TypeError, ValueError):
            return cls(config)
        return vocab


def _second(item) -> int:
    """Второй элемент пары (ключ сортировки частот)."""
    return item[1]
