# -*- coding: utf-8 -*-
"""Мотор-сеть: предсказание следующего токена машинным кодом (этап 494).

Кирпичик: вход — число строк словаря (слова + класс «редкое»), MotorConfig,
частоты слов (для старта); выход — объект Motor; функция — по последним
ctx токенам давать вероятности всех слов и учиться на каждом токене.

Устройство (все числа — array('f'), машинный код считает 4 числа сразу):
- E — вложения слов (rows × dc). Вход — КОНКАТЕНАЦИЯ вложений последних ctx
  токенов, каждое на своём месте: x = [E[t_1]; E[t_2]; …; E[t_ctx]; 1; 0; 0; 0].
  Так слой смешивания читает каждую позицию отдельно (сумма вложений этого
  не умеет — сигнал предыдущего слова тонул в остальных; замер этапа 494);
- W — плотный слой смешивания (h × (ctx·dc + 4)): pre = W·x, hdn = max(0, pre);
  здесь соединяются признаки («слово на этом месте И слово на том»);
- U — выход (rows × (h + 4 + ctx·dc + 4)): логит слова = U[слово]·[hdn; x] —
  скрытый слой и ПРЯМАЯ связь вход → выход (Бенджио, 2003): прямая часть
  выучивает «предыдущее слово → следующее» без узкого места скрытого слоя.
  Последний настоящий столбец U — смещение, при рождении равен логарифму
  частоты слова: модель стартует «угадыванием по частоте» и учит отклонения.

Обучение: softmax, обратное распространение, шаг АДАМА по каждому весу
(моменты m и v лежат в том же массиве сразу после весов). Два режима:
- negs > 0 — БЫСТРЫЙ: цель и negs соперников из таблицы частот, сумма по
  словарю оценивается с поправкой на выбор (важности 1/q). Оценка по выборке
  слепа к словам, которые редко выпадают: без якоря на 300 тыс. токенов
  модель расходилась (замер этапа 494). Поэтому каждый exact_every-й шаг —
  ТОЧНЫЙ: полный словарь вперёд, назад — строки с вероятностью не ниже keep;
- negs = 0 — всегда точный.
Мерка — потеря по ПОЛНОМУ словарю (loss_full).

Если Мотор недоступен, тот же класс работает на эталоне Python (ref.Ref) —
медленно, но верно: сборка только через build().
"""
from __future__ import annotations

import math
import random
from array import array
from typing import NamedTuple

from . import ref
from .ref import zeros


class MotorConfig(NamedTuple):
    """Размеры и правила Мотор-сети."""

    dc: int = 32           # ширина вложения одного слова
    ctx: int = 8           # сколько последних токенов видит модель
    h: int = 256           # ширина слоя смешивания
    lr: float = 0.002      # шаг Адама
    negs: int = 128        # соперников цели в быстром режиме (0 — точный режим)
    eps: float = 1e-8      # малая добавка Адама
    exact_every: int = 16  # в быстром режиме каждый n-й шаг — точный (полный словарь): якорь против смещения оценки
    keep: float = 1e-3      # в точном шаге назад идут строки с вероятностью не ниже этой
    table: int = 1 << 16   # размер таблицы выбора соперников
    batch: int = 64        # токенов за шаг сна
    every: int = 1         # шагов сна между шагами Мотора
    uscale: float = 0.02   # разброс выходных строк при рождении
    escale: float = 0.5    # разброс вложений при рождении


MOTOR_TINY = MotorConfig(dc=8, ctx=4, h=32, lr=0.002, negs=16, table=1 << 10, batch=16)
PAD = 4                   # нулевая набивка строк до кратности 4


class Motor:
    """Сеть предсказания следующего токена. rows — число строк (последняя — класс «редкое»)."""

    def __init__(self, rows: int, cfg: MotorConfig = MotorConfig(),
                 priors: list[float] | None = None, seed: int = 0) -> None:
        rows = (rows + 3) & ~3        # добавочные строки — пустышки (смещение −1e30): длина кратна 4
        self.rows, self.cfg = rows, cfg
        dc, h, c = cfg.dc, cfg.h, cfg.ctx
        self.dx, self.hx = c * dc + PAD, h + PAD
        self.uw = self.hx + self.dx        # ширина строки выхода: [скрытый слой | вход] — прямая связь вход → выход
        rng = random.Random(seed)
        self.E = _random(rows * dc, rng, cfg.escale * (3.0 / c) ** 0.5)
        self.W = _random(h * self.dx, rng, (6.0 / self.dx) ** 0.5)
        self.U = _random(rows * self.uw, rng, cfg.uscale * 3 ** 0.5)   # малый разброс: скрытому слою есть куда течь градиенту
        for i in range(rows):
            self.U[i * self.uw + h] = -1e30
        self.set_priors(priors or [])
        self.t = 0
        self._table = array("q", bytes(8 * cfg.table))
        self._logq = array("f", [-math.log(rows)] * rows)   # логарифм вероятности выбора соперника
        self._one = array("f", [1.0])
        self._i1 = array("q", [0])
        self._ident = array("q", range(rows))
        self._zero_x = zeros(self.dx)
        self._zero_h = zeros(self.uw)
        self._zero_w = zeros(h * self.dx)
        self.x = zeros(self.dx)
        self.pre = zeros(h)
        self.hdn = zeros(self.hx)
        self.h2 = zeros(self.uw)             # вход выхода: [hdn; x]
        self.g2 = zeros(self.uw)             # градиент по входу выхода
        self.gx = zeros(self.dx)
        self.gh = zeros(self.hx)
        self.gw = zeros(h * self.dx)
        self.logits = zeros(rows)
        self.prob = zeros(rows)
        self.k, self.errors = ref.build()
        k = self.k
        self._matvec = k.matvec(self.dx)
        self._rmatvec = k.rmatvec(self.dx)
        self._rank1 = k.rank1(self.dx)
        self._gput = k.gather_put(dc)
        self._gmv = k.gather_matvec(self.uw)
        self._rmg = k.rmatvec_gather(self.uw)
        self._addv = k.addv()
        n_w, n_u, n_e = h * self.dx, rows * self.uw, rows * dc
        self._adam_w = k.adam_dense(4 * n_w, 8 * n_w)
        self._adam_u = k.adam_rank1(self.uw, 4 * n_u, 8 * n_u)
        self._adam_e = k.adam_rank1(dc, 4 * n_e, 8 * n_e)
        self._expsum, self._maxv, self._mulv = k.expsum(), k.maxv(), k.mulv()
        self._relu, self._relu_mask = k.relu(), k.relu_mask()

    # ---- рождение ----
    def set_priors(self, priors: list[float]) -> None:
        """Смещения выхода = логарифмы частот (старт — угадывание по частоте)."""
        h = self.cfg.h
        for i in range(min(len(priors), self.rows - 3)):
            self.U[i * self.uw + h] = priors[i]

    def set_counts(self, counts: list[int]) -> None:
        """Таблица соперников и вероятности выбора: слово выбирается пропорционально
        частоте^0,75. Поправка на выбор (важности 1/q) делает оценку суммы по всему
        словарю несмещённой — без неё модель недооценивала частые слова и по полному
        словарю была хуже собственной точки старта (замер этапа 494)."""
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

    # ---- вперёд ----
    def forward(self, ctx: array) -> None:
        """Заполнить x, pre, hdn по последним ctx токенам (array('q') длиной ctx)."""
        self.x[:] = self._zero_x
        self.x[self.dx - PAD] = 1.0
        self._gput(self.x, self.E, ctx, self.cfg.ctx)
        self._matvec(self.W, self.x, self.pre, self.cfg.h)
        self.hdn[:] = self._zero_h
        self._relu(self.pre, self.hdn, self.cfg.h)
        self.hdn[self.cfg.h] = 1.0
        self.h2[:self.hx] = self.hdn            # прямой путь: вход идёт на выход и минуя скрытый слой
        self.h2[self.hx:] = self.x

    def logits_full(self, ctx: array) -> array:
        """Логиты всех строк (после forward)."""
        self._gmv(self.U, self._ident, self.h2, self.logits, self.rows)
        return self.logits

    def _softmax(self, src: array, dst: array, n: int) -> float:
        """Вероятности в dst; возврат — log суммы exp (с максимумом)."""
        mx = self._maxv(src, n)
        z = self._expsum(src, dst, n, mx)
        self._mulv(dst, n, 1.0 / z)
        return mx + math.log(z)

    def loss_full(self, ctx: array, target: int) -> float:
        """Потеря по ПОЛНОМУ словарю: −log p(целевой токен)."""
        self.forward(ctx)
        lg = self.logits_full(ctx)
        lt = lg[min(target, self.rows - 4)]
        mx = self._maxv(lg, self.rows)
        z = self._expsum(lg, self.prob, self.rows, mx)
        return mx + math.log(z) - lt

    def probs(self, ctx: array, ids) -> list[float]:
        """Вероятности слов ids по полному словарю (без учёбы)."""
        self.forward(ctx)
        lg = self.logits_full(ctx)
        mx = self._maxv(lg, self.rows)
        z = self._expsum(lg, self.prob, self.rows, mx)
        return [math.exp(lg[min(i, self.rows - 4)] - mx) / z for i in ids]

    def top(self, ctx: array, n: int) -> list[tuple[int, float]]:
        """n самых вероятных слов: (номер, вероятность)."""
        self.forward(ctx)
        lg = self.logits_full(ctx)
        mx = self._maxv(lg, self.rows)
        z = self._expsum(lg, self.prob, self.rows, mx)
        best = sorted(range(self.rows - 3), key=lg.__getitem__, reverse=True)[:n]
        return [(i, math.exp(lg[i] - mx) / z) for i in best]

    # ---- учёба ----
    def _alpha(self) -> tuple[float, float]:
        """Шаг и малая добавка Адама с поправкой на номер шага."""
        self.t += 1
        c2 = math.sqrt(1.0 - 0.999 ** self.t)
        return self.cfg.lr * c2 / (1.0 - 0.9 ** self.t), self.cfg.eps * c2

    def _corrected(self, lc: array, cands: array) -> tuple[float, array]:
        """Оценка полного softmax по выборке: веса exp(логит − log q). Возврат —
        (потеря, доли p с суммой 1)."""
        lq = self._logq
        best = max(lc[i] - lq[cands[i]] for i in range(len(cands)))
        p = array("f", [math.exp(lc[i] - lq[cands[i]] - best) for i in range(len(cands))])
        z = math.fsum(p)
        p = array("f", [v / z for v in p])     # этап 495: масштаб в Python — mulv считает по 4 числа, а соперников 1 + negs (последний оставался без масштаба)
        return best + math.log(z) - lc[0], p

    def step(self, ctx: array, target: int) -> float:
        """Один шаг учёбы: вернуть потеря на цели (в быстром режиме — оценка)."""
        h = self.cfg.h
        self.forward(ctx)
        tgt = min(target, self.rows - 4)
        alpha, eps = self._alpha()
        exact = not self.cfg.negs or (self.cfg.exact_every and self.t % self.cfg.exact_every == 0)
        if exact:
            lg = self.logits_full(ctx)
            loss = self._softmax(lg, self.prob, self.rows) - lg[tgt]
            prob, keep = self.prob, self.cfg.keep
            cands = array("q", [tgt] + [i for i in range(self.rows - 3) if prob[i] >= keep and i != tgt])
            p = array("f", [prob[i] for i in cands])
        else:
            table, n = self._table, len(self._table)
            pick = random.random
            cands = array("q", [tgt] + [table[int(pick() * n)] for _ in range(self.cfg.negs)])
            lc = zeros(len(cands))
            self._gmv(self.U, cands, self.h2, lc, len(cands))
            loss, p = self._corrected(lc, cands)
        nc = len(cands)
        p[0] -= 1.0
        self.g2[:] = self._zero_h
        self._rmg(self.U, cands, p, self.g2, nc)       # градиент по [hdn; x]
        self.gh[:] = self.g2[:self.hx]                   # часть через скрытый слой
        self._relu_mask(self.gh, self.pre, h)
        self.gw[:] = self._zero_w
        self._rank1(self.gw, self.gh, self.x, h)
        self.gx[:] = self._zero_x
        self._rmatvec(self.W, self.gh, self.gx, h)
        self._addv(self.gx, self.g2[self.hx:], self.dx)   # + прямая часть
        self._adam_u(self.U, cands, p, self.h2, nc, alpha, eps)
        self._adam_w(self.W, self.gw, h * self.dx, alpha, eps)
        for k in range(self.cfg.ctx):     # этап 495: градиент вложения — СВОЙ каждой позиции (прежде все получали gx[:dc] первой)
            self._i1[0] = ctx[k]
            self._adam_e(self.E, self._i1, self._one, self.gx[k * self.cfg.dc:(k + 1) * self.cfg.dc], 1, alpha, eps)
        return loss

    def state(self) -> dict:
        """Слово о себе (для «статуса»)."""
        return {"шагов": self.t, "строк": self.rows, "мотор": "эталон Python" if self.errors else "машинный код"}


_RANDOM: dict = {}     # случайные веса по (размер, амплитуда): считаются один раз, дальше — копия памятью


def _random(n: int, rng: random.Random, amp: float) -> array:
    """Веса ±amp и нулевые моменты Адама (m, v) одним массивом. Случайные байты —
    одной C-операцией (randbytes); блок одного размера рождается один раз за процесс
    и копируется памятью: рождение Мотора — миллисекунды (команда «статус» создаёт
    53 состояния — фаззинг проверяет реплику за 5 с)."""
    key = (n, amp)
    if key not in _RANDOM:
        ints = array("h")
        ints.frombytes(rng.randbytes(2 * n))
        _RANDOM[key] = array("f", [v * (amp / 32768.0) for v in ints])
    a = _RANDOM[key][:]                  # срез — копия памятью (array("f", …) копировал бы поэлементно)
    a.frombytes(bytes(8 * n))            # нули моментов — копией памяти (extend шёл бы поэлементно)
    return a


def build(rows: int, cfg: MotorConfig = MotorConfig(), priors: list[float] | None = None) -> Motor:
    """Собрать Мотор-сеть (при недоступности машинного кода — эталон Python)."""
    return Motor(rows, cfg, priors)
