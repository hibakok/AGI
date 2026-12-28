# -*- coding: utf-8 -*-
"""Обучение Потока: предсказание следующего токена по всему окну.

Потеря — сэмплированный softmax (Bengio, Senécal, 2008): истинный
следующий токен и k случайных номеров из распределения частот (счёт^0.75)
образуют знаменатель с весами 1/(k·q) — несмещённая оценка настоящего
softmax. Частые токены отталкиваются пропорционально своей вероятности,
поэтому оценки модели калиброваны и жадкое порождение честно. Считается
h·E[y] и k негативов — без V×d на позицию. Обратный ход идёт по всем
слоям (градиент течёт и в ключи, и в значения прежних позиций окна),
затем один шаг Адама. Градиенты — суммы по позициям окна, потеря для
отчёта — средняя по позициям.

Кирпичики: sample_negatives (словарь -> k номеров и их веса q),
_position_grads (позиция -> потеря, градиенты строки), window_grads
(сеть, окно, словарь -> средняя потеря; градиенты в параметрах),
train_window (окно -> шаг Адама -> потеря).
"""
from __future__ import annotations

from math import exp, log
from typing import Callable, List, Tuple

from .grads import Adam
from .linalg import dot, rmsnorm_back, rmsnorm_gain
from .model import Net
from .tokens import Vocab


def sample_negatives(vocab: Vocab, rng, target: int,
                     count: int) -> Tuple[List[int], List[float]]:
    """k случайных номеров из таблицы частот (не равных цели) и их q."""
    table = vocab.table()
    size = len(table)
    out: List[int] = []
    weights: List[float] = []
    while len(out) < count:
        pick = table[rng.randrange(size)]
        if pick != target:
            out.append(pick)
            weights.append(vocab.weight_of(pick))
    return out, weights


def _position_grads(net: Net, h: List[float], x: List[float],
                    target: int, vocab: Vocab, rng, negatives: int,
                    grad: List[List[float]]) -> float:
    """Потеря позиции (h — скрытое после нормы, x — до неё).

    Градиент по x дописывается в grad; градиенты строк вложения и
    усилителей финальной нормы — в сами параметры.
    """
    emb = net.emb
    rows = emb.w
    bias = getattr(net, "bias", None)
    negs, weights = sample_negatives(vocab, rng, target, negatives)
    scores = [dot(h, rows[target]) + vocab.log_prior(target)
              + (bias.w[target][0] if bias else 0.0)]
    for neg in negs:
        scores.append(dot(h, rows[neg]) + vocab.log_prior(neg)
                      + (bias.w[neg][0] if bias else 0.0))
    top = max(scores)
    exps = [exp(score - top) for score in scores]
    total = exps[0]
    for raw, weight in zip(exps[1:], weights):
        total += raw / (negatives * weight) if weight > 0.0 else 0.0
    loss = top + log(total) - scores[0]
    slope = exps[0] / total - 1.0
    dh = [slope * e for e in rows[target]]
    grad_row = emb.touch(target)
    for j, value in enumerate(h):
        grad_row[j] += slope * value
    if bias:
        bias.touch(target)[0] += slope
    for k, neg in enumerate(negs):
        if weights[k] <= 0.0:
            continue
        push = exps[k + 1] / (negatives * weights[k] * total)
        row_neg = rows[neg]
        dh = [a + push * b for a, b in zip(dh, row_neg)]
        grad_row = emb.touch(neg)
        for j, value in enumerate(h):
            grad_row[j] += push * value
        if bias:
            bias.touch(neg)[0] += push
    gn_grad = net.gn.g[0]
    for j, value in enumerate(rmsnorm_gain(x, dh)):
        gn_grad[j] += value
    grad.append(rmsnorm_back(x, net.gn.w[0], h, dh))
    return loss


def window_grads(net: Net, ids: List[int], vocab: Vocab, rng,
                 negatives: int) -> float:
    """Прямой и обратный ход окна: градиенты в параметрах, средняя потеря.

    ids — окно токенов; вход позиции t — ids[t], цель — ids[t+1].
    """
    inputs = ids[:-1]
    hidden, caches, (saved, pre) = net.run(inputs, keep=True)
    emb = net.emb
    count = len(inputs)
    total = 0.0
    grad: List[List[float]] = []
    for t in range(count):
        total += _position_grads(net, hidden[t], pre[t], ids[t + 1],
                                 vocab, rng, negatives, grad)
    d = net.d
    for index in reversed(range(len(net.blocks))):
        block = net.blocks[index]
        k_cache, v_cache = caches[index]
        dk = [[0.0] * d for _ in range(count)]
        dv = [[0.0] * d for _ in range(count)]
        below = [None] * count
        for t in reversed(range(count)):
            below[t] = block.backward(saved[index][t], grad[t],
                                      k_cache, v_cache, dk, dv, t)
        grad = below
    pos_grad = net.pos.g
    for t, tok in enumerate(inputs):
        row = emb.touch(tok)
        for j, value in enumerate(grad[t]):
            row[j] += value
            pos_grad[t][j] += value
    return total / max(1, count)


def train_window(net: Net, opt: Adam, ids: List[int], vocab: Vocab, rng,
                 negatives: int) -> float:
    """Один шаг обучения окном: средняя потеря до шага Адама."""
    loss = window_grads(net, ids, vocab, rng, negatives)
    opt.update()
    return loss
