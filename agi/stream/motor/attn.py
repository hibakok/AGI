# -*- coding: utf-8 -*-
"""ВНИМАНИЕ на Моторе: предсказание следующего токена вниманием по длинному
контексту (этап 495).

Кирпичик: вход — число строк словаря (слова + класс «редкое»), AttnConfig,
частоты слов (для старта); выход — объект Attn; функция — по последним ctx
токенам (окно до 64 и длиннее) давать вероятности всех слов и учиться на
каждом токене.

Зачем (диагноз по коду, Наработки/СЕССИЯ_285): все рукописные «взгляды»
Потока — повтор (копирование слова вопроса), связка (слово фразы → слово
ответа на расстоянии), эпизоды, ствол памяти — суррогаты одного механизма,
которого не было в обучаемой модели: связывания текущего слова с ЛЮБЫМ словом
контекста на любом расстоянии. Такой механизм — внимание: ответ ищется
взвешенной суммой векторов всех слов окна, веса учатся градиентом.

Устройство (все числа — array('f'); машинный код считает 4 числа сразу):
- E — вложения слов (rows × d);
- вход позиции j — ТРОЙКА соседей in_j = [e_{j−1}; e_j; e_{j+1}] (вложения
  слов; за краями окна — нули): ключ и значение знают соседей слова. Без этого
  один слой внимания не находит «слово после метки» при переменном расстоянии
  (замер этапа 495: ключ по одному слову ничего не знает о соседях — а именно
  «слово-ключ → соседний слово-ответ» и есть работа рукописных взглядов
  повтора и связки). Это «индукционная головка» (Olsson et al., 2022):
  [A][B] … [A] → [B] — копирование по содержанию, без нового кода;
- на каждый токен окна j: (k_j; v_j) = Wkv·in_j — ключ и значение; запрос
  q = Wq·e_последнего — только у ПОСЛЕДНЕГО токена (предсказывается следующий
  токен, остальным позициям запрос не нужен: экономия в ctx раз против
  полного внимания всех позиций);
- головы: вектор d делится на heads частей (dh = d / heads). Оценка токена j
  в голове h: s_j = q_h·k_j[h] / sqrt(dh) − slope_h·(расстояние от j до
  последнего токена). Затухание по расстоянию (ALiBi, Press et al. 2022):
  ближние слова важнее дальних, позиционных параметров нет — окно любой
  длины; slope_h = 2^(−8/(h+1)) — головы смотрят на разных дальностях;
  p = softmax(s) по окну;
- выход головы: out_h = Σ_j p_j·v_j[h]; все головы вместе — вектор d;
- скрытый слой: hid = relu(W·[out; e_последнего; 1]) — соединяет «что нашло
  внимание» с «что сказано сейчас»;
- выход: логит слова = U[слово]·[hid; вход] — прямая связь входа → выход;
  последний столбец U — смещение, при рождении равен логарифму частоты слова
  (модель стартует «угадыванием по частоте» и учит отклонения).

Обучение: softmax, обратное распространение через внимание (dq, dk, dv,
dWkv, dWq и dE на КАЖДУЮ позицию окна — в Моторе этапа 494 все позиции
получали градиент первой: adam_rank1(E, ctx, ones, gx) берёт gx[:dc] для
всех строк), шаг АДАМА по каждому весу. Два режима шага — как у Мотора:
- negs > 0 — БЫСТРЫЙ: цель и negs соперников из таблицы частот, сумма по
  словарю оценивается с поправкой на выбор (важности 1/q); каждый
  exact_every-й шаг — ТОЧНЫЙ (полный словарь вперёд, назад — строки с
  вероятностью не ниже keep): якорь против смещения оценки;
- negs = 0 — всегда точный.
Мерка — потеря по ПОЛНОМУ словарю (loss_full).

Если машинный код недоступен, те же ядра работают на эталоне Python (ref).
"""
from __future__ import annotations

import math
import random
from array import array
from typing import NamedTuple

from . import ref
from .net import _random
from .ref import zeros


class AttnConfig(NamedTuple):
    """Размеры и правила сети «Внимание»."""

    d: int = 64            # ширина вложения и всех векторов (кратна heads и 4)
    ctx: int = 64          # сколько последних токенов видит внимание
    h: int = 256           # ширина скрытого слоя (кратна 4)
    heads: int = 4         # голов внимания (d кратно heads)
    lr: float = 0.002      # шаг Адама
    negs: int = 128        # соперников цели в быстром режиме (0 — точный режим)
    eps: float = 1e-8      # малая добавка Адама
    exact_every: int = 16  # в быстром режиме каждый n-й шаг — точный
    keep: float = 1e-3     # в точном шаге назад идут строки с вероятностью не ниже этой
    table: int = 1 << 16   # размер таблицы выбора соперников
    batch: int = 64        # токенов за шаг сна
    every: int = 1         # шагов сна между шагами модели
    uscale: float = 0.02   # разброс выходных строк при рождении
    escale: float = 0.5    # разброс вложений при рождении


ATTN_TINY = AttnConfig(d=16, ctx=16, h=32, heads=2, negs=16, table=1 << 10, batch=8)
PAD = 4                    # нулевая набивка строк до кратности 4


class Attn:
    """Сеть внимания: предсказание следующего токена. rows — число строк (последняя — класс «редкое»)."""

    def __init__(self, rows: int, cfg: AttnConfig = AttnConfig(),
                 priors: list[float] | None = None, seed: int = 0) -> None:
        if cfg.d % cfg.heads or cfg.d % 4 or cfg.h % 4:
            raise ValueError("d кратно heads и 4, h кратно 4")
        rows = (rows + 3) & ~3
        self.rows, self.cfg = rows, cfg
        d, h, self.T, H = cfg.d, cfg.h, cfg.ctx, cfg.heads
        dh = d // H
        self.dh, self.scale = dh, 1.0 / math.sqrt(dh)
        self.dx, self.hx = 2 * d + PAD, h + PAD
        self.uw = self.hx + self.dx
        rng = random.Random(seed)
        self.E = _random(rows * d, rng, cfg.escale)
        self.Wkv = _random(8 * d * d, rng, (6.0 / (4 * d)) ** 0.5)   # 2d строк × 4d столбцов (тройка соседей)
        self.Wq = _random(d * d, rng, (6.0 / d) ** 0.5)
        self.W = _random(h * self.dx, rng, (6.0 / self.dx) ** 0.5)
        self.U = _random(rows * self.uw, rng, cfg.uscale * 3 ** 0.5)
        for i in range(rows):
            self.U[i * self.uw + h] = -1e30
        for i in range(rows - 4, rows):          # пустые строки (набивка окна): нулевое вложение, никогда не предсказываются
            self.E[i * d:(i + 1) * d] = array("f", bytes(4 * d))
        self.set_priors(priors or [])
        self.t = 0
        self.pad = rows - 4
        self._table = array("q", bytes(8 * cfg.table))
        self._logq = array("f", [-math.log(rows)] * rows)
        self._ident = array("q", range(rows))
        self._i1 = array("q", [0])
        self._one = array("f", [1.0])
        self._slopes = [2.0 ** (-8.0 / (hh + 1)) for hh in range(H)]
        # строки ключей и значений головы hh: KV[j] = (k_j; v_j) длиной 2d;
        # номер строки dh-поля: (j·2d + hh·dh) / dh = j·2H + hh (ключи), + H (значения)
        self._ik = [array("q", [j * 2 * H + hh for j in range(self.T)]) for hh in range(H)]
        self._iv = [array("q", [j * 2 * H + H + hh for j in range(self.T)]) for hh in range(H)]
        # буферы
        self.X, self.IN, self.gX = zeros(self.T * d), zeros(self.T * 4 * d), zeros(self.T * d)
        self.GIN = zeros(self.T * 4 * d)          # градиент входа-тройки по всем позициям (блочное ядро)
        self.KV, self.dKV = zeros(self.T * 2 * d), zeros(self.T * 2 * d)
        self._in = zeros(4 * d)
        self.P = zeros(H * self.T)
        self.Q, self.out, self.gq, self.gx = zeros(d), zeros(d), zeros(d), zeros(d)
        self.z, self.gz = zeros(self.dx), zeros(self.dx)
        self.pre, self.hdn, self.gh = zeros(h), zeros(self.hx), zeros(self.hx)
        self.h2, self.g2 = zeros(self.uw), zeros(self.uw)
        self.gw, self.gWkv, self.gWq = zeros(h * self.dx), zeros(8 * d * d), zeros(d * d)
        self.gE = zeros(self.T * d)                  # градиенты вложений позиций окна (проверка градиента)
        self._gin, self._gj = zeros(4 * d), zeros(d)
        self._kv1, self._gk, self._gv, self._dkv = zeros(2 * d), zeros(2 * d), zeros(2 * d), zeros(2 * d)
        self.s, self.p, self.dp, self.ds = zeros(self.T), zeros(self.T), zeros(self.T), zeros(self.T)
        self._qh, self._oh, self._dqh, self._go = zeros(dh), zeros(dh), zeros(dh), zeros(dh)
        self.logits, self.prob = zeros(rows), zeros(rows)
        self.wctx, self.npad = array("q"), 0
        self._zero = {name: zeros(len(getattr(self, name))) for name in
                      ("X", "IN", "GIN", "gX", "KV", "dKV", "Q", "out", "gq", "z", "gz", "hdn", "h2", "g2", "gh",
                       "gw", "gWkv", "gWq", "gE", "_kv1", "_gk", "_gv", "_oh", "_dqh", "gx", "_in", "_gin")}
        self.k, self.errors = ref.build()
        k = self.k
        self._gput = k.gather_put(d)
        self._mv, self._rmv, self._rk = k.matvec(d), k.rmatvec(d), k.rank1(d)
        self._mv4, self._rmv4, self._rk4 = k.matvec(4 * d), k.rmatvec(4 * d), k.rank1(4 * d)
        self._blk, self._blkr, self._blkrk = k.block_matvec(4 * d), k.block_rmatvec(4 * d), k.block_rank1(4 * d)
        self._mvx, self._rmvx, self._rkx = k.matvec(self.dx), k.rmatvec(self.dx), k.rank1(self.dx)
        self._rk2 = k.rank1(2 * d)
        self._gmh, self._rmgh = k.gather_matvec(dh), k.rmatvec_gather(dh)
        self._gmv, self._rmg = k.gather_matvec(self.uw), k.rmatvec_gather(self.uw)
        n_kv, n_q, n_w, n_u, n_e = 8 * d * d, d * d, h * self.dx, rows * self.uw, rows * d
        self._adam_kv = k.adam_dense(4 * n_kv, 8 * n_kv)
        self._adam_q = k.adam_dense(4 * n_q, 8 * n_q)
        self._adam_w = k.adam_dense(4 * n_w, 8 * n_w)
        self._adam_u = k.adam_rank1(self.uw, 4 * n_u, 8 * n_u)
        self._adam_e = k.adam_rank1(d, 4 * n_e, 8 * n_e)
        self._expsum, self._maxv, self._mulv, self._addv = k.expsum(), k.maxv(), k.mulv(), k.addv()
        self._relu, self._relu_mask = k.relu(), k.relu_mask()

    # ---- рождение ----
    def set_priors(self, priors: list[float]) -> None:
        """Смещения выхода = логарифмы частот (старт — угадывание по частоте)."""
        h = self.cfg.h
        for i in range(min(len(priors), self.rows - 3)):
            self.U[i * self.uw + h] = priors[i]

    def set_counts(self, counts: list[int]) -> None:
        """Таблица соперников (частота^0,75) и логарифмы вероятностей выбора — как у Мотора."""
        w = [(c + 0.5) ** 0.75 for c in counts[:self.rows - 3]]
        while len(w) < self.rows:
            w.append(0.0)
        total = sum(w) or 1.0
        table, acc, j = self._table, 0.0, 0
        n = self.cfg.table
        for i, c in enumerate(w):
            self._logq[i] = math.log(c / total) if c > 0 else -60.0
            acc += c / total
            while j < n and j / n < acc:
                table[j] = i
                j += 1
        while j < n:
            table[j] = len(w) - 4
            j += 1

    def _zero_out(self, *names: str) -> None:
        for name in names:
            getattr(self, name)[:] = self._zero[name]

    # ---- вперёд ----
    def forward(self, ctx: array) -> None:
        """Заполнить z, pre, hdn, h2 по окну ctx (array('q'), длина 1…cfg.ctx)."""
        cfg = self.cfg
        d, H, dh = cfg.d, cfg.heads, self.dh
        if not 1 <= len(ctx) <= self.T:
            raise ValueError("окно внимания: 1…cfg.ctx токенов")
        npad = -len(ctx) % 4                    # ядра expsum/mulv считают по 4 числа: окно дополняется пустыми строками
        self.npad = npad
        if npad:
            ctx = array("q", [self.pad] * npad + list(ctx))
        T = len(ctx)
        self._zero_out("X", "out")
        self._gput(self.X, self.E, ctx, T)
        KV, X, IN = self.KV, self.X, self.IN
        self._zero_out("IN")
        for j in range(T):                               # вход-тройка [e_{j−1}; e_j; e_{j+1}]
            x = j * d
            IN[x * 4 + d:x * 4 + 2 * d] = X[x:x + d]
            if j:
                IN[x * 4:x * 4 + d] = X[x - d:x]
            if j < T - 1:
                IN[x * 4 + 2 * d:x * 4 + 3 * d] = X[x + d:x + 2 * d]
        self._blk(self.Wkv, IN, KV, 2 * d, T)            # ключи и значения всех позиций — один вызов
        last = (T - 1) * d
        self._mv(self.Wq, X[last:last + d], self.Q, d)
        far, s, p = T - 1, self.s, self.p
        for hh in range(H):
            off = hh * dh
            self._gmh(KV, self._ik[hh], self.Q[off:off + dh], s, T)
            slope = self._slopes[hh]
            for j in range(npad):               # пустые строки не получают внимания
                s[j] = -1e9
            for j in range(npad, T):
                s[j] = s[j] * self.scale - slope * (far - j)
            mx = self._maxv(s, T)
            z = self._expsum(s, p, T, mx)
            self._mulv(p, T, 1.0 / z)
            self.P[hh * self.T:hh * self.T + T] = p[:T]
            self._zero_out("_oh")
            self._rmgh(KV, self._iv[hh], p, self._oh, T)
            self.out[off:off + dh] = self._oh
        self._zero_out("z")
        self.z[:d] = self.out
        self.z[d:2 * d] = X[last:last + d]
        self.z[2 * d] = 1.0
        self._mvx(self.W, self.z, self.pre, cfg.h)
        self._zero_out("hdn")
        self._relu(self.pre, self.hdn, cfg.h)
        self.hdn[cfg.h] = 1.0
        self.h2[:self.hx] = self.hdn
        self.h2[self.hx:] = self.z
        self.wctx = ctx

    def logits_full(self) -> array:
        """Логиты всех строк (после forward)."""
        self._gmv(self.U, self._ident, self.h2, self.logits, self.rows)
        return self.logits

    def loss_full(self, ctx: array, target: int) -> float:
        """Потеря по ПОЛНОМУ словарю: −log p(целевой токен), без учёбы."""
        self.forward(ctx)
        lg = self.logits_full()
        mx = self._maxv(lg, self.rows)
        z = self._expsum(lg, self.prob, self.rows, mx)
        return mx + math.log(z) - lg[min(target, self.rows - 4)]

    def probs(self, ctx: array, ids) -> list[float]:
        """Вероятности слов ids по полному словарю (без учёбы)."""
        self.forward(ctx)
        lg = self.logits_full()
        mx = self._maxv(lg, self.rows)
        z = self._expsum(lg, self.prob, self.rows, mx)
        return [math.exp(lg[min(i, self.rows - 4)] - mx) / z for i in ids]

    def top(self, ctx: array, n: int) -> list[tuple[int, float]]:
        """n самых вероятных слов: (номер, вероятность)."""
        self.forward(ctx)
        lg = self.logits_full()
        mx = self._maxv(lg, self.rows)
        z = self._expsum(lg, self.prob, self.rows, mx)
        best = sorted(range(self.rows - 3), key=lg.__getitem__, reverse=True)[:n]
        return [(i, math.exp(lg[i] - mx) / z) for i in best]

    def attend(self, ctx: array) -> list[list[float]]:
        """Веса внимания по головам после forward: [голова][позиция окна] — только настоящие
        строки окна (пустая набивка впереди остаётся за кадром; для показа и проверок)."""
        H, npad = self.cfg.heads, self.npad
        T = npad + len(ctx)
        return [self.P[hh * self.T + npad:hh * self.T + T] for hh in range(H)]

    # ---- учёба ----
    def _alpha(self) -> tuple[float, float]:
        self.t += 1
        c2 = math.sqrt(1.0 - 0.999 ** self.t)
        return self.cfg.lr * c2 / (1.0 - 0.9 ** self.t), self.cfg.eps * c2

    def _softmax(self, src: array, dst: array, n: int) -> float:
        mx = self._maxv(src, n)
        z = self._expsum(src, dst, n, mx)
        self._mulv(dst, n, 1.0 / z)
        return mx + math.log(z)

    def _corrected(self, lc: array, cands: array) -> tuple[float, array]:
        """Оценка полного softmax по выборке (важности 1/q): (потеря, доли p с суммой 1)."""
        lq = self._logq
        best = max(lc[i] - lq[cands[i]] for i in range(len(cands)))
        p = array("f", [math.exp(lc[i] - lq[cands[i]] - best) for i in range(len(cands))])
        z = math.fsum(p)
        p = array("f", [v / z for v in p])     # масштаб в Python: mulv считает по 4 числа, а соперников 1 + negs
        return best + math.log(z) - lc[0], p

    def _backward(self, ctx: array, tgt: int, cands: array, p: array) -> None:
        """Градиенты потери по всем весам (точный или выборочный softmax; p[0] уже с −1).
        Результат: gWkv, gWq, gw, gE (вложения позиций окна: вклады всех троек, куда
        слово входит), gU (строки cands — коэффициенты p, умножаются на вход выхода h2
        шагом Адама)."""
        cfg = self.cfg
        d, h, H, dh, T = cfg.d, cfg.h, cfg.heads, self.dh, len(self.wctx)
        nc = len(cands)
        self._zero_out("g2", "gw", "gz", "gE")
        self._rmg(self.U, cands, p, self.g2, nc)
        self.gh[:] = self.g2[:self.hx]
        self._relu_mask(self.gh, self.pre, h)
        self._rkx(self.gw, self.gh, self.z, h)
        self._rmvx(self.W, self.gh, self.gz, h)
        self._addv(self.gz, self.g2[self.hx:], self.dx)
        last = (T - 1) * d
        gout = self.gz[:d]
        self._zero_out("gq", "dKV", "gWq", "gWkv")
        KV, dp, ds = self.KV, self.dp, self.ds
        for hh in range(H):
            off, base = hh * dh, hh * self.T
            self._go[:] = gout[off:off + dh]
            self._gmh(KV, self._iv[hh], self._go, dp, T)             # dp_j = v_j[h]·gout
            centre = math.fsum(self.P[base + j] * dp[j] for j in range(T))
            for j in range(T):
                ds[j] = self.P[base + j] * (dp[j] - centre)
            self._zero_out("_dqh")
            self._rmgh(KV, self._ik[hh], ds, self._dqh, T)            # dq_h = Σ ds_j k_j[h]
            self.gq[off:off + dh] = self._dqh
            self._zero_out("_gv")
            self._gv[d + off:d + off + dh] = self._go
            self._rk2(self.dKV, self._pp(hh, T), self._gv, T)         # dV += p ⊗ gout
            self._zero_out("_gk")
            self._gk[off:off + dh] = self.Q[off:off + dh]
            self._rk2(self.dKV, ds, self._gk, T)                      # dK += ds ⊗ q
        self._rk(self.gWq, self.gq, self.X[last:last + d], d)
        self._zero_out("gx", "gX")
        self._rmv(self.Wq, self.gq, self.gx, d)
        self._zero_out("GIN")
        self._blkr(self.Wkv, self.dKV, self.GIN, 2 * d, T)          # градиент входа-тройки — все позиции одним вызовом
        self._blkrk(self.gWkv, self.dKV, self.IN, 2 * d, T)         # градиент матрицы проекции — сумма по окну
        GIN, gX = self.GIN, self.gX
        for j in range(T):                                # вклад тройки расходится трём соседям
            x, g = j * d, j * 4 * d
            gX[x:x + d] = GIN[g + d:g + 2 * d]
            if j:                                         # правая часть тройки j−1 — позиции j
                self._gj[:] = gX[x:x + d]
                self._addv(self._gj, GIN[g - 2 * d:g - d], d)
                gX[x:x + d] = self._gj
            if j < T - 1:                                 # левая часть тройки j+1 — позиции j
                self._gj[:] = gX[x:x + d]
                self._addv(self._gj, GIN[g + 4 * d:g + 5 * d], d)
                gX[x:x + d] = self._gj
        self.gE[:T * d] = self.gX[:T * d]
        self._gj[:] = self.gE[last:last + d]                      # последняя позиция: ещё прямой путь и запрос
        self._addv(self._gj, self.gz[d:2 * d], d)
        self._addv(self._gj, self.gx, d)
        self.gE[last:last + d] = self._gj

    def step(self, ctx: array, target: int) -> float:
        """Один шаг учёбы: вернуть потерю на цели (в быстром режиме — оценка)."""
        cfg = self.cfg
        d, h = cfg.d, cfg.h
        self.forward(ctx)
        T = len(self.wctx)
        tgt = min(target, self.rows - 4)
        alpha, eps = self._alpha()
        exact = not cfg.negs or (cfg.exact_every and self.t % cfg.exact_every == 0)
        if exact:
            lg = self.logits_full()
            loss = self._softmax(lg, self.prob, self.rows) - lg[tgt]
            prob, keep = self.prob, cfg.keep
            cands = array("q", [tgt] + [i for i in range(self.rows - 3) if prob[i] >= keep and i != tgt])
            p = array("f", [prob[i] for i in cands])
        else:
            table, n = self._table, len(self._table)
            pick = random.random
            cands = array("q", [tgt] + [table[int(pick() * n)] for _ in range(cfg.negs)])
            lc = zeros(len(cands))
            self._gmv(self.U, cands, self.h2, lc, len(cands))
            loss, p = self._corrected(lc, cands)
        nc = len(cands)
        p[0] -= 1.0
        self._backward(ctx, tgt, cands, p)
        for j in range(T):
            self._i1[0] = self.wctx[j]
            self._adam_e(self.E, self._i1, self._one, self.gE[j * d:(j + 1) * d], 1, alpha, eps)
        self._adam_kv(self.Wkv, self.gWkv, 8 * d * d, alpha, eps)
        self._adam_q(self.Wq, self.gWq, d * d, alpha, eps)
        self._adam_w(self.W, self.gw, h * self.dx, alpha, eps)
        self._adam_u(self.U, cands, p, self.h2, nc, alpha, eps)
        return loss

    def _pp(self, hh: int, T: int) -> array:
        """Веса внимания головы hh как массив (копия): шаг назад читает их после перезаписи p."""
        self.p[:T] = self.P[hh * self.T:hh * self.T + T]
        return self.p

    def state(self) -> dict:
        """Слово о себе (для «статуса»)."""
        return {"шагов": self.t, "строк": self.rows, "окно": self.cfg.ctx,
                "мотор": "эталон Python" if self.errors else "машинный код"}


def build(rows: int, cfg: AttnConfig = AttnConfig(), priors: list[float] | None = None) -> Attn:
    """Собрать сеть внимания (при недоступности машинного кода — эталон Python)."""
    return Attn(rows, cfg, priors)
