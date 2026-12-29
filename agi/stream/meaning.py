# -*- coding: utf-8 -*-
"""Классы смысла Потока (фронт «Каркас», этап 487): слова группируются по тому,
В КАКИХ КОНТЕКСТАХ они бывают, — и это выучивается из опыта, без словарей.

Идея (распределительная гипотеза): слова, вокруг которых звучит одна и та же
речь, значат близкое. «Кит» и «дельфин» не обязаны встретиться рядом — их
сближают общие соседи («дышат», «плавают», «живут»). Классы смысла заменяют
рукописные списки слов и дают перенос выученного на новые слова.

Как устроено (операции словарей и C-функций, без Python-циклов по большим данным):
1. ОПИСАНИЕ слова — какие номера стоят прямо перед ним и после него (счёт
   биграмм Потока, counter.kids[1]); вес контекста — PPMI (взаимная
   информация): частые слова («и», запятая) сами собой слабеют, редкие
   соседи усиливаются. У слова — до FEATS сильнейших контекстов.
2. ПРОЕКЦИЯ — контексты раскладываются в плотный вектор из DIMS чисел (у
   каждого контекста своё детерминированное случайное направление), вектор
   нормируется. ВТОРОЙ ПОРЯДОК: к описанию прибавляется описание СОСЕДЕЙ
   («соседи соседей», доля SECOND) — оно сближает слова, которые не
   встречались в одних контекстах.
3. КЛАССЫ — сферические k-средние по косинусу: слово получает номер класса.
   Класс — первое абстрактное понятие системы, выученное из опыта.
4. ПРЕДСКАЗАТЕЛЬ КЛАССА СЛЕДУЮЩЕГО СЛОВА — по классам двух последних слов
   счётчик знает, классы каких слов бывают дальше; propose даёт слова этих
   классов как кандидатов продолжения (закрывает пробел «токен вне
   кандидатов» у весов и коры).

Вход — словарь (agi/stream/tokens.py) и счёт (agi/stream/counter.py);
выход — класс слова, его соседи по смыслу, кандидаты продолжения.

Кирпичики: Meaning.rebuild (словарь, счёт, история -> число слов с классом),
Meaning.of (номер -> класс или -1), Meaning.members (класс -> слова),
Meaning.near (номер -> ближайшие слова с косинусом), Meaning.alike (два
номера -> близки ли по смыслу), Meaning.propose (контекст -> слова
вероятных классов продолжения), Meaning.to_json/from_json (таблица),
Meaning.pack/unpack (векторы и предсказатель -> байты / обратно).
"""
from __future__ import annotations

import math
import struct
import zlib
from array import array
from operator import mul
from typing import Dict, List, Optional, Sequence, Tuple

SUMPROD = getattr(math, "sumprod", None)
FEATS = 48          # самых сильных контекстов на слово (с каждой стороны)
NEIGHBOURS = 16     # сколько соседей описывают слово вторым порядком
DIMS = 64           # ширина плотной проекции
MIN_COUNT = 4       # слово реже — пока без класса
PASSES = 6          # проходов k-средних (ранний выход, когда разбор устоялся)
CLUSTERS = 128      # классов смысла
SECOND = 0.5        # вес описания «соседи соседей»
NEAR = 0.6          # косинус, с которого слова считаются близкими по смыслу
PROPOSE = 24        # слов из предсказанных классов — кандидатов продолжения
TOP_CLASSES = 3     # сколько классов-продолжений предлагается
SCALE = 30000       # вектор хранится целыми: поле = round(x · SCALE), x в [-1, 1]
MAGIC = b"AGNIMNG1"
HEAD = struct.Struct("<8sIII")


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    """Скалярное произведение: C-функция в Python 3.12+, иначе сумма произведений."""
    if SUMPROD is not None:
        return SUMPROD(a, b)
    return sum(map(mul, a, b))


def _unit(vec: List[float]) -> List[float]:
    """Нормировать вектор (длина 1); нулевой — как есть."""
    norm = math.sqrt(math.fsum(x * x for x in vec))
    return [x / norm for x in vec] if norm > 0.0 else vec


def _stronger(item: Tuple[int, float]) -> float:
    """Ключ сортировки соседей: по косинусу."""
    return item[1]


def _bigger(item: Tuple[int, int]) -> int:
    """Ключ сортировки классов: по счёту."""
    return item[1]


def contexts_of(vocab, counter) -> Tuple[Dict[int, Dict[int, int]], Dict[int, Dict[int, int]]]:
    """Счёт биграмм -> (после слова, перед словом): словари распределений соседей."""
    after: Dict[int, Dict[int, int]] = {}
    before: Dict[int, Dict[int, int]] = {}
    for ctx, kid in counter.kids[1].items():
        word = ctx - 1                     # контекст из одного слова — номер + 1
        if vocab.word_of(word) is None:
            continue                       # корзина редких слов — не слово
        after[word] = kid
        for sym, k in kid.items():
            if vocab.word_of(sym) is not None:
                row = before.get(sym)
                if row is None:
                    row = before[sym] = {}
                row[word] = row.get(word, 0) + k
    return after, before


def ppmi(dist: Dict[int, int], vocab, limit: int) -> List[Tuple[int, float]]:
    """Сильнейшие контексты распределения с весом PPMI (взаимная информация > 0)."""
    total = sum(dist.values())
    if not total:
        return []
    out: List[Tuple[int, float]] = []
    for sym, k in dist.items():
        share = vocab.freq(sym)
        if share <= 0.0:
            continue
        ratio = (k / total) / share
        if ratio > 1.0:
            out.append((sym, math.log2(ratio)))
    out.sort(key=_stronger, reverse=True)
    return out[:limit]


def project(feats: Sequence[Tuple[int, int, float]], dims: int) -> List[float]:
    """Контексты (номер, сторона, вес) -> плотный единичный вектор."""
    vec = [0.0] * dims
    for sym, side, weight in feats:
        h = (sym * 2654435761 + side * 40503 + 12345) & 0xFFFFFFFF
        at = h % dims
        vec[at] += weight if h & 0x10000 else -weight
    return _unit(vec)


def cluster(vecs: Dict[int, List[float]], words: List[int], k: int, passes: int,
            dims: int) -> Dict[int, int]:
    """Сферические k-средние по косинусу -> слово: номер класса (детерминированно)."""
    n = len(words)
    if n <= k:
        return {w: i for i, w in enumerate(words)}
    cents = [list(vecs[words[(i * n) // k]]) for i in range(k)]
    assign = {w: -1 for w in words}
    for _ in range(passes):
        moved = 0
        for w in words:
            v = vecs[w]
            best, pick = -2.0, -1
            for i in range(k):
                s = _dot(v, cents[i])
                if s > best:
                    best, pick = s, i
            if assign[w] != pick:
                assign[w] = pick
                moved += 1
        acc = [[0.0] * dims for _ in range(k)]
        num = [0] * k
        for w in words:
            i = assign[w]
            acc[i] = [a + b for a, b in zip(acc[i], vecs[w])]
            num[i] += 1
        for i in range(k):
            if num[i]:
                cents[i] = _unit(acc[i])
            else:                  # пустой класс сеется словом, дальше всех от своего центра
                far = max(words, key=lambda w: -_dot(vecs[w], cents[assign[w]]))
                cents[i] = list(vecs[far])
                assign[far] = i
                num[i] = 1
        if moved <= n // 50:
            break
    rename: Dict[int, int] = {}
    return {w: rename.setdefault(c, len(rename)) for w, c in assign.items()}


class Meaning:
    """Классы смысла: номер слова -> класс, вектор смысла, кандидаты продолжения."""

    def __init__(self, clusters: int = CLUSTERS, dims: int = DIMS, feats: int = FEATS,
                 min_count: int = MIN_COUNT, passes: int = PASSES) -> None:
        self.clusters = max(1, clusters)
        self.dims = max(8, dims)
        self.feats = feats
        self.min_count = min_count
        self.passes = passes
        self.table: Dict[int, int] = {}              # номер слова -> класс
        self.kinds = 0                               # живых классов
        self.vecs: Dict[int, List[float]] = {}       # номер слова -> единичный вектор смысла
        self._members: Dict[int, List[int]] = {}     # класс -> слова (частые вперёд)
        self.pair: Dict[int, Dict[int, int]] = {}    # класс w2 · K + класс w1 -> {класс дальше: счёт}
        self.single: Dict[int, Dict[int, int]] = {}  # класс w1 -> {класс дальше: счёт}

    # --- чтение ------------------------------------------------------------
    def of(self, word_id: int) -> int:
        """Номер класса слова или -1 (не было при последнем пересчёте)."""
        return self.table.get(word_id, -1)

    def size(self) -> int:
        """Сколько разных классов живут в таблице."""
        return self.kinds

    def words(self) -> int:
        """Сколько слов имеют класс."""
        return len(self.table)

    def members(self, cls: int, limit: int = 0) -> List[int]:
        """Слова класса, частые вперёд (limit 0 — все)."""
        row = self._members.get(cls, [])
        return row[:limit] if limit else list(row)

    def alike(self, one: int, two: int) -> bool:
        """Близки ли слова по смыслу: косинус векторов не меньше NEAR."""
        if one == two:
            return True
        a, b = self.vecs.get(one), self.vecs.get(two)
        return a is not None and b is not None and _dot(a, b) >= NEAR

    def near(self, word_id: int, limit: int = 8) -> List[Tuple[int, float]]:
        """Ближайшие слова по смыслу: [(номер, косинус)], по убыванию."""
        v = self.vecs.get(word_id)
        if v is None:
            return []
        out = [(w, _dot(v, u)) for w, u in self.vecs.items() if w != word_id]
        out.sort(key=_stronger, reverse=True)
        return out[:limit]

    def propose(self, ctx: Sequence[int], limit: int = PROPOSE) -> List[int]:
        """Кандидаты продолжения: слова классов, которые бывают после классов контекста."""
        if not ctx or not self.table:
            return []
        c1 = self.table.get(ctx[-1], -1)
        if c1 < 0:
            return []
        c2 = self.table.get(ctx[-2], -1) if len(ctx) > 1 else -1
        row = self.pair.get(c2 * self.clusters + c1) if c2 >= 0 else None
        if not row:
            row = self.single.get(c1)
        if not row:
            return []
        out: List[int] = []
        for cls, _k in sorted(row.items(), key=_bigger, reverse=True)[:TOP_CLASSES]:
            out.extend(self._members.get(cls, ())[:limit])
            if len(out) >= limit:
                break
        return out[:limit]

    # --- учёба -------------------------------------------------------------
    def rebuild(self, vocab, counter, history: Sequence[int] = ()) -> int:
        """Пересчитать классы из счёта биграмм (history — пересчитать предсказатель
        классов). -> число слов с классом."""
        self.table, self.kinds, self.vecs, self._members = {}, 0, {}, {}
        after, before = contexts_of(vocab, counter)
        counts = vocab.counts()
        first: Dict[int, List[float]] = {}
        feats_of: Dict[int, List[Tuple[int, int, float]]] = {}
        for word, count in counts.items():
            if count < self.min_count or vocab.word_of(word) is None:
                continue
            feats = [(sym, 0, w) for sym, w in ppmi(after.get(word, {}), vocab, self.feats)]
            feats += [(sym, 1, w) for sym, w in ppmi(before.get(word, {}), vocab, self.feats)]
            if len(feats) < 2:
                continue
            feats_of[word] = feats
            first[word] = project(feats, self.dims)
        if not first:
            self.pair, self.single = {}, {}
            return 0
        for word, feats in feats_of.items():    # второй порядок: соседи описывают слово
            acc = list(first[word])
            for sym, _side, w in feats[:NEIGHBOURS]:
                other = first.get(sym)
                if other is not None:
                    acc = [a + SECOND * w * b for a, b in zip(acc, other)]
            self.vecs[word] = _unit(acc)
        words = sorted(self.vecs)
        assign = cluster(self.vecs, words, self.clusters, self.passes, self.dims)
        for word, cls in assign.items():
            self.table[word] = cls
            self._members.setdefault(cls, []).append(word)
        for row in self._members.values():
            row.sort(key=lambda w: -counts.get(w, 0))
        self.kinds = len(self._members)
        self.watch(history)
        return len(self.table)

    def watch(self, history: Sequence[int]) -> None:
        """Предсказатель классов: по истории сосчитать, какие классы за какими бывают."""
        self.pair, self.single = {}, {}
        table = self.table
        pair, single, k = self.pair, self.single, self.clusters
        c2 = c1 = -1
        for sym in history:
            c = table.get(sym, -1)
            if c >= 0:
                if c1 >= 0:
                    row = single.get(c1)
                    if row is None:
                        row = single[c1] = {}
                    row[c] = row.get(c, 0) + 1
                    if c2 >= 0:
                        key = c2 * k + c1
                        row = pair.get(key)
                        if row is None:
                            row = pair[key] = {}
                        row[c] = row.get(c, 0) + 1
            c2, c1 = c1, c
        for store in (single, pair):
            for row in store.values():
                for cls in [c for c, n in row.items() if n < 2]:
                    del row[cls]

    # --- хранение ----------------------------------------------------------
    def to_json(self) -> dict:
        """Таблица классов как данные файла (векторы и предсказатель — pack)."""
        return {"clusters": self.clusters, "dims": self.dims, "kinds": self.kinds,
                "table": {str(k): v for k, v in self.table.items()}}

    @classmethod
    def from_json(cls, data: dict) -> "Meaning":
        """Классы из данных файла (чужой формат — пустые); векторы вернутся из unpack."""
        model = cls(int(data.get("clusters", CLUSTERS) or CLUSTERS),
                    dims=int(data.get("dims", DIMS) or DIMS))
        if "clusters" not in data:            # прежние LSH-подписи (до этапа 487) — чужая таблица
            return model
        try:
            model.table = {int(k): int(v) for k, v in data["table"].items()}
        except (KeyError, TypeError, ValueError):
            model.table = {}
        model.kinds = int(data.get("kinds", 0)) or len(set(model.table.values()))
        model._index()
        return model

    def _index(self) -> None:
        """Словники классов по таблице (после чтения)."""
        self._members = {}
        for word, cls in self.table.items():
            self._members.setdefault(cls, []).append(word)

    def pack(self) -> bytes:
        """Векторы смысла и предсказатель классов -> сжатые байты."""
        words = sorted(self.vecs)
        buf = bytearray(HEAD.pack(MAGIC, len(words), self.dims, self.clusters))
        buf += array("I", words).tobytes()
        buf += array("h", [int(round(x * SCALE)) for w in words for x in self.vecs[w]]).tobytes()
        for store in (self.single, self.pair):
            keys = sorted(store)
            buf += array("I", [len(keys)]).tobytes()
            for key in keys:
                row = store[key]
                buf += array("I", [key]).tobytes()
                buf += array("H", [len(row)]).tobytes()
                buf += array("H", list(row.keys())).tobytes()
                buf += array("I", list(row.values())).tobytes()
        return zlib.compress(bytes(buf), 1)

    def unpack(self, data: bytes) -> bool:
        """Байты из pack -> векторы и предсказатель; чужое или битое — False."""
        try:
            raw = zlib.decompress(data)
            magic, n, dims, k = HEAD.unpack_from(raw, 0)
        except (zlib.error, struct.error):
            return False
        if magic != MAGIC:
            return False
        at = HEAD.size
        try:
            ids = array("I")
            ids.frombytes(raw[at:at + 4 * n])
            at += 4 * n
            vals = array("h")
            vals.frombytes(raw[at:at + 2 * n * dims])
            at += 2 * n * dims
            self.dims, self.clusters = dims, k
            self.vecs = {ids[i]: [v / SCALE for v in vals[i * dims:(i + 1) * dims]] for i in range(n)}
            for store in (self.single, self.pair):   # порядок чтения = порядок записи
                store.clear()
                store.update(self._rows(raw, at))
                at = self._after
        except (ValueError, IndexError):
            return False
        return True

    def _rows(self, raw: bytes, at: int) -> Dict[int, Dict[int, int]]:
        """Один блок предсказателя из байтов с позиции at (конец — в self._after)."""
        count = array("I")
        count.frombytes(raw[at:at + 4])
        at += 4
        out: Dict[int, Dict[int, int]] = {}
        for _ in range(count[0]):
            key = array("I")
            key.frombytes(raw[at:at + 4])
            size = array("H")
            size.frombytes(raw[at + 4:at + 6])
            at += 6
            cls = array("H")
            cls.frombytes(raw[at:at + 2 * size[0]])
            at += 2 * size[0]
            num = array("I")
            num.frombytes(raw[at:at + 4 * size[0]])
            at += 4 * size[0]
            out[key[0]] = dict(zip(cls, num))
        self._after = at
        return out
