# -*- coding: utf-8 -*-
"""Классы слов Потока: сами собой выученные группы похожих по продолжениям слов.

Слово описывается тем, какие ЧАСТЫЕ слова идут после него (опорные слова —
самые частые номера словаря). Слова с похожим распределением продолжений
играют в речи одну роль (существительное и глагол различаются именно так).
Подпись слова — знаки его проекций на случайные гиперплоскости (LSH):
похожие распределения дают одну подпись с большой вероятностью, и подпись
есть номер класса. Пересчёт — во «сне», из живого счёта; никаких команд и
разметки. Признак класса даёт «Весам» обобщение: слово, которого не было в
контексте, предсказывает как соседи по классу.

Кирпичики: Classes.of (номер слова -> номер класса или -1), Classes.rebuild
(словарь, счёт -> число слов с классом), Classes.size (число живых классов),
Classes.to_json/from_json (хранение).
"""
from __future__ import annotations

from typing import Dict

PIVOTS = 96        # опорных слов (самые частые номера словаря)
MIN_COUNT = 4      # слово реже — пока без класса
P1, P2 = 0x9E3779B1, 0x85EBCA77   # константы детерминированных гиперплоскостей


class Classes:
    """Номер слова -> номер класса (подпись LSH распределения продолжений)."""

    def __init__(self, bits: int = 10) -> None:
        self.bits = bits
        self.table: Dict[int, int] = {}
        self.kinds = 0

    def of(self, word_id: int) -> int:
        """Номер класса слова или -1 (не было при последнем пересчёте)."""
        return self.table.get(word_id, -1)

    def size(self) -> int:
        """Сколько разных классов живут в таблице."""
        return self.kinds

    def rebuild(self, vocab, counter) -> int:
        """Пересчитать классы из счёта биграмм. -> число слов с классом."""
        pivots = vocab.top(PIVOTS)
        if len(pivots) < 8:
            self.table, self.kinds = {}, 0
            return 0
        at = {word: j for j, word in enumerate(pivots)}
        planes = [[(((i * P1 + j * P2) & 0xFFFF) / 32767.5) - 1.0
                   for j in range(len(pivots))] for i in range(self.bits)]
        kids = counter.kids[1]
        table: Dict[int, int] = {}
        for word, count in vocab.counts().items():
            if count < MIN_COUNT or vocab.word_of(word) is None:
                continue
            kid = kids.get(word + 1)
            if not kid:
                continue
            vec = [(at[one], k) for one, k in kid.items() if one in at]
            if len(vec) < 2:
                continue
            sign = 0
            for plane in planes:
                acc = 0.0
                for j, k in vec:
                    acc += k * plane[j]
                sign = (sign << 1) | (1 if acc > 0.0 else 0)
            table[word] = sign
        self.table = table
        self.kinds = len(set(table.values()))
        return len(table)

    def to_json(self) -> dict:
        """Классы как данные файла."""
        return {"bits": self.bits, "kinds": self.kinds,
                "table": {str(k): v for k, v in self.table.items()}}

    @classmethod
    def from_json(cls, data: dict) -> "Classes":
        """Классы из данных файла (чужой формат — пустые)."""
        model = cls(int(data.get("bits", 10)))
        try:
            model.table = {int(k): int(v) for k, v in data["table"].items()}
        except (KeyError, TypeError, ValueError):
            model.table = {}
        model.kinds = int(data.get("kinds", 0)) or len(set(model.table.values()))
        return model
