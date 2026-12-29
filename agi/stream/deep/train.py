# -*- coding: utf-8 -*-
"""Шаг обучения Глубины: окно токенов -> голоса -> перевороты -> пересборка.

Потеря — сэмплированный softmax: цель и k случайных соперников из
распределения частот; log(1 + Σ e^{s_k − s_y}/(k q_k)). Обратный ход идёт по
токену сразу: голос строки головки взвешен долей градиента (×16): соперники
голосуют против своих строк, доля «остальных» — за строку цели — баланс
точного softmax сохраняется и в голосах-единицах; скрытые единицы получают уровни
из суммы строк, слой копит голоса весов и считает градиент по входу (W^T·dy);
уровни входных битов голосуют за коды токенов контекста. После окна —
перевороты всех строк, пересборка таблиц, точный шаг усиления β.

Кирпичик: step (сеть, lead, окно, словарь -> средняя потеря окна).
"""
from __future__ import annotations

from math import exp, log
from typing import List, Tuple

from .bits import pack, popcount
from .net import DeepNet
from ..tokens import Vocab

DEAD = 0.05            # доля соперника меньше — его голос не считается
DEAD_HIDDEN = 2        # градиент скрытой единицы меньше — уровень 0
DEAD_SHARE = 8         # ...или меньше этой доли массы голосов головки
BETA_STEP = 0.02       # шаг точного усиления β
SCALE = 16             # голос = доля градиента × SCALE (единицы голосов)


def step(net: DeepNet, lead: List[int], ids: List[int], vocab: Vocab) -> float:
    """Один шаг обучения: окно ids с контекстом lead. -> средняя потеря окна."""
    layers, head = net.layers, net.head
    width, n_e = net.width, net.n_e
    total = 0.0
    g_beta = 0.0
    for t in range(len(ids)):
        xb = net.input_bytes(lead, ids, t)
        xs: List[int] = []
        for layer in layers:
            xs.append(layer.wide_x(xb))
            hb, hp = layer.forward(xb)
            xb = hp.to_bytes(layer.n_out // 8, "little")
        hw = int.from_bytes(hb, "little")
        target = ids[t]
        negs, qs = net.sample(vocab, target, net.negatives)
        sc = net.scores(hp, [target] + negs, vocab)
        rest = [exp(min(50.0, s - sc[0])) / (net.negatives * q) for s, q in zip(sc[1:], qs)]
        z = 1.0 + sum(rest)
        total += log(z)
        push = sum(rest) / z          # доля «остальных»: градиент цели = −push
        g_beta -= push * (width - 2 * popcount(hp ^ head.row(target))) / width
        dh = 0                         # взвешенная сумма строк: Σ m_c·e_cj
        mass = 0
        own = int.from_bytes(head.wideb[target], "little")
        my = round(push * SCALE)
        if my:
            head.push(target, -1, hw, my)
            dh += (head.one ^ own) * my
            mass += my
        for cand, raw in zip(negs, rest):
            share = raw / z             # градиент соперника = +share
            m = round(share * SCALE)
            if not m:
                continue
            head.push(cand, 1, hw, m)
            dh += int.from_bytes(head.wideb[cand], "little") * m
            mass += m
            g_beta += share * (width - 2 * popcount(hp ^ head.row(cand))) / width
        floor = max(DEAD_HIDDEN, mass // DEAD_SHARE)   # слабые градиенты скрытых — шум
        levels = [2 * cell - mass if abs(2 * cell - mass) >= floor else 0
                  for cell in dh.to_bytes(width, "little")]
        for index in reversed(range(len(layers))):
            layer = layers[index]
            pos_b, neg_b = _level_bytes(levels)
            pp = pack(pos_b).to_bytes(layer.n_out // 8, "little")
            nn = pack(neg_b).to_bytes(layer.n_out // 8, "little")
            layer.vote(xs[index], pp, nn)
            dx = layer.backward(pp, nn)
            floor = max(1, int(0.5 * sum(map(abs, dx)) / len(dx)))
            levels = [0 if -floor <= value <= floor else value for value in dx]   # уровни входных битов
            if index == 0:
                pos_b, neg_b = _level_bytes(levels)
                toks = net.context_tokens(lead, ids, t)
                for p in range(len(toks)):
                    net.codes.agree(toks[p], int.from_bytes(pos_b[p * n_e:(p + 1) * n_e], "little"),
                                    int.from_bytes(neg_b[p * n_e:(p + 1) * n_e], "little"))
    net.flips += (sum(layer.apply() for layer in layers) + head.apply() + net.codes.apply())
    net.steps += 1
    if net.steps % net.config.rebuild == 0:        # таблицы пересобираются реже шага: дешевле
        for layer in layers:
            if layer.stale:
                layer.rebuild()
                layer.stale = False
    net.beta = min(2.0, max(0.005, net.beta - BETA_STEP * g_beta / len(ids)))
    return total / len(ids)


def _level_bytes(levels: List[int]) -> Tuple[bytes, bytes]:
    """Уровни −1/0/+1 -> (широкие байты «+», широкие байты «−»)."""
    pos = bytes([value > 0 for value in levels])
    neg = bytes([value < 0 for value in levels])
    return pos, neg
