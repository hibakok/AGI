# -*- coding: utf-8 -*-
"""СЛОЙ «СМЕСЬ ЭКСПЕРТОВ» Башни: разреженная ёмкость при прежнем счёте (этап 557).

Зачем: плотная Башня дорожает линейно по весам — d512×8 (31 млн весов) в 13 раз
медленнее d128×4 (2,4 млн), и это приняли за потолок чистого Python. Но потолок
есть только у ПЛОТНОЙ сети: каждый её вес участвует в каждом умножении. Смесь
экспертов (Shazeer и др., 2017; Fedus и др., 2022 — Switch) меняет цену весов:
вместо одного слоя смеси — K экспертов; маршрутизатор (строка весов на каждого
эксперта) выбирает для каждого токена ДВУХ по нормированному входу, и токен
проходит только через них. Весов в K/2 раз больше, счёта — вдвое против одного
эксперта, разные токены учат разных экспертов. Никаких ключевых слов и
рукописного знания: маршрутизатор и эксперты учатся градиентом из потери.

Кирпичик (примесь к Tower, действует при cfg.experts > 1; при experts = 1 Башня
работает плотным слоем, как прежде, побитово):
- вход — нормированный вход слоя смеси XN2 (T строк по d) и градиент dX остатка;
- выход — прибавка экспертов в остаточный поток X; при обратном ходе — градиенты
  W1, W2 (все эксперты) и Wr (маршрутизатор) в словаре g;
- функция — прямой и обратный ход K экспертов окном из T позиций.

Устройство слоя l (K = cfg.experts; topk = 2):
- p["l.Wr"] (K × d) — маршрутизатор: логит эксперта j для токена t = Wr[j]·XN2[t];
- p["l.W1"] (K × dff × d), p["l.W2"] (K × d × dff) — эксперты подряд: эксперт k
  начинается с k·dff·d (W1) и k·d·dff (W2);
- прямой ход: логиты — одним блочным ядром на всё окно; для каждого токена два
  наибольших логита и их softmax-веса; позиции группируются по экспертам, строки
  группы собираются в плотный буфер ядрами Мотора (gather) → W1 → relu → W2 →
  прибавка на свои места с весом (scatter, moek.py); буферы групп — со сдвигом
  off[k] = число строк в группах до k (всего T·2 строк, память не растёт с K);
- обратный ход: градиент dX собирается на строки группы с весом вентиля →
  dW2_k, dFr, dW1_k, dGX; dGX возвращается на места позиций с весом вентиля;
  градиент маршрутизатора — аналитически: для пары (a, b) токена с весами (g_a, g_b)
  и s_j = ⟨g_j·dX, e_j(x)⟩:  d l_a = g_b·s_a − g_a·s_b,  d l_b = −d l_a;
- балансировка (иначе один эксперт забирает всё): aux = K·Σ_j f_j·P_j, где f_j —
  доля токенов эксперта j, P_j — средняя вероятность маршрутизатора про него
  (1 — ровная нагрузка); в потерю входит с весом cfg.aux, градиент по логитам —
  аналитически: d aux / d l_ti = (K/T)·p_ti·(f_i − Σ_j f_j·p_tj).
"""
from __future__ import annotations

import math
from array import array

from ..motor import moek
from ..motor.ref import zero, zeros
from .view import View


def topk_two(row, K: int) -> tuple[int, int, float, float]:
    """Два наибольших числа в row[:K]: -> (номер первого, номер второго, вес первого, наибольшее).
    Вес — softmax по двум наибольшим: e^(l1−l0)/(1+e^(l1−l0)) для второго."""
    j0 = max(range(K), key=row.__getitem__)
    l0 = row[j0]
    row[j0] = -1e30
    j1 = max(range(K), key=row.__getitem__)
    row[j0] = l0
    return j0, j1, 1.0 / (1.0 + math.exp(min(50.0, row[j1] - l0))), l0


class TowerMoE:
    """Примесь Tower: слой «смесь экспертов» (действует при cfg.experts > 1)."""

    def _moe_init(self) -> None:
        """Буферы разреженного слоя на окно и операции строк (машинные или эталон)."""
        cfg = self.cfg
        d, dff, K, n = cfg.d, cfg.dff, cfg.experts, cfg.ctx * cfg.topk
        self._moe = [{"GX": zeros(n * d), "F": zeros(n * dff), "FR": zeros(n * dff), "Y": zeros(n * d),
                      "DY": zeros(n * d), "DF": zeros(n * dff), "DGX": zeros(n * d), "S": zeros(n),
                      "R": zeros(cfg.ctx * K), "P": zeros(cfg.ctx * K), "dR": zeros(cfg.ctx * K), "inv": zeros(cfg.ctx),
                      "top": array("q", bytes(8 * cfg.ctx * 2)), "gate": zeros(cfg.ctx * 2),
                      "grp": [[] for _ in range(K)], "idx": [None] * K, "gk": [None] * K,
                      "one": array("f", [1.0]) * n,
                      "off": [0] * (K + 1), "share": [0] * K} for _ in range(cfg.layers)]
        self._sp, self.moe_errors = moek.build(getattr(self.k, "m", None), d, d)   # строки всех трёх операций — ширины d
        self.aux = 0.0                                   # потеря балансировки последнего окна (сумма по слоям)

    def _route(self, l: int, T: int) -> None:
        """Маршрутизатор слоя l по T позициям: логиты R, пары top, веса gate, полные вероятности P."""
        cfg, K = self.cfg, self.cfg.experts
        m = self._moe[l]
        R, P, inv, top, gate = m["R"], m["P"], m["inv"], m["top"], m["gate"]
        self._mv_d(self.p[f"{l}.Wr"], self.XN2[l], R, K, T)
        mx = self._maxv(View(R, 0), T * K)                   # этап 559: экспоненты ВСЕГО блока — двумя вызовами
        self._expsum(View(R, 0), View(P, 0), T * K, mx)      # (профиль: 65 % шага — вызовы ядер из Python, четверть — softmax)
        for t in range(T):
            b = t * K
            row = R[b:b + K]
            j0, j1, g0, _ = topk_two(row, K)
            top[t * 2], top[t * 2 + 1], gate[t * 2], gate[t * 2 + 1] = j0, j1, g0, 1.0 - g0
            z = sum(P[b:b + K])
            inv[t] = 1.0 / z if z > 0.0 else 0.0               # P — ненормированные exp(R − mx); вероятность j у токена t = P[b + j]·inv[t]

    def _moe_forward(self, l: int, T: int) -> None:
        """Смесь экспертов слоя l: X[t] += Σ_j gate·эксперт_j(XN2[t])."""
        cfg, d, dff, K = self.cfg, self.cfg.d, self.cfg.dff, self.cfg.experts
        p, m, sp = self.p, self._moe[l], self._sp
        X, XN2 = self.X, self.XN2[l]
        top, gate, grp, off = m["top"], m["gate"], m["grp"], m["off"]
        self._route(l, T)
        for g in grp:
            del g[:]
        for t in range(T):
            grp[top[t * 2]].append(t)
            grp[top[t * 2 + 1]].append(t)
        W1, W2 = p[f"{l}.W1"], p[f"{l}.W2"]
        GX, F, FR, Y = m["GX"], m["F"], m["FR"], m["Y"]
        off[0] = 0
        for k in range(K):
            pos = grp[k]
            n = len(pos)
            off[k + 1], m["share"][k] = off[k] + n, n
            if not n:
                m["idx"][k] = m["gk"][k] = None
                continue
            idx = array("q", pos)
            gk = array("f", [gate[t * 2 + (top[t * 2] != k)] for t in pos])      # вес этого эксперта у токена
            m["idx"][k], m["gk"][k] = idx, gk
            o = off[k]
            gx, f, fr, y = View(GX, o * d), View(F, o * dff), View(FR, o * dff), View(Y, o * d)
            self._gput(gx, XN2, idx, n)                                          # строки группы — подряд
            self._mv_d(View(W1, k * dff * d), gx, f, dff, n)                     # W1_k (dff × d): ядро ширины d
            self._relu(f, fr, n * dff)
            self._mv_f(View(W2, k * d * dff), fr, y, d, n)                       # W2_k (d × dff): ядро ширины dff
            sp.scatter_scale(X, y, idx, gk, n)                                   # на свои места с весом
        P, inv = m["P"], m["inv"]
        self.aux += K * sum((m["share"][k] / (2.0 * T)) * (sum(P[t * K + k] * inv[t] for t in range(T)) / T) for k in range(K))

    def _moe_backward(self, l: int, T: int) -> None:
        """Градиенты смеси экспертов слоя l (после _moe_forward и loss): dW2, dW1, dWr в g; dXN2 — по входу."""
        cfg, d, dff, K = self.cfg, self.cfg.d, self.cfg.dff, self.cfg.experts
        p, g, m, sp = self.p, self.g, self._moe[l], self._sp
        XN2, dX, dXN2 = self.XN2[l], self.dX, self.dXN2
        top, gate, dR, P, inv = m["top"], m["gate"], m["dR"], m["P"], m["inv"]
        W1, W2, gW1, gW2 = p[f"{l}.W1"], p[f"{l}.W2"], g[f"{l}.W1"], g[f"{l}.W2"]
        zero(dR)
        zero(m["DF"])
        zero(m["DGX"])
        GX, FR, Y, DY, DF, DGX, S = (m[n] for n in ("GX", "FR", "Y", "DY", "DF", "DGX", "S"))
        for k in range(K):
            idx = m["idx"][k]
            if idx is None:
                continue
            n, gk, o = len(idx), m["gk"][k], m["off"][k]
            dy, df, dgx, s = View(DY, o * d), View(DF, o * dff), View(DGX, o * d), View(S, o)
            fr, gx, y = View(FR, o * dff), View(GX, o * d), View(Y, o * d)
            sp.gather_scale(dy, dX, idx, gk, n)                      # dY[i] = g·dX[t_i]
            self._rk_f(View(gW2, k * d * dff), dy, fr, d, n)          # dW2_k += dYᵀ·FR
            self._rmv_f(View(W2, k * d * dff), dy, df, d, n)          # dF = W2_kᵀ·dY
            self._relu_mask(df, fr, n * dff)
            self._rk_d(View(gW1, k * dff * d), df, gx, dff, n)        # dW1_k += dFᵀ·GX
            self._rmv_d(View(W1, k * dff * d), df, dgx, dff, n)       # dGX = W1_kᵀ·dF — вес вентиля уже внутри (из dY)
            sp.scatter_scale(dXN2, dgx, idx, View(m["one"], o), n)    # на места позиций БЕЗ второго взвешивания
            sp.dotrows(dy, y, s, n)                                   # s_i = ⟨g·dX, e_k(x)⟩
            for i in range(n):
                t = idx[i]
                own = t * 2 + (top[t * 2] != k)                       # слот этого эксперта в паре токена
                w = gate[t * 2 + 1 - (own - t * 2)] * s[i]            # вес ПАРТНЁРА
                dR[t * K + k] += w
                dR[t * K + top[t * 2 + 1 - (own - t * 2)]] -= w
        if cfg.aux > 0.0:
            f = [c / (2.0 * T) for c in m["share"]]
            w = cfg.aux * K / T
            for t in range(T):
                b = t * K
                wi = w * inv[t]
                fp = sum(f[j] * P[b + j] for j in range(K)) * inv[t]
                for j in range(K):
                    dR[b + j] += wi * P[b + j] * (f[j] - fp)
        self._rk_d(g[f"{l}.Wr"], dR, XN2, K, T)                       # dWr += dRᵀ·XN2
        self._rmv_d(p[f"{l}.Wr"], dR, dXN2, K, T)                     # и назад во вход слоя: веса вентиля зависят от XN2

    def _moe_one(self, l: int) -> None:
        """Смесь экспертов для ОДНОЙ позиции (декодер): вход — строка 0 буферов X и XN2; прибавка в X."""
        cfg, d, dff, K = self.cfg, self.cfg.d, self.cfg.dff, self.cfg.experts
        p, X, XN2, f, fr, y = self.p, self.X, self.XN2[l], self.F, self.Fr[l], self.dX
        self._mv_d(p[f"{l}.Wr"], XN2, self._moe[l]["R"], K, 1)
        j0, j1, g0, _ = topk_two(self._moe[l]["R"][:K], K)
        for j, g in ((j0, g0), (j1, 1.0 - g0)):
            self._mv_d(View(p[f"{l}.W1"], j * dff * d), XN2, f, dff, 1)
            self._relu(f, fr, dff)
            self._mv_f(View(p[f"{l}.W2"], j * d * dff), fr, y, d, 1)
            self._mulv(y, d, g)
            self._addv(X, y, d)
