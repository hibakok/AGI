# -*- coding: utf-8 -*-
"""Эпизодическая память: предложение целиком, с одного раза.

Каждая законченная фраза — эпизод: набор предметов, роль (кто сказал: пользователь,
агни, файл, сон), текст, удивление при первом hearing и связь с репликой, на
которую она отвечает. Предметы эпизода (включая кусочки слов) попадают в
обратный указатель «предмет -> эпизоды».

Поиск идёт по части содержания: эпизоды тем ближе к запросу, чем большую долю
его редких предметов они содержат. Редкость предмета узнаётся из опыта —
предмет, встречавшийся в сотне эпизодов, весит в несколько раз меньше, чем
предмет из одного. Никаких списков stopwords.

Кирпичики: add(...) -> номер эпизода; recall(cue) -> [(номер, покрытие)];
related(cue, skip) -> [(предмет, вес)] — что было вместе с запросом, кроме него;
to_json()/load_json() -> сохранение.
"""
from __future__ import annotations

import math
from typing import Dict, Iterable, List, Sequence, Set, Tuple


class Episodes:
    """Хранилище эпизодов с обратным указателем."""

    def __init__(self, cap: int = 50000) -> None:
        self.rows: List[list] = []      # [предметы, роль, текст, связь, удивление, указатель]
        self.index: Dict[int, List[int]] = {}
        self.start = 0                  # первый живой эпизод (старшие спят в списке)
        self.tail: Dict[int, int] = {}  # сколько раз предмет был последним в эпизоде
        self.cap = cap

    def __len__(self) -> int:
        """Число живых эпизодов."""
        return len(self.rows) - self.start

    def add(self, ids: Sequence[int], role: str, text: str, link: int = -1,
            surprise: float = 0.0, index_ids: Sequence[int] = ()) -> int:
        """Запомнить эпизод; возвращает его номер."""
        row = len(self.rows)
        self.rows.append([tuple(ids), role, text, link, surprise, tuple(index_ids) or tuple(ids)])
        for i in set(self.rows[row][5]):
            self.index.setdefault(i, []).append(row)
        if ids:
            self.tail[ids[-1]] = self.tail.get(ids[-1], 0) + 1
        while len(self.rows) - self.start > self.cap:
            self.start += 1
        if self.start > 2000 and self.start * 2 > len(self.rows):
            self._rebuild()
        return row

    def _rebuild(self):
        """Отбросить указатели на уснувшие эпизоды."""
        self.index = {}
        for r in range(self.start, len(self.rows)):
            for i in set(self.rows[r][5]):
                self.index.setdefault(i, []).append(r)

    def ender(self, item: int) -> bool:
        """Знак конца предложения: предмет, который почти всегда стоял в эпизодах последним.
        Ум узнаёт его из опыта; ответом он быть не может."""
        return self.tail.get(item, 0) * 2 >= max(1, self.df(item))

    def df(self, item: int) -> int:
        """В скольких эпизодах встречался предмет."""
        return sum(1 for r in self.index.get(item, ()) if r >= self.start)

    def weight(self, item: int) -> float:
        """Информативность предмета: редкий весит больше частого."""
        return 1.0 / math.log(2.0 + max(1, self.df(item)))   # незнакомое весит как редкое

    def recall(self, cue: Iterable[int], top: int = 100) -> List[Tuple[float, int]]:
        """Эпизоды, содержащие предметы запроса: [(покрытие 0..1, номер)] по убыванию.
        Покрытие — доля веса запроса, найденная в эпизоде."""
        items = set(cue)
        if not items:
            return []
        total = sum(self.weight(i) for i in items)
        hits: Dict[int, float] = {}
        for i in items:
            w = self.weight(i)
            for r in self.index.get(i, ()):
                if r >= self.start:
                    hits[r] = hits.get(r, 0.0) + w
        ranked = sorted(((h / total, r) for r, h in hits.items()), reverse=True)
        return ranked[:top]

    def related(self, cue: Iterable[int], min_cov: float = 0.5, top: int = 8,
                skip: Iterable[int] = ()) -> List[Tuple[int, float]]:
        """Что было вместе с запросом (кроме самого запроса): [(предмет, вес)].
        Учитываются эпизоды с покрытием не ниже min_cov; эпизоды из skip не считаются."""
        items = set(cue)
        scores: Dict[int, float] = {}
        for cov, r in self.recall(items):
            if cov < min_cov:
                break
            if r in skip:
                continue
            for i in set(self.rows[r][0]):
                if i not in items and not self.ender(i):
                    scores[i] = scores.get(i, 0.0) + cov * self.weight(i)
        return sorted(scores.items(), key=lambda kv: -kv[1])[:top]

    def to_json(self) -> dict:
        """Состояние для записи на диск."""
        rows = []
        for r in self.rows[self.start:]:
            r = list(r)
            r[3] = r[3] - self.start if r[3] >= self.start else -1
            rows.append(r)
        return {"rows": rows, "tail": [[i, n] for i, n in self.tail.items()]}

    def load_json(self, data: dict) -> None:
        """Восстановить состояние с диска."""
        self.rows = [list(r) for r in data.get("rows", [])]
        self.tail = {int(i): int(n) for i, n in data.get("tail", [])}
        self.start = 0
        self.index = {}
        self._rebuild()
        self.start = 0
