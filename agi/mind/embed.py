# -*- coding: utf-8 -*-
"""Обучаемые векторы предметов — второй взгляд предсказания ума.

Счёт (associate.py) помнит точно «в таком контексте — что дальше», но не
переносит опыт на похожие контексты: невиданный контекст откатывается к общей
частоте. Векторы переносят. У каждого предмета есть вектор-значение O (каким
продолжателем он бывает) и векторы-контексты C1, C2, C3 (как он подсказывает
следующее с позиции −1, −2, −3). Оценка «после контекста h последует предмет
w» — скалярное произведение O[w] · h, где h — сумма векторов-контекстов трёх
предыдущих предметов. Ни одного рукописного знания: векторы рождаются
случайными и учатся ошибкой предсказания.

Перенос по форме без словарей: слово, которое ум видит впервые, берёт
вектор-значение у своих кусочков (3–4 символа, text.grams); вектор-контекст
ближайшего слова складывается из кусочков живьом. Кусочки учатся через слова,
в которые входят, поэтому «книги» наследует у «книга» и «книгу».

Ученье — отрицательное выборкой (как word2vec): на каждом шаге правильный
продолжатель подтягивается к контексту, NEGATIVES случайных предметов
(по частоте в степени NOISE) от него отходят. Правдоподобие предмета —
q(w) · exp(O[w] · h), где q — распределение соперников (шумовой контраст:
оценка отвечает log P(w|c) − log q(w)).

Полный перебор словаря («топ-k») идёт упакованными большими целыми: векторы
значений раскладываются в 32-разрядные клетки, по слову на клетку; 32 умножения
длинного целого на маленькое число дают оценки ВСЕМ словам сразу.

Кирпичики: learn(history, target, soft) -> зазор верного продолжателя над
соперниками до шага; context(history, soft) -> вектор контекста h; score(h,
item) -> O[item] · h; belief(h, item) -> правдоподобие q · exp(оценка);
top(history, soft, k) -> [(номер, вероятность)] лучшие продолжатели-слова;
near(item, k) -> [(номер, косинус)] соседи по значению; rivals(item, n) ->
случайные соперники; to_bytes()/load_bytes() -> сохранение и восстановление.
"""
from __future__ import annotations

import heapq
import math
import operator
import random
import struct
from array import array
from typing import Callable, Dict, List, Sequence, Tuple

from . import text

D = 32                 # размерность вектора
WINDOW = 3             # сколько предыдущих предметов смотрит контекст (позиции −1, −2, −3)
NEGATIVES = 5          # сколько случайных соперников на шаг
LR_MAX = 0.05          # шаг учёбы в начале жизни
LR_MIN = 0.005         # нижний предел шага
LR_STEPS = 2_000_000   # за столько шагов шаг спадает от LR_MAX к LR_MIN
CHUNK_SHARE = 0.5      # какая доля градиента слова уходит его кусочкам
NOISE = 0.75           # степень частоты в распределении соперников (как в word2vec)
TABLE = 4096           # размер таблицы случайного выбора соперников
TABLE_EVERY = 4000     # пересборка таблицы каждые столько шагов
ROWS_STALE = 5000      # после стольких шагов строки полного перебора пересобираются
H_CLIP = 64            # наибольший элемент увеличенного контекста (клетка 32 бита, переполнения нет)
BIAS = 1 << 31         # сдвиг, чтобы разряды оставались неотрицательными


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    """Скалярное произведение двух векторов."""
    return sum(map(operator.mul, a, b))


def add_to(a: array, c: float, b: Sequence[float]) -> None:
    """Прибавить к вектору a вектор b, умноженный на число c (на месте)."""
    if not c:
        return
    for j in range(len(a)):
        a[j] += c * b[j]


def mean_of(parts: Sequence[array], d: int) -> array:
    """Среднее нескольких векторов (пустой список — нули)."""
    out = array("f", bytes(4 * d))
    if parts:
        for p in parts:
            add_to(out, 1.0 / len(parts), p)
    return out


def sigmoid(x: float) -> float:
    """Логистическая функция (без переполнения)."""
    if x > 30.0:
        return 1.0
    if x < -30.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-x))


class Embedder:
    """Векторы предметов: значение, контексты по позициям, кусочки слова."""

    def __init__(self, lex, d: int = D, seed: int = 17) -> None:
        self.lex = lex
        self.d = d
        self.rng = random.Random(seed)
        self.out: Dict[int, array] = {}            # значение O
        self.ctx: List[Dict[int, array]] = [{} for _ in range(WINDOW)]   # контексты C1..C3
        self.chunk_out: Dict[int, array] = {}      # значения кусочков
        self.chunk_ctx: Dict[int, array] = {}      # контексты кусочков
        self.count: Dict[int, int] = {}            # сколько раз предмет был продолжателем
        self.step = 0
        self.table: List[int] = []                 # соперники выбираются из этой таблицы
        self._words: List[int] = []                # слова словаря для полного перебора
        self._rows: List[int] = []                 # упакованные строки значений
        self._noise: array = array("f")            # q на слово
        self._base = 0                             # сдвиг всех разрядов
        self._lex_len = -1
        self._rows_step = -1

    # --- рождение векторов ------------------------------------------------------

    def _random(self) -> array:
        """Случайный маленький вектор (как начальные контексты word2vec)."""
        r = self.rng.uniform
        return array("f", [r(-0.5 / self.d, 0.5 / self.d) for _ in range(self.d)])

    def _zero(self) -> array:
        return array("f", bytes(4 * self.d))

    def chunk_ids(self, item: int) -> List[int]:
        """Номера кусочков предмета (у знака конца предложения их нет)."""
        name = self.lex.name(item)
        if not name.startswith("w:"):
            return []
        return [self.lex.id(g) for g in text.grams(name)]

    def _born(self, item: int) -> array:
        """Вектор-значение нового предмета: среднее значений его кусочков,
        если они уже учились, иначе случайный."""
        chunks = [self.chunk_out[g] for g in self.chunk_ids(item) if g in self.chunk_out]
        v = mean_of(chunks, self.d) if chunks else self._zero()   # необученное слово молчит, а не шумит
        self.out[item] = v
        return v

    def value(self, item: int) -> array:
        """Значение предмета: O[item] плюс среднее значений его кусочков."""
        own = self.out.get(item)
        if own is None:
            own = self._born(item)
        chunks = [self.chunk_out[g] for g in self.chunk_ids(item) if g in self.chunk_out]
        if not chunks:
            return own
        return array("f", [a + b for a, b in zip(own, mean_of(chunks, self.d))])

    def _chunk(self, table: Dict[int, array], g: int) -> array:
        """Вектор кусочка: контекстный рождается случайным, значение — нулевым."""
        v = table.get(g)
        if v is None:
            v = table[g] = self._random() if table is self.chunk_ctx else self._zero()
        return v

    def _ctx(self, pos: int, item: int) -> array:
        """Вектор-контекст предмета с позиции pos (рождается случайным: случайность
        ломает симметрию, иначе все шаги учёбы были бы одинаковыми)."""
        v = self.ctx[pos].get(item)
        if v is None:
            v = self.ctx[pos][item] = self._random()
        return v

    # --- контекст и оценки ------------------------------------------------------

    def context(self, history: Sequence[int], soft: Sequence[int] = ()) -> array:
        """Вектор контекста: сумма векторов-контекстов WINDOW предыдущих предметов;
        для ближайшего слова добавляется среднее контекстов его кусочков (soft)."""
        h = self._zero()
        for pos in range(min(WINDOW, len(history))):
            v = self._ctx(pos, history[-1 - pos])
            add_to(h, 1.0, v)
            if pos == 0 and soft:
                for g in soft:
                    add_to(h, CHUNK_SHARE / len(soft), self._chunk(self.chunk_ctx, g))
        return h

    def score(self, h: Sequence[float], item: int) -> float:
        """Оценка предмета item после контекста h (чем больше, тем вероятнее)."""
        own = self.out.get(item)
        if own is None:
            own = self._born(item)
        return dot(own, h)

    def belief(self, h: Sequence[float], item: int) -> float:
        """Правдоподобие предмета после контекста h: q(item) · exp(оценка)."""
        return (self.count.get(item, 0) + 1) ** NOISE * math.exp(min(60.0, self.score(h, item)))

    def rivals(self, item: int, n: int) -> List[int]:
        """N разных случайных предметов, не равных item (по частоте в степени NOISE)."""
        out: List[int] = []
        room = min(n, len(self.count) - 1)      # разных соперников не больше, чем знаем предметов
        if len(self.table) < 2 or room <= 0:
            return out
        tries = 0
        while len(out) < room and tries < 20 * n:   # предохранитель: таблица может быть перекошена
            tries += 1
            r = self.table[self.rng.randrange(len(self.table))]
            if r != item and r not in out:
                out.append(r)
        return out

    def _build_table(self) -> None:
        """Пересобрать таблицу соперников по частотам продолжателей."""
        items = sorted(self.count.items())
        total = sum(c ** NOISE for _, c in items)
        table: List[int] = []
        for item, c in items:
            table.extend([item] * max(1, int(TABLE * (c ** NOISE) / total)))
        self.table = table

    # --- ученье -----------------------------------------------------------------

    def learn(self, history: Sequence[int], target: int, soft: Sequence[int] = ()) -> float:
        """Один шаг: после history шёл target. Возвращает зазор оценки верного
        продолжателя над лучшим соперником ДО шага (мера былой уверенности)."""
        self.step += 1
        lr = max(LR_MIN, LR_MAX * (1.0 - self.step / LR_STEPS))
        h = self.context(history, soft)
        chunks = self.chunk_ids(target)
        t = self._zero()
        add_to(t, 1.0, self.out.get(target) or self._born(target))
        if chunks:
            add_to(t, 1.0, mean_of([self._chunk(self.chunk_out, g) for g in chunks], self.d))
        gap = self.score(h, target)
        grad = self._zero()
        best_rival = -1e9
        push = lr * sigmoid(-dot(t, h))
        add_to(self.out[target], push, h)
        if chunks:
            for g in chunks:
                add_to(self._chunk(self.chunk_out, g), push * CHUNK_SHARE / len(chunks), h)
        add_to(grad, sigmoid(-dot(t, h)), t)
        for rival in self.rivals(target, NEGATIVES):
            own = self.out.get(rival)
            if own is None:
                own = self._born(rival)
            g = sigmoid(dot(own, h))
            best_rival = max(best_rival, dot(own, h))
            add_to(grad, -g, own)
            add_to(own, -lr * g, h)
        self.count[target] = self.count.get(target, 0) + 1
        for pos in range(min(WINDOW, len(history))):
            item = history[-1 - pos]
            add_to(self._ctx(pos, item), lr, grad)
            if pos == 0 and soft:
                for g in soft:
                    add_to(self._chunk(self.chunk_ctx, g), lr * CHUNK_SHARE / len(soft), grad)
        if self.step % TABLE_EVERY == 0 or not self.table:
            self._build_table()
        return gap - best_rival

    # --- полный перебор словаря ---------------------------------------------------

    def _refresh_rows(self) -> None:
        """Пересобрать упакованные строки значений, если словарь вырос или прошло много шагов.
        Масштаб клетки подстраивается под самый большой элемент векторов, чтобы
        крошечные ранние векторы не терялись в округлении."""
        if self._rows and len(self.lex) - self._lex_len < 256 and self.step - self._rows_step < ROWS_STALE:
            return
        words = [i for i, name in enumerate(self.lex.items()) if name.startswith("w:")]
        peak = 1e-6
        for w in words:
            v = self.out.get(w)
            if v is not None:
                peak = max(peak, max(abs(x) for x in v))
        lane_scale = (1 << 18) / peak            # клетка: (v + peak) * lane_scale <= 2^19
        rows = []
        for j in range(self.d):
            lanes = array("I", (int((self.out[w][j] + peak) * lane_scale) if w in self.out
                                else int(peak * lane_scale) for w in words))
            rows.append(int.from_bytes(lanes.tobytes(), "little"))
        self._words, self._rows = words, rows
        self._noise = array("f", ((self.count.get(w, 0) + 1) ** NOISE for w in words))
        self._base = int.from_bytes((array("I", [BIAS]) * len(words)).tobytes(), "little")
        self._lex_len, self._rows_step = len(self.lex), self.step

    def top_h(self, h: Sequence[float], k: int = 10) -> List[Tuple[int, float]]:
        """Лучшие продолжатели-слова после контекста h: [(номер, вероятность 0..1)]
        по убыванию; сумма вероятностей по всем словам равна 1. Контекст
        увеличивается так, чтобы его наибольший элемент стал H_CLIP / 2."""
        self._refresh_rows()
        if not self._rows:
            return []
        peak = max(abs(x) for x in h) or 1.0
        h_scale = (H_CLIP / 2) / peak
        hi = [min(H_CLIP, max(-H_CLIP, int(round(x * h_scale)))) for x in h]
        total = self._base
        for x, row in zip(hi, self._rows):
            if x:
                total += x * row
        lanes = array("I")
        lanes.frombytes(total.to_bytes(4 * len(self._words), "little"))
        best = max(lanes)
        scale = 1.0 / ((1 << 18) * h_scale)
        exps = array("f", map(math.exp, ((lane - best) * scale for lane in lanes)))
        mass = [e * q for e, q in zip(exps, self._noise)]
        whole = sum(mass) or 1.0
        order = heapq.nlargest(k, range(len(mass)), key=mass.__getitem__)
        return [(self._words[i], mass[i] / whole) for i in order]

    def top(self, history: Sequence[int], soft: Sequence[int] = (), k: int = 10) -> List[Tuple[int, float]]:
        """Лучшие продолжатели-слова после history (то же, что top_h по готовому контексту)."""
        return self.top_h(self.context(history, soft), k)

    def refresh(self) -> None:
        """Заставить пересобрать строки полного перебора при следующем запросе."""
        self._rows_step = -10 ** 9

    def near(self, item: int, k: int = 5) -> List[Tuple[int, float]]:
        """Самые близкие по значению слова: [(номер, косинус 0..1)]."""
        mine = self.value(item)
        norm = math.sqrt(dot(mine, mine))
        if norm <= 0.0:
            return []
        ranked = []
        for other, v in self.out.items():
            if other == item or not self.lex.name(other).startswith("w:"):
                continue
            other_norm = math.sqrt(dot(v, v))
            if other_norm > 0.0:
                ranked.append((dot(mine, v) / (norm * other_norm), other))
        ranked.sort(reverse=True)
        return [(o, s) for s, o in ranked[:k]]

    # --- диск ----------------------------------------------------------------------

    def _tables(self) -> List[Dict[int, array]]:
        return [self.out] + list(self.ctx) + [self.chunk_out, self.chunk_ctx]

    def to_bytes(self) -> bytes:
        """Состояние в байтах: заголовок, шесть таблиц векторов, частоты продолжателей."""
        out = bytearray(b"EMB1")
        out += struct.pack("<II", self.d, self.step)
        for table in self._tables():
            ids = sorted(table)
            flat = array("f")
            for i in ids:
                flat.extend(table[i])
            out += struct.pack("<I", len(ids)) + array("I", ids).tobytes() + flat.tobytes()
        pairs = sorted(self.count.items())
        out += struct.pack("<I", len(pairs))
        out += array("I", [i for i, _ in pairs]).tobytes() + array("I", [c for _, c in pairs]).tobytes()
        return bytes(out)

    def load_bytes(self, data: bytes) -> bool:
        """Восстановить состояние из байтов; не те данные — False (векторы остаются прежними)."""
        try:
            if data[:4] != b"EMB1":
                return False
            d, step = struct.unpack_from("<II", data, 4)
            if d != self.d:
                return False
            pos = 12
            tables = []
            for _ in range(6):
                (n,) = struct.unpack_from("<I", data, pos)
                pos += 4
                ids = array("I")
                ids.frombytes(data[pos:pos + 4 * n])
                pos += 4 * n
                vals = array("f")
                vals.frombytes(data[pos:pos + 4 * n * d])
                pos += 4 * n * d
                tables.append({i: vals[j * d:(j + 1) * d] for j, i in enumerate(ids)})
            (n,) = struct.unpack_from("<I", data, pos)
            pos += 4
            ids = array("I")
            ids.frombytes(data[pos:pos + 4 * n])
            pos += 4 * n
            counts = array("I")
            counts.frombytes(data[pos:pos + 4 * n])
        except (struct.error, ValueError):
            return False
        self.out, self.chunk_out, self.chunk_ctx = tables[0], tables[4], tables[5]
        self.ctx = [tables[1], tables[2], tables[3]]
        self.count = {int(i): int(c) for i, c in zip(ids, counts)}
        self.step = step
        self._build_table()
        return True
