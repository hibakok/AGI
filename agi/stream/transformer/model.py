# -*- coding: utf-8 -*-
"""ГЛУБОКИЙ ПОТОК: веса, прямой ход и потеря (этап 498).

Кирпичик: вход — число строк словаря (слова + класс «редкое»), TowerConfig,
частоты слов (для старта); выход — объект Tower; функция — по окну из
T + 1 ≤ ctx + 1 токенов (последний токен — только цель: позиция t с входом
ids[t] предсказывает ids[t + 1]) давать потерю предсказания СЛЕДУЮЩЕГО токена
для всех T позиций окна сразу (loss) и учиться на окне одним шагом (step — в
backward.py).

Этап 499: цель сдвинута на один токен. Прежде целью позиции t была ids[t] —
модель видела вложение токена в остаточном токе и выучивала КОПИРОВАНИЕ
текущего токена (на случайных токенах потеря падала до 0,01 вместо ln V).

Устройство (все числа — array('f'); машинный код считает 4 числа сразу):
- E — вложения слов (rows × d), P — обучаемые вложения позиций (ctx × d):
  вход позиции t: x_t = E[слово_t] + P[t];
- L блоков, каждый (pre-norm, с остаточной связью; активации каждого блока
  хранятся своими — обратный ход читает их в обратном порядке):
    x += Wo · Attn(RMSNorm(x)·G1);     x += W2 · relu(W1 · RMSNorm(x)·G2);
  внимание: голов H (dh = d / H), запрос q = Wq·норма, ключ и значение
  (k; v) = Wkv·норма — сразу для всех позиций окна блочными ядрами; score_j =
  q·k_j / sqrt(dh) − slope_головы·(расстояние до j) — затухание ALiBi по
  расстоянию (позиционных параметров в внимания нет, окно любой длины);
  p = softmax; выход головы = Σ_j p_j·v_j; слитые ядра окна (attnk) считают
  это одним вызовом на запрос;
- финальная норма и выход на весь словарь: логит слова = U[слово]·[норма; 1]
  (последний столбец U — смещение; при рождении равен логарифму частоты
  слова: модель стартует «угадыванием по частоте» и учит отклонения). Связанные
  веса (выход = вложения E) пробованы этапом 499 и ОТКЛОНЕНЫ по замеру: без
  отдельного масштаба выхода старт перекошен (20 тыс. токенов — 4,3 базы);
- потеря — softmax по ПОЛНОМУ словарю (без выборки соперников): логиты всех
  позиций и так считаются, поэтому точный softmax здесь почти бесплатен вперёд.

Один шаг = одно окно из T токенов: все позиции учатся сразу (блочные ядра
применяют матрицу к T строкам одним вызовом — веса читаются из памяти один раз).
"""
from __future__ import annotations

import math
import random
from array import array

from ..motor import attnk, ref
from ..motor.attnref import slopes_of
from ..motor.net import _random
from ..motor.ref import zeros
from .backward import TowerBackward
from .config import TowerConfig
from .decode import TowerDecode
from .moe import TowerMoE
from .view import PADROW, View


_SCALE: dict = {}     # измеренный множитель градиентов запроса/ключей ядра окна — по (d, heads), один раз за процесс


def probe_scale(attn, k, d: int, heads: int, scale: float, s: array) -> float:
    """Во сколько раз умножить dq и dk после attn.bwd. Ядро окна этапа 495 не умножает ds на
    масштаб 1/sqrt(dh) (найдено конечными разностями, сессия 288): множитель равен scale; если
    ядро исправят — проба даст 1.0 и поправка в backward.py отключится сама."""
    if (d, heads) in _SCALE:
        return _SCALE[(d, heads)]
    rng = random.Random(498)
    T, kv0 = 4, PADROW * 2 * d
    kvc = array("f", [rng.uniform(-1.0, 1.0) for _ in range((T + PADROW) * 2 * d)])
    q = array("f", [rng.uniform(-1.0, 1.0) for _ in range(d)])
    c = array("f", [rng.uniform(-1.0, 1.0) for _ in range(d)])
    pw = zeros(heads * T)

    def out() -> float:
        o = zeros(d)
        attn.fwd(View(kvc, kv0), q, pw, o, s, T, 0)
        return sum(c[i] * o[i] for i in range(d))

    attn.fwd(View(kvc, kv0), q, pw, zeros(d), s, T, 0)
    dq, dkv = zeros(d), zeros((T + PADROW) * 2 * d)
    attn.bwd(View(kvc, kv0), pw, c, q, dq, View(dkv, kv0), s, T, 0)
    base, h = out(), 1e-3
    ratios = [0.0, 0.0]
    for i in (0, d // 2):
        old = q[i]
        q[i] = old + h
        lp = out()
        q[i] = old - h
        lm = out()
        q[i] = old
        ratios[0] += (lp - lm) / (2 * h)
        ratios[1] += dq[i]
    factor = ratios[0] / ratios[1] if abs(ratios[1]) > 1e-9 else 1.0
    if abs(factor - 1.0) > 0.02 and abs(factor - scale) > 0.02 * scale:
        raise ValueError("ядро окна: градиент запроса отличается от конечной разности в %.3f раз" % factor)
    _SCALE[(d, heads)] = factor
    return factor


class Tower(TowerDecode, TowerBackward, TowerMoE):   # этап 511: позиция поверх кэша ключей — примесь decode; 557: смесь экспертов
    """Глубокий Поток: предсказание следующего токена стеком блоков. rows — строк словаря (последние 4 — набивка)."""

    def __init__(self, rows: int, cfg: TowerConfig = TowerConfig(),
                 priors: list[float] | None = None, seed: int = 0) -> None:
        d, dff, H, L, T = cfg.d, cfg.dff, cfg.heads, cfg.layers, cfg.ctx
        if d % H or (d // H) % 4 or d % 4 or dff % 4 or T < 1:
            raise ValueError("d кратно heads и 4, d/heads кратно 4, dff кратно 4, ctx ≥ 1")
        if cfg.experts < 1 or (cfg.experts > 1 and cfg.topk != 2):
            raise ValueError("experts ≥ 1; смесь экспертов (experts > 1) поддерживает только topk = 2")
        rows = (rows + 3) & ~3
        self.rows, self.cfg = rows, cfg
        self.live = rows - 4                    # настоящие строки словаря (остальные — набивка, никогда не выигрывают)
        self.dh, self.scale = d // H, 1.0 / math.sqrt(d // H)
        rng = random.Random(seed)
        w, res = cfg.wscale, 1.0 / math.sqrt(2 * L)
        p: dict = {}
        self.p = p
        p["E"] = _random(rows * d, rng, cfg.escale)
        p["P"] = _random(T * d, rng, cfg.escale)
        p["U"] = _random(rows * (d + 4), rng, cfg.uscale * 3 ** 0.5)
        for r in range(rows - 4, rows):
            p["U"][r * (d + 4) + d] = -1e30                  # строки-набивка никогда не выигрывают
        for l in range(L):
            p[f"{l}.Wq"], p[f"{l}.Wkv"] = _random(d * d, rng, w), _random(2 * d * d, rng, w)
            p[f"{l}.Wo"] = _random(d * d, rng, w * res)
            K = cfg.experts                                   # этап 557: K экспертов подряд (K = 1 — плотный слой)
            p[f"{l}.W1"], p[f"{l}.W2"] = _random(K * dff * d, rng, w), _random(K * d * dff, rng, w * res)
            if K > 1:
                p[f"{l}.Wr"] = _random(K * d, rng, w)         # маршрутизатор слоя
            p[f"{l}.G1"] = array("f", [1.0] * d) + zeros(2 * d)
            p[f"{l}.G2"] = array("f", [1.0] * d) + zeros(2 * d)
        p["Gf"] = array("f", [1.0] * d) + zeros(2 * d)
        self.g = {name: zeros(len(v) // 3) for name, v in p.items()}      # градиенты (плотные, без моментов)
        self.set_priors(priors or [])
        self.t, self.T, self.last_loss = 0, 0, 0.0
        self.ids = array("q")
        self._kernels()
        self._buffers()

    # ---- рождение ----
    def set_priors(self, priors: list[float]) -> None:
        """Смещения выхода = логарифмы частот (старт — угадывание по частоте)."""
        d = self.cfg.d
        for i in range(min(len(priors), self.live)):
            self.p["U"][i * (d + 4) + d] = priors[i]

    def _kernels(self) -> None:
        cfg, d, dff, rows = self.cfg, self.cfg.d, self.cfg.dff, self.rows
        self.k, self.errors = ref.build()
        k = self.k
        self._gput = k.gather_put(d)
        self._mv_d, self._mv_f, self._mv_u = k.block_matvec(d), k.block_matvec(dff), k.block_matvec(d + 4)
        self._rmv_d, self._rmv_f, self._rmv_u = k.block_rmatvec(d), k.block_rmatvec(dff), k.block_rmatvec(d + 4)
        self._rk_d, self._rk_f, self._rk_u = k.block_rank1(d), k.block_rank1(dff), k.block_rank1(d + 4)
        self._norm, self._norm_f = k.rmsnorm(d, d, d), k.rmsnorm(d, d, d + 4)
        self._nbwd, self._nbwd_f = k.rmsnorm_bwd(d, d, d), k.rmsnorm_bwd(d, d, d + 4)
        self._attn = attnk.build(k, d, cfg.heads, cfg.ctx + PADROW, self.scale, list(cfg.slopes) if cfg.slopes else slopes_of(cfg.heads),   # этап 512: у выросшей Башни наклоны повторены
                                 4 * rows * d, 8 * rows * d)
        self._expsum, self._maxv, self._mulv, self._addv = k.expsum(), k.maxv(), k.mulv(), k.addv()
        self._relu, self._relu_mask = k.relu(), k.relu_mask()
        self._adam_e = k.adam_rows(d, 4 * rows * d, 8 * rows * d)   # этап 508: каждой позиции — свой градиент (прежде — градиент первой)
        self.wscale_attn = probe_scale(self._attn, k, d, cfg.heads, self.scale, zeros(cfg.ctx + PADROW + 8))
        self._adam = {name: k.adam_dense(4 * n, 8 * n) for name, n in ((nm, len(v) // 3) for nm, v in self.p.items())
                      if name != "E"}

    def _buffers(self) -> None:
        """Буферы на окно целиком (ctx позиций). Активации блока — СВОИ на каждый слой: обратному ходу
        нужны входы всех норм, ключи, запросы, выходы внимания и веса внимания каждого слоя."""
        cfg, d, dff, H, rows = self.cfg, self.cfg.d, self.cfg.dff, self.cfg.heads, self.rows
        T, L, n = cfg.ctx, cfg.layers, cfg.ctx * d
        self.X, self.dX, self.dR, self.dE, self.dXN, self.dXN2 = (zeros(n) for _ in range(6))
        self.XN, self.XN2, self.Q, self.OUT = ([zeros(n) for _ in range(L)] for _ in range(4))
        self.dQ, self.dOUT = zeros(n), zeros(n)
        self.KVC = [zeros((T + PADROW) * 2 * d) for _ in range(L)]
        self.dKVC = zeros((T + PADROW) * 2 * d)
        self.F, self.Fr, self.dF = zeros(T * dff), [zeros(T * dff) for _ in range(L)], zeros(T * dff)
        self.PW = [zeros(T * H * (T + PADROW)) for _ in range(L)]   # веса внимания: [запрос][голова][позиция окна]
        self.S = zeros(cfg.ctx + PADROW + 8)                        # черновик ядер окна
        self.res1, self.res2, self.resf = [zeros(n) for _ in range(L)], [zeros(n) for _ in range(L)], zeros(n)
        self.XF, self.dXF = zeros(T * (d + 4)), zeros(T * (d + 4))
        for t in range(T):
            self.XF[t * (d + 4) + d] = 1.0                         # хвост-единица: столбец смещения выхода
        self.L, self.PROB, self.pos_loss = zeros(T * rows), zeros(T * rows), zeros(T)
        self.ones, self.zerod = array("f", [1.0] * T), zeros(d)
        self._views()                                     # виды ядра внимания для каждой позиции — один раз
        if cfg.experts > 1:
            self._moe_init()                              # этап 557: буферы и операции смеси экспертов

    def _views(self) -> None:
        """Виды (адреса со сдвигом) для ядра внимания каждой позиции окна — прямого и обратного хода.
        Буферы не меняются, поэтому адреса считаются один раз, а не в 2048 вызовах на шаг."""
        d, H, T, pw = self.cfg.d, self.cfg.heads, self.cfg.ctx, self.cfg.ctx + PADROW
        self.vf, self.vb = [], []
        for l in range(self.cfg.layers):
            KVC, Q, OUT, PW = self.KVC[l], self.Q[l], self.OUT[l], self.PW[l]
            self.vf.append([(View(KVC, (PADROW - self._window(t)) * 2 * d), View(Q, t * d), View(PW, t * H * pw),
                             View(OUT, t * d), t + 1 + self._window(t), self._window(t)) for t in range(T)])
            self.vb.append([(View(KVC, (PADROW - self._window(t)) * 2 * d), View(PW, t * H * pw), View(self.dOUT, t * d),
                             View(Q, t * d), View(self.dQ, t * d), View(self.dKVC, (PADROW - self._window(t)) * 2 * d),
                             t + 1 + self._window(t), self._window(t)) for t in range(T)])

    # ---- вперёд ----
    def _window(self, t: int) -> int:
        """Пустые строки перед окном запроса t (окно t+1 строк дополняется до кратности 4)."""
        return -(t + 1) % 4

    def _forward_core(self, ids: array) -> None:
        """Заполнить L (логиты всех позиций) по окну ids длиной 1…cfg.ctx."""
        cfg, d, dff, H, T = self.cfg, self.cfg.d, self.cfg.dff, self.cfg.heads, len(ids)
        p, X = self.p, self.X
        kv0, pw = PADROW * 2 * d, cfg.ctx + PADROW
        if cfg.experts > 1:
            self.aux = 0.0
        self._gput(X, p["E"], ids, T)
        self._addv(X, p["P"], T * d)
        for l in range(cfg.layers):
            XN, XN2, Q, OUT, KVC, PW, Fr = (self.XN[l], self.XN2[l], self.Q[l], self.OUT[l], self.KVC[l], self.PW[l], self.Fr[l])
            self._norm(X, XN, p[f"{l}.G1"], T, cfg.norm_eps)
            self.res1[l][:T * d] = X[:T * d]
            self._mv_d(p[f"{l}.Wq"], XN, Q, d, T)
            self._mv_d(p[f"{l}.Wkv"], XN, View(KVC, kv0), 2 * d, T)
            for t in range(T):
                kv, q, pwv, out, n, npad = self.vf[l][t]
                self._attn.fwd(kv, q, pwv, out, self.S, n, npad)
            self._mv_d(p[f"{l}.Wo"], OUT, self.dX, d, T)
            self._addv(X, self.dX, T * d)
            self._norm(X, XN2, p[f"{l}.G2"], T, cfg.norm_eps)
            self.res2[l][:T * d] = X[:T * d]
            if cfg.experts > 1:                           # этап 557: разреженный слой — moe.py
                self._moe_forward(l, T)
            else:
                self._mv_d(p[f"{l}.W1"], XN2, self.F, dff, T)
                self._relu(self.F, Fr, T * dff)
                self._mv_f(p[f"{l}.W2"], Fr, self.dX, d, T)
                self._addv(X, self.dX, T * d)
        self._norm_f(X, self.XF, p["Gf"], T, cfg.norm_eps)
        self.resf[:T * d] = X[:T * d]
        self._mv_u(p["U"], self.XF, self.L, self.rows, T)

    def _softmax_row(self, t: int) -> float:
        """PROB[t] = softmax логитов строки t (по настоящим строкам словаря); возврат — log сумма exp."""
        b = self._maxv(View(self.L, t * self.rows), self.live)
        z = self._expsum(View(self.L, t * self.rows), View(self.PROB, t * self.rows), self.live, b)
        self._mulv(View(self.PROB, t * self.rows), self.live, 1.0 / z)
        return b + math.log(z)

    def loss(self, ids: array) -> float:
        """Потеря окна (среднее −log p следующего токена по всем позициям) — без учёбы.
        ids — от 2 до cfg.ctx + 1 токенов: вход позиции t — ids[t], цель — ids[t + 1];
        последний токен служит только целью. Побочно: pos_loss[t] — потеря позиции t; PROB — вероятности с вычетом цели (готовые к обратному ходу)."""
        if not 2 <= len(ids) <= self.cfg.ctx + 1:
            raise ValueError("окно: 2…cfg.ctx + 1 токенов (последний — только цель)")
        inp = ids[:-1]                                   # входы позиций; цель позиции t — ids[t + 1] (этап 499)
        T = len(inp)
        self._forward_core(inp)
        self.ids, self.T = inp, T
        tot = 0.0
        for t in range(T):
            lse = self._softmax_row(t)
            tgt = min(ids[t + 1], self.live - 1)
            lt = self.L[t * self.rows + tgt]
            self.pos_loss[t] = lse - lt
            tot += lse - lt
            self.PROB[t * self.rows + tgt] -= 1.0
        self.last_loss = tot / T
        return self.last_loss

    def probs_last(self, ids: array) -> list[float]:
        """Вероятности всех настоящих строк словаря для следующего токена после окна ids (без учёбы)."""
        if not 1 <= len(ids) <= self.cfg.ctx:
            raise ValueError("окно: 1…cfg.ctx токенов")
        self._forward_core(ids)
        self._softmax_row(len(ids) - 1)
        b = (len(ids) - 1) * self.rows
        return list(self.PROB[b:b + self.live])

    def state(self) -> dict:
        """Слово о себе (для «статуса»)."""
        return {"шагов": self.t, "строк": self.rows, "слоёв": self.cfg.layers, "d": self.cfg.d,
                "экспертов": self.cfg.experts,
                "мотор": "эталон Python" if self.errors else "машинный код"}
