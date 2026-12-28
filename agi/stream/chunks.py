# -*- coding: utf-8 -*-
"""Кусочки: система сама находит повторяющиеся последовательности опыта.

Поток элементов — это токены и КУСКИ в одном пространстве номеров (куски
начинаются с base = 2^20). Кусок рождается из частой пары соседних
ЭЛЕМЕНТОВ (счёт ≥ min_count) и сам становится элементом — куски вкладываются
(куски кусков), поэтому порядок 4 по элементам держит десятки токенов.
Перекодировка жадная: в каждой позиции берётся самый длинный кусок, чьи
развернутые токены совпадают с текстом. Так иерархия опыта выращивается
из счёта, без команд и разметки.

Вход — элементы потока (номера); выход — новые куски, перекодированный
поток, развернутые токены; функция — открыть структуру опыта и дать
модели второй взгляд на поток (смешивается с токенным в stream.py).

Кирпичики: Chunks.encode (токены -> поток элементов), Chunks.expand
(элемент -> токены), Chunks.flat (элемент -> кортеж токенов), Chunks.first_of
(элемент -> первый токен), Chunks.learn_pairs (учёт пар соседей),
Chunks.grow (рождение кусков из частых пар), Chunks.to_json/from_json,
Chunks.size, Chunks.covered (доля токенов внутри кусков).
"""
from __future__ import annotations

from typing import Dict, List, Tuple

BASE = 1 << 20          # номера кусков начинаются выше любого номера словаря
MAX_TOKENS = 16         # самый длинный кусок (токенов) — длиннее уже не структура, а копия


class Chunks:
    """Таблица кусков и жадная перекодировка потока."""

    def __init__(self, base: int = BASE) -> None:
        self.base = base
        self.table: Dict[int, Tuple[int, int]] = {}        # номер куска -> (левый, правый)
        self.ids: Dict[Tuple[int, int], int] = {}          # (левый, правый) -> номер куска
        self.flat: Dict[int, Tuple[int, ...]] = {}         # номер куска -> развернутые токены
        self.starts: Dict[int, List[int]] = {}             # первый токен -> куски (длинные первыми)
        self.pairs: Dict[Tuple[int, int], int] = {}        # пара соседних элементов -> счёт
        self.next = base

    def size(self) -> int:
        """Сколько кусков открыто."""
        return len(self.table)

    def add(self, left: int, right: int) -> int:
        """Завести кусок из двух элементов (токенов или кусков). -> номер."""
        cid = self.next
        self.next += 1
        self.table[cid] = (left, right)
        self.ids[(left, right)] = cid
        tokens = self.flat.get(left, (left,)) + self.flat.get(right, (right,))
        self.flat[cid] = tokens
        row = self.starts.setdefault(tokens[0], [])
        row.append(cid)
        row.sort(key=lambda one: len(self.flat[one]), reverse=True)
        return cid

    def expand(self, item: int) -> List[int]:
        """Элемент -> плоские токены (куски разворачиваются)."""
        return list(self.flat.get(item, (item,)))

    def first_of(self, item: int) -> int:
        """Первый токен элемента (перевод предсказания кусков в слова)."""
        return self.flat[item][0] if item in self.flat else item

    def encode(self, tokens: List[int]) -> List[int]:
        """Жадная перекодировка токенов в поток элементов (самый длинный кусок)."""
        out: List[int] = []
        at = 0
        size = len(tokens)
        while at < size:
            chosen = 0
            for cid in self.starts.get(tokens[at], ()):
                span = len(self.flat[cid])
                if span <= size - at and tokens[at:at + span] == list(self.flat[cid]):
                    chosen = cid
                    break   # кандидаты идут от длинного к короткому — первый подошёл
            if chosen:
                out.append(chosen)
                at += len(self.flat[chosen])
            else:
                out.append(tokens[at])
                at += 1
        return out

    def learn_pairs(self, items: List[int]) -> None:
        """Сосчитать пары соседних элементов потока (корм рождения кусков)."""
        pairs = self.pairs
        for at in range(len(items) - 1):
            key = (items[at], items[at + 1])
            pairs[key] = pairs.get(key, 0) + 1

    def grow(self, min_count: int = 5, limit: int = 8) -> int:
        """Родить куски из самых частых пар (не длиннее MAX_TOKENS). -> сколько родилось."""
        best = sorted(((count, pair) for pair, count in self.pairs.items()
                       if count >= min_count and pair not in self.ids),
                      key=_rank, reverse=True)[:limit * 6]
        born = 0
        for _, (left, right) in best:
            if born >= limit:
                break
            if len(self.flat.get(left, (left,))) + len(self.flat.get(right, (right,))) > MAX_TOKENS:
                continue
            self.add(left, right)
            self.pairs.pop((left, right), None)
            born += 1
        self.pairs = {pair: count // 2 for pair, count in self.pairs.items()
                      if count // 2 > 0}   # затухание: старые пары уступают новым
        return born

    def covered(self, items: List[int]) -> float:
        """Доля токенов, лежащих внутри кусков (0 — поток без структуры)."""
        inside = sum(len(self.flat[item]) for item in items if item in self.flat)
        total = sum(len(self.flat.get(item, (item,))) for item in items)
        return inside / total if total else 0.0

    def to_json(self) -> dict:
        """Таблица как данные файла (плоские кортежи и списки стартов строятся заново)."""
        return {"next": self.next, "table": [[cid, left, right]
                                             for cid, (left, right) in self.table.items()]}

    @classmethod
    def from_json(cls, data: dict, base: int = BASE) -> "Chunks":
        """Таблица из данных файла (чужой формат — пустая)."""
        chunks = cls(base)   # номера рождаются в порядке таблицы — те же, что были
        try:
            for cid, left, right in data["table"]:
                chunks.add(int(left), int(right))
        except (KeyError, TypeError, ValueError, IndexError):
            return cls(base)
        return chunks


def _rank(item: Tuple[int, Tuple[int, int]]) -> Tuple[int, int]:
    """Сначала счёт, при равенстве — более длинная пара (стабильный порядок рождения)."""
    return item[0], item[1][0]
