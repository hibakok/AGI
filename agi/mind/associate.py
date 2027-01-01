# -*- coding: utf-8 -*-
"""Ассоциативная память: «в таком контексте — что дальше».

Контекст — последние n предметов потока (n от 0 до order). Для каждого
контекста помнится, сколько раз какой предмет шёл следом. Предсказание
смешивает все длины контекста (интерполяция Виттена–Белла): чем чаще
контекст имел разные продолжения, тем больше массы уходит более короткому
контексту. Так продолжение, ни разу не виденное после тройки слов, всё равно
предсказывается по паре, по одному слову и по общей частоте.

Мягкий контекст — кусочки слов (предметы «g:...»), из которых состоит
предыдущее слово. Он переносит опыт на похожие формы: после слова с кусочком
«^кни» бывает то же, что после «книга», «книги», «книгу».

Кирпичики: learn(history, target, soft) — один шаг учёбы; scores(history,
soft) -> {номер предмета: вероятность}; predict(...) -> список (номер,
вероятность) по убыванию; probability(...) -> вероятность одного предмета
(для предмета, которого никогда не видели, — маленькая доля «неизвестного»);
to_lines()/load_lines() -> сохранение и восстановление.
"""
from __future__ import annotations

from typing import Optional, Dict, Iterable, List, Sequence, Tuple

_FNV_OFFSET = 1469598103934665603
_FNV_PRIME = 1099511628211
_GOLD = 0x9E3779B97F4A7C15
_M64 = 0xFFFFFFFFFFFFFFFF
UNI_TOP = 64             # сколько самых частых предметов хватает для прогноза без предыстории


def context_key(parts: Iterable[int]) -> int:
    """Устойчивый ключ последовательности номеров (одинаков во всех запусках)."""
    h = _FNV_OFFSET
    for p in parts:
        h = ((h ^ ((p + _GOLD) & _M64)) * _FNV_PRIME) & _M64
    return h


class Associator:
    """Таблицы «контекст -> что дальше» для всех длин контекста сразу."""

    def __init__(self, order: int = 3) -> None:
        self.order = order
        self.rows: Dict[int, Dict[int, int]] = {}
        self.totals: Dict[int, int] = {}
        self.soft: Dict[int, Dict[int, int]] = {}
        self.soft_totals: Dict[int, int] = {}
        self.tokens = 0
        self.carry = 1.0   # доля массы, оставшаяся на неизведанные продолжения (последний прогноз)
        self.sure = 0.0    # надёжность самого длинного известного контекста (последний прогноз)
        self.uni = self._key(0, [])   # ключ контекста «без предыстории» (общая частота)
        self._uni_cache = []          # самые частые продолжения без предыстории
        self._uni_stamp = -1

    def _key(self, n: int, history: Sequence[int]) -> int:
        return context_key([n] + (list(history[-n:]) if n else []))

    def _levels(self, history: Sequence[int]) -> List[int]:
        """Ключи контекстов от длинного к короткому, которые уже встречались."""
        keys = []
        for n in range(min(self.order, len(history)), -1, -1):
            key = self._key(n, history)
            if self.rows.get(key):
                keys.append(key)
        return keys

    def learn(self, history: Sequence[int], target: int, soft: Sequence[int] = ()) -> None:
        """Запомнить: после контекста history шёл предмет target (плюс мягкий контекст)."""
        for n in range(0, min(self.order, len(history)) + 1):
            self._bump(self.rows, self.totals, self._key(n, history), target)
        for key in soft:
            self._bump(self.soft, self.soft_totals, key, target)
        self.tokens += 1

    @staticmethod
    def _bump(rows: Dict[int, Dict[int, int]], totals: Dict[int, int], key: int, target: int) -> None:
        row = rows.get(key)
        if row is None:
            row = rows[key] = {}
            totals[key] = 0
        row[target] = row.get(target, 0) + 1
        totals[key] += 1

    def uni_top(self) -> List[Tuple[int, int]]:
        """UNI_TOP самых частых предметов потока (для быстрых прогнозов)."""
        stamp = self.totals.get(self.uni, 0)
        if stamp != self._uni_stamp:
            self._uni_cache = sorted(self.rows.get(self.uni, {}).items(), key=lambda kv: -kv[1])[:UNI_TOP]
            self._uni_stamp = stamp
        return self._uni_cache

    def scores(self, history: Sequence[int], soft: Sequence[int] = ()) -> Dict[int, float]:
        """Распределение вероятностей следующего предмета по всем длинам контекста."""
        out: Dict[int, float] = {}
        carry = 1.0
        top_r = 1.0
        for pos, key in enumerate(self._levels(history)):
            row = self.rows[key]
            total = self.totals[key]
            r = total / (total + len(row))      # доля массы, которую держит этот уровень
            if pos == 0:
                top_r = r
                self.sure = r if key != self._key(0, history) else 0.0
            w = carry * r
            source = self.uni_top() if key == self.uni else row.items()
            for item, c in source:
                out[item] = out.get(item, 0.0) + w * c / total
            carry *= 1.0 - r
        self.carry = carry
        if soft:
            share = 0.5 * (1.0 - top_r)
            if share > 0.01:
                mix = self._soft_scores(soft)
                if mix:
                    for item in out:
                        out[item] *= 1.0 - share
                    for item, p in mix.items():
                        out[item] = out.get(item, 0.0) + p * share
        return out

    def exact(self, history: Sequence[int]) -> Tuple[Optional[Dict[int, float]], float]:
        """Самый длинный известный контекст: его ряд как распределение (нормированный)
        и уверенность r = total / (total + число разных продолжений); нет такого ряда —
        (None, 0). Так просчёт (foresee.py) читает переходы мира без массы младших уровней."""
        levels = self._levels(history)
        if not levels or levels[0] == self.uni:
            return None, 0.0
        row, total = self.rows[levels[0]], self.totals[levels[0]]
        return {item: count / total for item, count in row.items()}, total / (total + len(row))

    def _soft_scores(self, soft: Sequence[int]) -> Dict[int, float]:
        """Среднее распределений кусочков слова предыдущего предмета."""
        mix: Dict[int, float] = {}
        used = 0
        for key in soft:
            row = self.soft.get(key)
            if not row:
                continue
            total = self.soft_totals[key]
            for item, c in row.items():
                mix[item] = mix.get(item, 0.0) + c / total
            used += 1
        if used > 1:
            for item in mix:
                mix[item] /= used
        return mix

    def predict(self, history: Sequence[int], soft: Sequence[int] = (),
                top: int = 10) -> List[Tuple[int, float]]:
        """Самые вероятные следующие предметы: список (номер, вероятность)."""
        dist = self.scores(history, soft)
        return sorted(dist.items(), key=lambda kv: -kv[1])[:top]

    def probability(self, history: Sequence[int], target: int, soft: Sequence[int] = (),
                    vocab: int = 1) -> float:
        """Вероятность предмета target после history (без перебора всего словаря).
        Новому предмету достаётся доля неизведанного, поровну со всеми известными."""
        p = 0.0
        carry = 1.0
        top_r = 1.0
        for pos, key in enumerate(self._levels(history)):
            row = self.rows[key]
            total = self.totals[key]
            r = total / (total + len(row))
            if pos == 0:
                top_r = r
            c = row.get(target)
            if c:
                p += carry * r * c / total
            carry *= 1.0 - r
        share = 0.5 * (1.0 - top_r)
        if soft and share > 0.01:
            mix = 0.0
            used = 0
            for key in soft:
                row = self.soft.get(key)
                if row:
                    c = row.get(target)
                    if c:
                        mix += c / self.soft_totals[key]
                    used += 1
            if used:
                p = p * (1.0 - share) + share * mix / used
        return p + carry / max(1, vocab)

    def to_lines(self) -> List[str]:
        """Состояние в виде строк для записи на диск."""
        lines = []
        for key, row in self.rows.items():
            lines.append("k {} {}".format(key, self.totals[key]) + "".join(
                " {} {}".format(i, c) for i, c in row.items()))
        for key, row in self.soft.items():
            lines.append("s {} {}".format(key, self.soft_totals[key]) + "".join(
                " {} {}".format(i, c) for i, c in row.items()))
        return lines

    def load_lines(self, lines: Iterable[str]) -> None:
        """Восстановить состояние с диска."""
        self.rows, self.totals, self.soft, self.soft_totals = {}, {}, {}, {}
        for line in lines:
            parts = line.split()
            if len(parts) < 3:
                continue
            rows, totals = (self.rows, self.totals) if parts[0] == "k" else (self.soft, self.soft_totals)
            key = int(parts[1])
            totals[key] = int(parts[2])
            rows[key] = {int(parts[i]): int(parts[i + 1]) for i in range(3, len(parts) - 1, 2)}
