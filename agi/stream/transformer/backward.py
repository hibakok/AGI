# -*- coding: utf-8 -*-
"""ГЛУБОКИЙ ПОТОК: обратное распространение и шаг Адама (этап 498; примесь модели).

Кирпичик: вход — модель после loss(ids) (сохранены входы всех норм, ключи,
запросы, веса внимания и вероятности с вычетом цели); выход — градиенты всех
весов (словарь g) и, после apply, — обновлённые веса; функция — провести
градиент потери от выхода словаря через все блоки к вложениям и сделать один
шаг Адама по каждому весу.

Порядок (для каждого блока от последнего к первому):
  выход: dU = (p − y)ᵀ·[норма; 1];  d[норма; 1] = (p − y)·U;  норма → dX;
  блок (x_after = x_before + f(norm(x_before)) — градиент по x_before есть
  ПРЯМОЙ путь (dX после блока) ПЛЮС путь через блок; оба складываются в dX):
         смесь:  dW2 = dXᵀ·Fr;  dF = W2ᵀ·dX;  маска relu;  dW1 = dFᵀ·n2;
                 dn2 = W1ᵀ·dF;  норма → dR;  dX += dR;
         внимание:  dWo = dXᵀ·Out;  dOut = Woᵀ·dX;  окно (слои attnk.bwd — dq, dk,
                 dv по каждому запросу);  dWq = dQᵀ·n1;  dn1 = Wqᵀ·dQ + Wkvᵀ·dKV;
                 норма → dR;  dX += dR;
  конец: dE[слово_t] = dX_t (копия — dE);  dP[t] = dX_t (позиция t — только своя строка).
"""
from __future__ import annotations

import math
from array import array

from ..motor.ref import zero, zeros
from .view import PADROW, View


class TowerBackward:
    """Обратный ход и учёба Глубокого Потока (методы подмешаны к Tower)."""

    def backward(self) -> None:
        """Градиенты потери последнего loss(ids) по всем весам (в словарь g)."""
        cfg, d, dff, H, T, rows = self.cfg, self.cfg.d, self.cfg.dff, self.cfg.heads, self.T, self.rows
        p, g = self.p, self.g
        for name in g:                                        # этап 511: обнуление на месте (memset) — без шаблонов нулей в памяти
            zero(g[name])
        zero(self.dXF)
        for t in range(T):                                   # потеря — среднее по позициям: источник градиента делится на T
            self._mulv(View(self.PROB, t * rows), self.live, 1.0 / T)
        self._rmv_u(p["U"], self.PROB, self.dXF, rows, T)
        self._rk_u(g["U"], self.PROB, self.XF, rows, T)
        self._nbwd_f(self.resf, p["Gf"], self.dXF, self.dX, g["Gf"], T, cfg.norm_eps)
        kv0, pw = PADROW * 2 * d, cfg.ctx + PADROW
        for l in reversed(range(cfg.layers)):
            XN, XN2, Q, OUT, KVC, PW, Fr = (self.XN[l], self.XN2[l], self.Q[l], self.OUT[l], self.KVC[l], self.PW[l], self.Fr[l])
            for name in ("dF", "dOUT", "dXN", "dXN2"):            # временные градиенты блока — заново на каждый слой
                zero(getattr(self, name))
            zero(self.dKVC)
            if cfg.experts > 1:                            # этап 557: смесь экспертов — moe.py
                self._moe_backward(l, T)
            else:
                self._rk_f(g[f"{l}.W2"], self.dX, Fr, d, T)
                self._rmv_f(p[f"{l}.W2"], self.dX, self.dF, d, T)
                self._relu_mask(self.dF, Fr, T * dff)
                self._rk_d(g[f"{l}.W1"], self.dF, XN2, dff, T)
                self._rmv_d(p[f"{l}.W1"], self.dF, self.dXN2, dff, T)
            self._nbwd(self.res2[l], p[f"{l}.G2"], self.dXN2, self.dR, g[f"{l}.G2"], T, cfg.norm_eps)
            self._addv(self.dX, self.dR, T * d)                # остаточная связь: dX = прямой путь + путь блока
            self._rk_d(g[f"{l}.Wo"], self.dX, OUT, d, T)
            self._rmv_d(p[f"{l}.Wo"], self.dX, self.dOUT, d, T)
            for t in range(T):
                kv, pwv, dout, q, dq, dkv, n, npad = self.vb[l][t]
                self.dQ[t * d:(t + 1) * d] = self.zerod
                self._attn.bwd(kv, pwv, dout, q, dq, dkv, self.S, n, npad)
            if self.wscale_attn != 1.0:                # ядро окна (этап 495) не умножает ds на масштаб 1/sqrt(dh):
                self._mulv(self.dQ, T * d, self.wscale_attn)   # градиенты запроса и ключей верны лишь после поправки
                for t in range(T):                            # (множитель измеряется пробой при сборке — model.probe_scale)
                    self._mulv(View(self.dKVC, kv0 + t * 2 * d), d, self.wscale_attn)
            self._rk_d(g[f"{l}.Wq"], self.dQ, XN, d, T)
            self._rmv_d(p[f"{l}.Wq"], self.dQ, self.dXN, d, T)
            self._rk_d(g[f"{l}.Wkv"], View(self.dKVC, kv0), XN, 2 * d, T)
            self._rmv_d(p[f"{l}.Wkv"], View(self.dKVC, kv0), self.dXN, 2 * d, T)
            self._nbwd(self.res1[l], p[f"{l}.G1"], self.dXN, self.dR, g[f"{l}.G1"], T, cfg.norm_eps)
            self._addv(self.dX, self.dR, T * d)                # остаточная связь: dX = прямой путь + путь блока
        self.dE[:T * d] = self.dX[:T * d]                      # градиент вложения слова — строка своей позиции
        g["P"][:T * d] = self.dX[:T * d]                       # вложение позиции t влияет только на позицию t

    def _alpha(self) -> tuple[float, float, float]:
        """(шаг Адама, малая добавка, шаг расписания): поправка на номер шага и разгон; при cycle > 0 — косинус
        внутри круга с тёплым рестартом (этап 499): u = (t−1) mod cycle / cycle, множитель
        lr_floor + (1 − lr_floor)·(1 + cos πu)/2. Длящемуся обучению нужен конец круга (закрепить
        выученное малым шагом) и новый круг (учить дальше). Этап 508: anneal > 0 — ПОЖИЗНЕННЫЙ СПАД:
        после anneal шагов множитель √(anneal/t) — закрепление идёт всю жизнь, шаг никогда не
        возвращается к шумному максимуму (круги с рестартами ухудшали мерку на 4 млн токенов)."""
        self.t += 1
        c2 = math.sqrt(1.0 - 0.999 ** self.t)
        warm = min(1.0, self.t / max(1, self.cfg.warmup))
        if self.cfg.anneal > 0 and self.t > self.cfg.anneal:   # этап 508: пожизненный спад — без рестартов
            warm *= math.sqrt(self.cfg.anneal / self.t)
        if self.cfg.cycle > 0:
            u = (self.t - 1) % self.cfg.cycle / self.cfg.cycle
            warm *= self.cfg.lr_floor + (1.0 - self.cfg.lr_floor) * 0.5 * (1.0 + math.cos(math.pi * u))
        return self.cfg.lr * warm * c2 / (1.0 - 0.9 ** self.t), self.cfg.eps * c2, self.cfg.lr * warm

    def apply(self, alpha: float, eps: float, sched: float | None = None, embed=None) -> None:
        """Шаг Адама по всем весам (по градиентам словаря g); при decay > 0 — прежде весовой распад
        w *= 1 − sched·decay (AdamW; этап 508: только матрицы блоков и вложения слов — моменты m, v в хвосте
        массива, гейты норм, вложения позиций и выход со смещениями-частотами не распадаются)."""
        p, g = self.p, self.g
        if self.cfg.decay > 0.0:
            keep = 1.0 - (self.cfg.lr if sched is None else sched) * self.cfg.decay
            for name, adam in self._adam.items():
                if name.rpartition(".")[2].startswith("W"):      # этап 508: распад только матрицам блоков
                    self._mulv(p[name], len(g[name]), keep)
            self._mulv(p["E"], self.rows * self.cfg.d, keep)
        for name, adam in self._adam.items():
            adam(p[name], g[name], len(g[name]), alpha, eps)
        if embed is None:
            self._adam_e(p["E"], self.ids, self.ones, self.dE, self.T, alpha, eps)
        else:                                                     # накопление: строки всех окон, градиент — среднее
            idx, grads = embed
            self._adam_e(p["E"], idx, array("f", [1.0] * len(idx)), grads, len(idx), alpha, eps)

    def step(self, ids) -> float:
        """Один шаг учёбы окном ids: вернуть потерю окна ДО шага."""
        loss = self.loss(ids)
        self.backward()
        alpha, eps, sched = self._alpha()
        self.apply(alpha, eps, sched)
        return loss

    def step_many(self, windows) -> float:
        """Один шаг Адама по нескольким окнам сразу — НАКОПЛЕНИЕ ГРАДИЕНТА (этап 508): градиент шага —
        среднее по окнам (у вложений — строка каждого слова с суммой по всем окнам), шаг один; -> средняя
        потеря окон ДО шага (как step). Одно окно — как step; пусто — 0. Зачем: шаг по одному окну шумит
        (128 токенов); среднее по нескольким окнам при том же числе токенов тише, а шагов меньше."""
        k = len(windows)
        if k <= 1:
            return self.step(windows[0]) if k else 0.0
        if getattr(self, "_acc", None) is None:
            self._acc = {name: zeros(len(v) // 3) for name, v in self.p.items()}
        acc, d = self._acc, self.cfg.d
        for name in acc:
            zero(acc[name])
        tot = 0.0
        for ids in windows:
            tot += self.loss(ids)
            self.backward()
            for name in self.g:
                self._addv(acc[name], self.g[name], len(self.g[name]))
            for t in range(self.T):                               # вложения: строка слова своей позиции
                self._addv(View(acc["E"], self.ids[t] * d), View(self.dE, t * d), d)
        for name in self.g:
            self.g[name][:] = acc[name]                          # градиент шага — среднее по окнам
            self._mulv(self.g[name], len(self.g[name]), 1.0 / k)
        idx = array("q", sorted({int(ids[t]) for ids in windows for t in range(len(ids) - 1)}))
        grads = array("f")
        for row in idx:
            grads += acc["E"][row * d:(row + 1) * d]
        self._mulv(grads, len(grads), 1.0 / k)
        alpha, eps, sched = self._alpha()
        self.apply(alpha, eps, sched, (idx, grads))
        return tot / k
