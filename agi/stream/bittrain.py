# -*- coding: utf-8 -*-
"""Обучение Потока-Б партиями окон: прямой и обратный ход, голоса, шаг.

Партия — несколько окон (микропартий) по window токенов. Каждое окно
проходит вперёд и назад: вещественные мелкие параметры (вложение,
позиции, усилители, масштабы) копят градиенты, двоичные матрицы —
тексты «вход, градиент». После партии матрицы голосуют (знак суммы по
партии) и делают шаг счётчиков, вещественные — шаг Адама. Потеря —
сэмплированный softmax, как у вещественной модели (тот же кирпичик
_position_grads), поэтому потери моделей сравнимы.

Кирпичики: window_grads (сеть, окно -> потеря; градиенты и тексты),
batch_train (партия окон -> шаг -> средняя потеря), eval_loss (окна ->
потеря без обучения), head_loss (скрытое, цель -> потеря позиции).
"""
from __future__ import annotations

from math import exp, log
from typing import List

from .grads import Adam
from .train import _position_grads, sample_negatives
from .tokens import Vocab


def window_grads(net, ids: List[int], vocab: Vocab, rng,
                 negatives: int) -> float:
    """Прямой и обратный ход окна: градиенты вещественных, тексты матриц."""
    inputs = ids[:-1]
    hidden, caches, (saved, pre) = net.run(inputs, keep=True)
    count = len(inputs)
    total = 0.0
    grad: List[List[float]] = []
    for t in range(count):
        total += _position_grads(net, hidden[t], pre[t], ids[t + 1],
                                 vocab, rng, negatives, grad)
    for index in reversed(range(len(net.blocks))):
        block = net.blocks[index]
        heads = block.heads
        dk = [[[0] * heads, [0] * heads] for _ in range(count)]
        dv = [[[0] * heads, [0] * heads] for _ in range(count)]
        below = [None] * count
        for t in reversed(range(count)):
            below[t] = block.backward(saved[index][t], grad[t], caches[index],
                                      dk, dv, t)
        grad = below
    emb = net.emb
    for t, tok in enumerate(inputs):
        row = emb.touch(tok)
        for j, value in enumerate(grad[t]):
            row[j] += value
            net.pos.g[t][j] += value
    return total / max(1, count)


def batch_train(net, opt: Adam, windows: List[List[int]], vocab: Vocab, rng,
                negatives: int) -> float:
    """Партия окон: голоса и шаг счётчиков, шаг Адама; средняя потеря."""
    total = 0.0
    count = 0
    for ids in windows:
        size = len(ids) - 1
        total += window_grads(net, ids, vocab, rng, negatives) * size
        count += size
    net.vote()
    net.step()
    opt.update()
    return total / max(1, count)


def head_loss(net, h: List[float], target: int, vocab: Vocab, rng,
              negatives: int) -> float:
    """Потеря позиции без градиентов (сэмплированный softmax)."""
    rows = net.emb.w
    negs, weights = sample_negatives(vocab, rng, target, negatives)
    bias = net.bias.w
    scores = [sum(a * b for a, b in zip(h, rows[target])) + bias[target][0]
              + vocab.log_prior(target)]
    for neg in negs:
        scores.append(sum(a * b for a, b in zip(h, rows[neg])) + bias[neg][0]
                      + vocab.log_prior(neg))
    top = max(scores)
    exps = [exp(score - top) for score in scores]
    total = exps[0]
    for raw, weight in zip(exps[1:], weights):
        if weight > 0.0:
            total += raw / (negatives * weight)
    return top + log(total) - scores[0]


def eval_loss(net, windows: List[List[int]], vocab: Vocab, rng,
              negatives: int) -> float:
    """Средняя потеря на окнах без обучения (перплексия = e^потери)."""
    total = 0.0
    count = 0
    for ids in windows:
        hidden, _, _ = net.run(ids[:-1])
        for t, h in enumerate(hidden):
            total += head_loss(net, h, ids[t + 1], vocab, rng, negatives)
            count += 1
    return total / max(1, count)
