# -*- coding: utf-8 -*-
"""ГЛУБОКИЙ ПОТОК: ПОЗИЦИЯ ПОВЕРХ КЭША КЛЮЧЕЙ (этап 511).

Кирпичик: вход — Башня, у которой прямой ход по окну длины t (probs_last или
loss) уже заполнил ключи и значения позиций 0…t−1 во всех слоях; номер строки
токена и позиция t (< ctx); выход — вероятности всех живых строк словаря для
токена, идущего после этого токена; функция — досчитать окно на ОДНУ позицию
вперёд, не пересчитывая прежние позиции.

Порядок одной позиции (тот же, что в model._forward_core, но строка одна):
  x = E[токен] + P[t];
  для каждого слоя: норма → запрос (строка t буфера Q) и своя строка
  «ключ; значение» (строка t кэша слоя); внимание по кэшу — готовым видом
  vf[слой][t] (машинное ядро окна читает ключи 0…t); выход и смешка;
  финальная норма → логиты строки 0 → softmax → вероятности.

Зачем: голос Башни (speak) прежде пересчитывал ВСЁ окно на каждый токен —
квадрат по длине; с кэшем — один ход на токен. Побочно: ключ и значение
позиции t остаются в кэше — следующая позиция читает их.
"""
from __future__ import annotations

from array import array

from .view import PADROW, View


class TowerDecode:
    """Примесь модели: одна позиция поверх кэша ключей."""

    def decode(self, token: int, t: int) -> list[float]:
        """Вероятности всех живых строк после токена token на позиции t окна
        (позиции 0…t−1 уже в кэше — их заполнил последний прямой ход по окну
        длины t или прежние decode). -> список длины live."""
        cfg, d, dff = self.cfg, self.cfg.d, self.cfg.dff
        if not 0 <= t < cfg.ctx:
            raise ValueError("позиция decode: 0…ctx − 1")
        p, X = self.p, self.X
        self._gput(X, p["E"], array("q", [token]), 1)
        self._addv(X, View(p["P"], t * d), d)
        kv0 = PADROW * 2 * d
        for l in range(cfg.layers):
            XN, Fr = self.XN[l], self.Fr[l]
            self._norm(X, XN, p[f"{l}.G1"], 1, cfg.norm_eps)
            self._mv_d(p[f"{l}.Wq"], XN, View(self.Q[l], t * d), d, 1)
            self._mv_d(p[f"{l}.Wkv"], XN, View(self.KVC[l], kv0 + t * 2 * d), 2 * d, 1)
            kv, q, pwv, out, n, npad = self.vf[l][t]
            self._attn.fwd(kv, q, pwv, out, self.S, n, npad)
            self._mv_d(p[f"{l}.Wo"], out, self.dX, d, 1)
            self._addv(X, self.dX, d)
            self._norm(X, self.XN2[l], p[f"{l}.G2"], 1, cfg.norm_eps)
            if cfg.experts > 1:                             # этап 557: смесь экспертов — moe.py
                self._moe_one(l)
            else:
                self._mv_d(p[f"{l}.W1"], self.XN2[l], self.F, dff, 1)
                self._relu(self.F, Fr, dff)
                self._mv_f(p[f"{l}.W2"], Fr, self.dX, d, 1)      # вход W2 — ширина dff: своё ядро
                self._addv(X, self.dX, d)
        self._norm_f(X, self.XF, p["Gf"], 1, cfg.norm_eps)
        self._mv_u(p["U"], self.XF, self.L, self.rows, 1)
        self._softmax_row(0)
        return list(self.PROB[:self.live])
