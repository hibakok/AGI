# -*- coding: utf-8 -*-
"""Слой Потока-Б: внимание с отбором top-k и FFN на двоичных матрицах.

Остаточный поток x — вещественный (нормы с усилителями, остатки). Всё
внутри слоя — знаки: вход слоя знаком подаётся на Q, K, V и на первый
слой FFN; оценки внимания — подсчёт совпадений битов; softmax выбирает
k лучших позиций; выход внимания — большинство их значений (голосами
по байтам); FFN — знак(W1·y), затем точный W2·z. Обратный ход —
прямолинейная оценка (STE): знак пропускает градиент как тождество;
градиент знакового вектора считается подсчётом битов; накопления к
ключам и значениям прежних позиций — счётчики голосов «за»/«против».

Кирпичики: mean_abs (средний модуль — масштаб знакового приближения),
BitBlock.params (вещественные мелкие параметры для Адама),
BitBlock.new_cache (пустой кэш K/V), BitBlock.forward (x, кэш -> x2,
состояние), BitBlock.backward (состояние, dOut, кэш, голоса K/V, t ->
dx), BitBlock.collect (запомнить пару матрицы), BitBlock.vote (голоса
по собранной партии), BitBlock.collect_clear (сброс).
"""
from __future__ import annotations

from heapq import nlargest
from typing import List, Tuple

from . import bitvec as bv
from .bitmat import BitMat
from .grads import Param
from .linalg import rmsnorm, rmsnorm_back, rmsnorm_gain, softmax

Saved = dict
Cache = list          # [биты ключей по головам, биты значений, байты значений]
_SWAP = str.maketrans("01", "10")


def mean_abs(values: List[float]) -> float:
    """Средний модуль — масштаб знакового приближения градиента."""
    return sum(map(abs, values)) / max(1, len(values))


class BitBlock:
    """Слой: нормы с усилителями, четыре проекции внимания, FFN."""

    def __init__(self, d: int, dff: int, heads: int, topk: int, rng,
                 lr: float = 0.02, wd: float = 0.01) -> None:
        self.d = d
        self.heads = heads
        self.hd = d // heads
        self.topk = topk
        self.hmask = (1 << self.hd) - 1
        self.hwmask = bv.ones(self.hd) * 255
        self.wq = BitMat(d, d, rng, lr, wd)
        self.wk = BitMat(d, d, rng, lr, wd)
        self.wv = BitMat(d, d, rng, lr, wd)
        self.wo = BitMat(d, d, rng, lr, wd)
        self.w1 = BitMat(d, dff, rng, lr, wd)
        self.w2 = BitMat(dff, d, rng, lr, wd)
        self.mats = (self.wq, self.wk, self.wv, self.wo, self.w1, self.w2)
        self.tau = Param(1, heads, 0.0, rng, fill=1.0 / self.hd)
        self.s_attn = Param(1, 1, 0.0, rng, fill=1.0)
        self.s_ffn = Param(1, 1, 0.0, rng, fill=1.0)
        self.g1 = Param(1, d, 0.0, rng, fill=1.0)
        self.g2 = Param(1, d, 0.0, rng, fill=1.0)
        self.collect_clear()

    def params(self) -> List[Param]:
        """Вещественные параметры слоя для оптимизатора."""
        return [self.tau, self.s_attn, self.s_ffn, self.g1, self.g2]

    def new_cache(self) -> Cache:
        """Пустой кэш: по голове — ключи (биты), значения (биты, байты)."""
        return [[[] for _ in range(self.heads)] for _ in range(3)]

    def collect_clear(self) -> None:
        """Сбросить собранные тексты входов и градиентов матриц."""
        self.feed = [[] for _ in self.mats]

    def collect(self, mat: int, x_text: str, dy_text: str) -> None:
        """Запомнить пару «вход, градиент» матрицы для голосования на шаге."""
        self.feed[mat].append((x_text, dy_text))

    def vote(self) -> None:
        """Голоса градиента всех матриц слоя по собранной партии."""
        for mat, pairs in zip(self.mats, self.feed):
            if pairs:
                mat.vote([p[0] for p in pairs], [p[1] for p in pairs])
        self.collect_clear()

    def forward(self, x: List[float], cache: Cache) -> Tuple[List[float], Saved]:
        """Вперёд одну позицию: кэш K/V растёт, x2 — выход слоя."""
        k_bits, v_bits, v_wide = cache
        heads, hd, mask = self.heads, self.hd, self.hmask
        xn = rmsnorm(x, self.g1.w[0])
        xt = bv.text_of(xn)
        qb = bv.bits_of(self.wq.forward_sign(xt))
        kb = bv.bits_of(self.wk.forward_sign(xt))
        vt = self.wv.forward_sign(xt)
        vb = bv.bits_of(vt)
        vw = bv.wide_of(vt)
        for h in range(heads):
            k_bits[h].append((kb >> (h * hd)) & mask)
            v_bits[h].append((vb >> (h * hd)) & mask)
            v_wide[h].append((vw >> (8 * h * hd)) & self.hwmask)
        tau = self.tau.w[0]
        alphas: List[List[float]] = []
        tops: List[List[int]] = []
        out = 0
        for h in range(heads):
            qh = (qb >> (h * hd)) & mask
            scores = [(hd - 2 * (qh ^ k).bit_count()) * tau[h]
                      for k in k_bits[h]]
            alpha = softmax(scores)
            top = nlargest(min(self.topk, len(scores)), range(len(scores)),
                           key=alpha.__getitem__)
            votes = 0
            for s in top:
                votes += v_wide[h][s]
            out |= bv.majority(votes, len(top) // 2 + 1, hd) << (8 * h * hd)
            alphas.append(alpha)
            tops.append(top)
        out_text = bv.text_of_wide(out, self.d)
        attn = self.wo.forward_counts(bv.bits_of(out_text))
        sa = self.s_attn.w[0][0] / self.d
        x1 = [a + sa * c for a, c in zip(x, attn)]
        yn = rmsnorm(x1, self.g2.w[0])
        yt = bv.text_of(yn)
        zt = self.w1.forward_sign(yt)
        ffn = self.w2.forward_counts(bv.bits_of(zt))
        sf = self.s_ffn.w[0][0] / self.w1.n_out
        x2 = [a + sf * c for a, c in zip(x1, ffn)]
        return x2, {"x": x, "xn": xn, "xt": xt, "qb": qb, "alphas": alphas,
                    "tops": tops, "out": out_text, "attn": attn, "x1": x1,
                    "yn": yn, "yt": yt, "zt": zt, "ffn": ffn}

    def backward(self, saved: Saved, d_out: List[float], cache: Cache,
                 dk_vote: List[list], dv_vote: List[list], t: int) -> List[float]:
        """Назад одну позицию: возвращает градиент по входу x.

        dk_vote[s], dv_vote[s] — по голове счётчики голосов «за»/«против»
        для позиции s (их заполняют токены t ≥ s); позиция s завершается,
        когда обратный ход доходит до неё.
        """
        heads, hd, mask = self.heads, self.hd, self.hmask
        k_bits, v_bits, _ = cache
        dff = self.w1.n_out
        sf = self.s_ffn.w[0][0] / dff
        ffn = saved["ffn"]
        self.s_ffn.g[0][0] += sum(a * c for a, c in zip(d_out, ffn)) / dff
        dy = [a * sf for a in d_out]
        dyt = bv.text_of(dy)
        self.collect(5, saved["zt"], dyt)
        my = mean_abs(dy)
        dz = [my * c for c in self.w2.back_counts(bv.bits_of(dyt))]
        dzt = bv.text_of(dz)
        self.collect(4, saved["yt"], dzt)
        mz = mean_abs(dz)
        dyn = [mz * c for c in self.w1.back_counts(bv.bits_of(dzt))]
        x1, yn = saved["x1"], saved["yn"]
        self.g2.g[0] = [a + b for a, b in zip(self.g2.g[0], rmsnorm_gain(x1, dyn))]
        dx1 = rmsnorm_back(x1, self.g2.w[0], yn, dyn)
        attn = saved["attn"]
        sa = self.s_attn.w[0][0] / self.d
        self.s_attn.g[0][0] += sum(a * c for a, c in zip(dx1, attn)) / self.d
        da = [a * sa for a in dx1]
        dat = bv.text_of(da)
        self.collect(3, saved["out"], dat)
        ma = mean_abs(da)
        dout = [ma * c for c in self.wo.back_counts(bv.bits_of(dat))]
        dq_pos = [0] * heads
        dq_neg = [0] * heads
        total_de = 0.0
        count_de = 0
        dout_text = bv.text_of(dout)
        for h in range(heads):
            gt = dout_text[h * hd:(h + 1) * hd]
            gb = bv.bits_of(gt)
            gw = bv.wide_of(gt)
            gwn = self.hwmask ^ gw
            mg = mean_abs(dout[h * hd:(h + 1) * hd])
            top, alpha = saved["tops"][h], saved["alphas"][h]
            dal = [(hd - 2 * (gb ^ v_bits[h][s]).bit_count()) * mg for s in top]
            base = sum(alpha[s] * v for s, v in zip(top, dal))
            qt = bv.text_of_bits((saved["qb"] >> (h * hd)) & mask, hd)
            qw = bv.wide_of(qt)
            qwn = self.hwmask ^ qw
            for s, v in zip(top, dal):
                de = alpha[s] * (v - base)
                kt = bv.text_of_bits(k_bits[h][s], hd)
                kw = bv.wide_of(kt)
                kwn = self.hwmask ^ kw
                if de > 0.0:
                    dq_pos[h] += kw
                    dq_neg[h] += kwn
                    dk_vote[s][0][h] += qw
                    dk_vote[s][1][h] += qwn
                elif de < 0.0:
                    dq_pos[h] += kwn
                    dq_neg[h] += kw
                    dk_vote[s][0][h] += qwn
                    dk_vote[s][1][h] += qw
                else:
                    continue
                total_de += abs(de)
                count_de += 1
                dv_vote[s][0][h] += gw
                dv_vote[s][1][h] += gwn
        dkt = self._votes_text(dk_vote[t])
        dvt = self._votes_text(dv_vote[t])
        dqt = self._votes_text([dq_pos, dq_neg])
        xt = saved["xt"]
        self.collect(1, xt, dkt)
        self.collect(2, xt, dvt)
        self.collect(0, xt, dqt)
        scale = total_de / max(1, count_de)
        dqn = [scale * (a + b + c) for a, b, c in zip(
            self.wk.back_counts(bv.bits_of(dkt)),
            self.wv.back_counts(bv.bits_of(dvt)),
            self.wq.back_counts(bv.bits_of(dqt)))]
        dyn_total = [a + b for a, b in zip(dqn, dyn)]
        self.g1.g[0] = [a + b for a, b in zip(
            self.g1.g[0], rmsnorm_gain(saved["x"], dyn_total))]
        return [a + b for a, b in zip(
            dx1, rmsnorm_back(saved["x"], self.g1.w[0], saved["xn"], dyn_total))]

    def _votes_text(self, votes: List[list]) -> str:
        """Текст знаков решения по головам: '1', где голосов «за» больше."""
        text = ""
        for plus, minus in zip(votes[0], votes[1]):
            text += bv.text_of_wide(bv.over_half(plus, plus + minus, self.hd), self.hd)
        return text
