# -*- coding: utf-8 -*-
"""Кора: арифметика нейронного взгляда (вложения признаков, память состояния, скрытое состояние, головка).

Вход — контекст (номера последних токенов, последний в конце), словарь и
классы слов; выход — скрытое состояние, логиты, потеря и шаг весов. Функция —
обобщение по СМЫСЛУ: признаки контекста (слово, пропуск, пара, тройка, голова
фразы, суффикс, класс — те же ключи, что у «весов», features.featurize)
получают обучаемые векторы; признаки, похожие по употреблению, получают
похожие векторы, и выученное об одном переносится на другое.

Устройство (этап 486, Кора-2): s = b + Σ E_f — сумма векторов активных
признаков (это матрица·one-hot БЕЗ плотного слоя: на токен обновляются лишь
~15 активных строк, а не вся матрица); h = tanh(s); логит слова c =
априорная частота c + U_c·h (отклонение ограничено потолком dev_max — вектор
растёт, пока не достигнет потолка, дальше градиент нулевой). Потеря — softmax
по кандидатам ∪ «остальное» (живой путь, step_cands) либо сэмплированный
softmax (лаборатория, step). Арифметика — упакованными целыми (pack.py): на
токен — десятки C-операций и два прохода по d полям, а не тысячи Python-операций.

ПАМЯТЬ СОСТОЯНИЯ (этап 493): s = b + Σ E_f + R·h_{t−1} — скрытое состояние
предыдущего токена входит в текущий шаг через обучаемую матрицу R (d
упакованных строк; строка i умножается на поле i состояния). Тема и ожидание
живут в состоянии через сотни токенов — дальше любого окна признаков.
Обучение — обратное распространение по состоянию на memory шагов назад
(trace: признаки, входное состояние и производная тангенса каждого шага):
градиент будущего идёт через Rᵀ и тангенс прежнего шага к его признакам.
Правило вызовов: ПОСЛЕДОВАТЕЛЬНЫЕ проходы (step, step_cands, step_full,
warm, advance) двигают состояние; ПРОИЗВОЛЬНЫЙ ДОСТУП (view, probs, suggest)
прогревают состояние САМИМ контекстом (ctx короче или равен span): ответ
зависит только от ctx — повторный вызов и вызов после перезагрузки с диска
дают то же самое. Внутри прохода учёбы свои слова берутся по несомому
состоянию (carry). memory = 0 — прежняя Кора-2 без состояния.

Кирпичики: Neuro.row (ключ признака -> входной вектор; очередь LRU), Neuro.orow (номер
слова -> выходной вектор), Neuro.reset (очистить память состояния), Neuro.warm
(предыстория -> состояние после неё, без учёбы), Neuro.advance (контекст ->
состояние после него, без учёбы), Neuro._sum (признаки и состояние -> s),
Neuro._recall (R·h), Neuro._activate (s -> h, производные, h упакованный),
Neuro._logits (кандидаты, h, словарь -> отклонения и флаги потолка),
Neuro._backward (градиенты по списку кандидатов -> шаг весов), Neuro._step_input (градиент к s -> шаг
входных строк и смещения; -> dL/ds), Neuro._step_output (градиенты слов -> шаг выходных векторов),
Neuro._through (градиент будущего через Rᵀ и тангенс прежнего шага),
Neuro._recur (шаг R и прежних шагов памяти), Neuro.suggest
(свои слова — топ по всему словарю; full.py — полный softmax),
Neuro.view (контекст, слова, словарь, классы -> вероятности и «остальное»),
Neuro.probs (контекст, слова, словарь, классы -> softmax по списку),
Neuro.step (сэмплированный шаг), Neuro.step_cands (шаг по кандидатам).
"""
from __future__ import annotations

import random
from array import array
from collections import deque
from itertools import islice
from math import exp, log
from typing import Deque, Dict, List, Optional, Sequence, Tuple

from ..features import HEAD_SCAN, featurize
from ..weights import View
from . import pack
from .suggest import suggest

try:                       # Python 3.12+: произведение суммирует C
    from math import sumprod as dot
except ImportError:        # младшие версии: та же сумма через map (тоже C)
    from operator import mul

    def dot(a, b) -> float:
        """Скалярное произведение двух векторов."""
        return sum(map(mul, a, b))

SPAN = HEAD_SCAN + 4       # сколько последних токенов видят признаки (голова фразы — до HEAD_SCAN)
QUANT = 1 << pack.G        # скаляр градиента хранится целым: n = g·QUANT


def quant(g: float) -> int:
    """Вещественный градиент -> целый скаляр (округление к ближайшему)."""
    return int(g * QUANT + (0.5 if g > 0.0 else -0.5))


class Neuro:
    """Вложения признаков + память состояния + тангенс + выходные векторы слов; шаг — простой градиентный спуск."""

    def __init__(self, d: int = 64, lr: float = 0.3, dev_max: float = 6.0, seed: int = 7,
                 rows: int = 300000, drop: int = 2, memory: int = 0, keep: float = 0.9) -> None:
        self.d, self.lr, self.dev_max = d, lr, dev_max
        self.span = SPAN
        self.drop = drop                              # прореживание входа при учёбе: из drop признаков один теряется, сумма умножается на drop/(drop-1)
        self.rows = rows                              # бюджет входных строк (признаков)
        self.rng = random.Random(seed)
        self.emb: Dict[int, int] = {}                 # ключ признака -> упакованный входной вектор
        self.out: Dict[int, int] = {}                 # номер слова -> упакованный выходной вектор
        self.bias = 0                                 # упакованное смещение (ноль)
        self.steps = 0
        self.touched = set()                    # слова, чьи выходные векторы изменились последним шагом (suggest.matrix)
        self.tab = pack.tables(lr, d)
        self._amp = int(0.5 * pack.SCALE)             # размах случайного входного вектора
        self._inv = 1.0 / (1 << pack.Q)
        self.memory = max(0, memory)                  # на сколько шагов назад градиент идёт по состоянию (0 — без памяти состояния)
        self.keep = keep                              # доля состояния, переходящая в следующий шаг (диагональ R при старте)
        self.state = 0                                # скрытое состояние после последнего последовательного токена (упакованное)
        self.trace: Deque[list] = deque(maxlen=self.memory or 1)   # последние шаги: [признаки, входное состояние, производная тангенса]
        self._warmed: Tuple[tuple, int] = ((), 0)   # кэш прогорева: (предыстория, состояние после неё) — сбрасывается любым шагом весов
        self.rec: List[int] = []                      # строки R (истинная форма: s_j = Σ_i row_i[j]·h_i); пусто — без памяти состояния
        self.recT: List[int] = []                     # столбцы R (обратный ход Rᵀ·ds); строится из строк
        if self.memory:
            # старт — почти ЕДИНИЧНАЯ матрица (диагональ keep) с малым шумом: состояние хранит затухающий след
            # прошлого (keep за шаг), и градиент будущего идёт назад с тем же множителем — иначе при малой
            # случайной R он затухает геометрически и дальние зависимости не выучиваются (замер этапа 493)
            start = max(1, self._amp // int(2 * d ** 0.5))
            diag = int(keep * pack.SCALE)
            pick = self.rng.randint
            self.rec = [pack.signed(pack.pack([(diag if lane == at else 0) + pick(-start, start) for lane in range(d)]), d)
                        for at in range(d)]
            self.recT = pack.transpose(self.rec, d)

    def row(self, key: int) -> int:
        """Входной вектор признака (первая встреча — случайный малый; использование — в конец очереди LRU)."""
        found = self.emb.get(key)
        if found is None:
            amp, rnd = self._amp, self.rng.randint
            found = self.emb[key] = pack.pack([rnd(-amp, amp) for _ in range(self.d)])
        else:
            self.emb[key] = self.emb.pop(key)   # часто используемые строки вытесняются последними
        return found

    def orow(self, word: int) -> int:
        """Выходной вектор слова (первая встреча — нулевой: до учёбы логит равен частоте)."""
        found = self.out.get(word)
        if found is None:
            found = self.out[word] = 0
        return found

    def _evict(self) -> None:
        """Бюджет полон: забыть реже всего использовавшуюся десятую часть входных строк (между токенами)."""
        if len(self.emb) >= self.rows:
            for key in list(islice(self.emb, self.rows // 10)):
                del self.emb[key]

    def reset(self, state: int = 0) -> None:
        """Память состояния в заданное состояние (по умолчанию — пустое); след шагов очищен."""
        self.state = state
        self.trace.clear()

    def advance(self, ctx: Sequence[int], vocab, classes=None) -> None:
        """Состояние после контекста (без учёбы): один последовательный шаг вперёд."""
        if not self.rec:
            return
        feats = self._feats(ctx, vocab, classes)
        self.state = pack.exact(self._activate(self._sum(feats)[0])[2], self.d)

    def warm(self, lead: Sequence[int], vocab, classes=None) -> None:
        """Прогреть память состояния на предыстории: состояние — после её последнего токена (без учёбы).

        Приростный прогрев: если предыстория — это прежняя предыстория плюс
        одно слово (так растёт контекст при порождении и в живом замере),
        состояние делается одним шагом от запомненного, а не всеми шагами
        заново. Любой шаг весов сбрасывает кэш."""
        lead = list(lead)[-self.span:]
        known, state = self._warmed
        if known == tuple(lead):
            self.reset(state)                            # то же состояние, а след шагов — пустой
            return
        if lead and known == tuple(lead[:-1]):
            self.reset(state)
            self.advance(lead, vocab, classes)
        else:
            self.reset()
            ctx: List[int] = []
            for sym in lead:
                ctx = (ctx + [sym])[-self.span:]
                self.advance(ctx, vocab, classes)
        self._warmed = (tuple(lead), self.state)

    def _feats(self, ctx: Sequence[int], vocab, classes) -> List[int]:
        """Ключи активных признаков контекста."""
        return featurize(ctx[-self.span:], vocab, classes)

    def _recall(self) -> int:
        """R·h — вклад памяти состояния в s: d умножений строки R на поле состояния и по-полевой сдвиг."""
        acc = 0
        for row, lane in zip(self.rec, pack.unpack(self.state, self.d)):
            if lane:
                acc += row * lane
        return pack.shift(acc, self.d)

    def _sum(self, feats: List[int], learn: bool = False, recur: bool = True) -> Tuple[int, List[int]]:
        """s = смещение + сумма входных векторов признаков (+ R·h — память состояния) -> (s, вошедшие признаки).

        При учёбе каждый drop-й признак случайно теряется, а сумма
        умножается на drop/(drop−1) — прореживание: модель не может
        положиться на один признак, и повторные круги по истории не
        превращаются в заучивание (этап 486)."""
        if learn and self.drop > 1 and len(feats) > 1:
            keep = [key for key in feats if self.rng.randrange(self.drop)]
            if keep and len(keep) < len(feats):
                total, _ = self._sum(keep, recur=False)
                total = (total * self.drop) // (self.drop - 1)
                return (total + self._recall()) if recur and self.rec else total, keep
        total = self.bias
        for key in feats:
            total += self.row(key)
        if recur and self.rec:
            total += self._recall()
        return total, feats

    def _activate(self, s: int) -> Tuple[array, array, int, array]:
        """s -> (h полями, производная lr·(1 − h²) полями, h упакованный, производная (1 − h²) полями) — таблицей."""
        lanes = pack.unpack(s, self.d)
        tab, off, shift = self.tab, pack.LIMIT, pack.SHIFT
        try:
            pairs = [tab[(v >> shift) + off] for v in lanes]
        except IndexError:                           # аргумент за ±32: тангенс насыщен
            pairs = [tab[pack.clip(v >> shift) + off] for v in lanes]
        hs, qs, ds = zip(*pairs)
        harr = array('q', hs)
        return harr, array('q', qs), int.from_bytes(harr.tobytes(), 'little'), array('q', ds)

    def _logits(self, cands, harr, vocab) -> Tuple[List[float], List[bool]]:
        """Логиты слов: априорная частота + вектор·h (под потолком). -> (логиты, флаги потолка)."""
        d, inv, cap, unpack = self.d, self._inv, self.dev_max, pack.unpack
        out, flags = [], []
        for word in cands:
            dev = dot(unpack(self.orow(word), d), harr) * inv
            if dev > cap:
                dev, hit = cap, True
            elif dev < -cap:
                dev, hit = -cap, True
            else:
                hit = False
            out.append(vocab.log_prior(word) + dev)
            flags.append(hit)
        return out, flags

    def _backward(self, feats, harr, qarr, hp, grads, cands, flags,
                  darr: Optional[array] = None, state_in: int = 0) -> None:
        """Шаг весов (список кандидатов): dE_f = dL/ds, dU_c = g_c·h; строка под потолком не растёт.
        При памяти состояния — ещё шаг R и прежних шагов (state_in — состояние на входе шага)."""
        acc, ups = 0, []
        for g, word, hit in zip(grads, cands, flags):
            if g and not hit:
                n = quant(g)
                if n:
                    acc += self.out[word] * n
                    ups.append((word, n))
        ds = self._step_input(feats, pack.unpack(acc, self.d), qarr)
        self._step_output(ups, hp)
        if self.rec and darr is not None:
            self._recur(feats, state_in, darr, ds)

    def _step_input(self, feats, lanes, qarr) -> int:
        """Шаг входных строк и смещения: dL/ds (поля в масштабе квантованного градиента) · производная тангенса.
        -> dL/ds шага (упакованный) — им градиент будущего идёт в прежние шаги памяти состояния."""
        dh = pack.pack([(a * q) >> pack.DOWN for a, q in zip(lanes, qarr)])
        self._warmed = ((), 0)                     # веса изменились: прогретое состояние устарело
        emb = self.emb
        for key in feats:
            emb[key] -= dh
        self.bias -= dh
        return dh

    def _step_output(self, ups, hp) -> None:
        """Шаг выходных векторов: U_w −= h·n_w (n — квантованный градиент; нулевой пропускается)."""
        out = self.out
        for word, n in ups:
            if n:
                out[word] = self.orow(word) - hp * n
                self.touched.add(word)

    def _through(self, ds: int, darr: array) -> int:
        """Градиент будущего через память состояния: (Rᵀ·ds) ⊙ (1 − h²) прежнего шага -> dL/ds прежнего шага.

        dL/dh_i = Σ_j R[i][j]·ds_j — СТОЛБЦАМИ: столбец j умножается на поле j градиента
        (строки дали бы R·ds — другую матрицу; замер этапа 493 это поймал)."""
        acc = 0
        for col, lane in zip(self.recT, pack.unpack(ds, self.d)):
            if lane:
                acc += col * lane
        back = pack.unpack(pack.shift(acc, self.d), self.d)
        return pack.pack([(a * q) >> pack.DERIV for a, q in zip(back, darr)])

    def _apply(self, feats, dh: int) -> None:
        """Прибавить градиент к входным строкам прежнего шага (вытесненная строка не возрождается)."""
        emb = self.emb
        for key in feats:
            if key in emb:
                emb[key] -= dh
        self.bias -= dh

    def _recur(self, feats, state_in: int, darr: array, ds: int) -> None:
        """Шаг памяти состояния: dR = Σ ds_k ⊗ h_{k−1} по текущему и memory прежним шагам;
        градиент будущего (через Rᵀ и тангенс) прибавляется к признакам прежних шагов."""
        d, unpack, shift, signed = self.d, pack.unpack, pack.shift, pack.signed
        ds = signed(ds, d)                                                  # истинная форма: произведение на поле точно
        grow = [shift(ds * lane, d) for lane in unpack(state_in, d)]        # строки: dR[i][:] = h_i·ds[:]
        gcol = [shift(state_in * lane, d) for lane in unpack(ds, d)]        # столбцы: dR[:][j] = h[:]·ds_j
        for past in reversed(self.trace):
            ds = signed(self._through(ds, past[2]), d)
            self._apply(past[0], ds)
            for at, lane in enumerate(unpack(past[1], d)):
                if lane:
                    grow[at] += shift(ds * lane, d)
            for at, lane in enumerate(unpack(ds, d)):
                if lane:
                    gcol[at] += shift(past[1] * lane, d)
        for at, row in enumerate(grow):
            if row:
                self.rec[at] -= row
        for at, col in enumerate(gcol):
            if col:
                self.recT[at] -= col
        self.trace.append([feats, state_in, darr])

    def suggest(self, ctx, vocab, classes=None, limit: int = 40, extra=(), carry: bool = False) -> List[int]:
        """СВОИ слова: топ продолжений по выходным векторам всей модели (suggest.py), затем extra.
        carry=True — по состоянию коры (внутри последовательного прохода учёбы), иначе — по контексту."""
        return suggest(self, ctx, vocab, classes, limit, extra, carry=carry)

    def view(self, ctx, words, vocab, classes=None) -> View:
        """Вероятности слов после контекста: softmax по словам ∪ «остальное» (масса по частоте).
        Память состояния прогревается самим контекстом: ответ зависит только от ctx."""
        self.warm(ctx, vocab, classes)
        feats = self._feats(ctx, vocab, classes)
        harr = self._activate(self._sum(feats)[0])[0]
        raw, _ = self._logits(words, harr, vocab)
        rest = max(1e-9, 1.0 - sum(map(vocab.freq, words)))
        z_other = log(rest)          # слова вне списка — со своей частотой (отклонение 0)
        top = max(raw + [z_other])
        exps = [exp(s - top) for s in raw]
        other = exp(z_other - top)
        total = sum(exps) + other
        return View(dict(zip(words, [e / total for e in exps])), other / total, rest, vocab)

    def probs(self, ctx, words, vocab, classes=None) -> List[float]:
        """Мягкий максимум логитов по списку words (нормировка только по списку).
        Память состояния прогревается самим контекстом: ответ зависит только от ctx."""
        self.warm(ctx, vocab, classes)
        feats = self._feats(ctx, vocab, classes)
        raw, _ = self._logits(words, self._activate(self._sum(feats)[0])[0], vocab)
        top = max(raw)
        exps = [exp(s - top) for s in raw]
        total = sum(exps)
        return [e / total for e in exps]

    def step_cands(self, ctx, target: int, cands, rest: float, vocab, classes=None,
                   learn: bool = True) -> float:
        """Токен по НАСТОЯЩИМ кандидатам: softmax по cands ∪ «остальное» (масса rest по частоте).

        Живой путь: соперники — правдоподобные продолжения (их предлагают счёт и
        веса), вся остальная масса — одно «остальное» с логитом ln(rest); масса не
        может утечь к неоценённым словам. Цель вне кандидатов получает долю «остального».
        -> потеря цели ДО обновления; при learn — шаг весов. Память состояния двигается вперёд.
        """
        if learn:
            self._evict()
        state_in = self.state
        feats = self._feats(ctx, vocab, classes)
        s, feats = self._sum(feats, learn)
        harr, qarr, hp, darr = self._activate(s)
        raw, flags = self._logits(cands, harr, vocab)
        z_rest = log(rest)
        top = max(raw + [z_rest])
        exps = [exp(s - top) for s in raw]
        other = exp(z_rest - top)
        total = sum(exps) + other
        at = cands.index(target) if target in cands else -1
        loss = log(total) - (raw[at] - top) if at >= 0 else (
            log(total) - (z_rest - top) - log(vocab.smooth(target) / rest))
        if self.rec:
            self.state = pack.exact(hp, self.d)      # истинная форма: произведение R·h точно
        if not learn:
            return loss
        grads = [e / total for e in exps]
        if at >= 0:
            grads[at] -= 1.0
        self._backward(feats, harr, qarr, hp, grads, cands, flags, darr, state_in)
        self.steps += 1
        return loss

    def step(self, ctx, target: int, negs, qs, vocab, classes=None, learn: bool = True) -> float:
        """Один токен: сэмплированный softmax (цель + соперники с весами 1/(k·q)) — лаборатория."""
        cands = [target] + list(negs)
        if learn:
            self._evict()
        state_in = self.state
        feats = self._feats(ctx, vocab, classes)
        s, feats = self._sum(feats, learn)
        harr, qarr, hp, darr = self._activate(s)
        raw, flags = self._logits(cands, harr, vocab)
        top = max(raw)
        count = len(negs)
        exps = [exp(s - top) for s in raw]
        total = exps[0]
        for e, q in zip(exps[1:], qs):
            total += e / (count * q) if q > 0.0 else 0.0
        loss = log(total) - (raw[0] - top)
        if self.rec:
            self.state = pack.exact(hp, self.d)      # истинная форма: произведение R·h точно
        if not learn:
            return loss
        grads = [exps[0] / total - 1.0]
        grads += [e / (count * q * total) if q > 0.0 else 0.0 for e, q in zip(exps[1:], qs)]
        self._backward(feats, harr, qarr, hp, grads, cands, flags, darr, state_in)
        self.steps += 1
        return loss
