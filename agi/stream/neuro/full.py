# -*- coding: utf-8 -*-
"""Полный softmax Коры: каждое слово словаря соревнуется с каждым (этап 489).

Зачем: живая Кора-2 училась softmax по ≤40 чужим кандидатам ∪ «остальное».
Слова вне списка никогда не получали отрицательного градиента, и по
честной мерке (полный словарь) модель была ХУЖЕ угадывания по частоте
(788 против 614 на 60 тыс. токенов): она лишь переупорядочивала списки
счёта и весов. Здесь потеря и градиент — по ВСЕМУ словарю: логит слова w =
априорная частота + U_w·h, p = softmax, dL/dU_w = (p_w − [w = цель])·h,
dL/dh = Σ_w p_w·U_w − U_цели.

Арифметика: U лежит столбцами (suggest.matrix) — логиты всех слов суть d
умножений столбца на скаляр (горячие слова — точно по плоской таблице);
Σ_w p_w·U_w — d скалярных произведений C-функции math.sumprod по
вещественным срезам плоской таблицы. Обновляются U горячих слов (KEEP слов
с наибольшей p_w — в них почти вся масса градиента) и U цели. Действия над
всем словарём — только через map с C-функциями: Python-цикл по словам
стоил бы миллисекунды на токен.

Вход — кора, контекст, цель, словарь; выход — потеря цели ДО обновления
(число); функция — честный шаг обучения предсказателя по всему словарю.

Кирпичики: step_full (один токен: потеря и шаг весов), learn_full (проход
по номерам -> сумма потерь), losses_full (проход без учёбы -> потери;
честная мерка своих слов).
"""
from __future__ import annotations

import heapq
from array import array
from bisect import bisect_left
from itertools import count
from math import exp, log, sumprod
from operator import add

from . import pack
from .net import quant
from .suggest import INV, exact, matrix, scores

KEEP = 64                     # горячих слов (наибольшая вероятность) получают шаг выхода, плюс цель
GQ = 1 << pack.G              # вещественный градиент -> масштаб квантованного (n = g·2^G)
ONE = 1 << pack.G             # квантованная единица


def _logits(net, ctx, vocab, classes, learn: bool):
    """Контекст -> (слова, логиты всего словаря, горячие (логит, место), h, производная, h упакованный, признаки, плоско,
    вещественные срезы, частоты, tail; состояние на входе шага и производная тангенса — памяти состояния, этап 493)."""
    words, cols, priors, flat, flatT, tail = matrix(net, vocab, fresh=False)
    if not words:
        return words, None, None, None, None, None, None, None, None, None, None, None, None
    state_in = net.state
    feats = net._feats(ctx, vocab, classes)
    s, feats = net._sum(feats, learn)
    harr, qarr, hp, darr = net._activate(s)
    cap, d = net.dev_max, net.d
    lanes = pack.unpack(scores(harr, cols), len(words))
    logits = array('d', map(add, priors, map(INV.__mul__, lanes)))    # столбцы (могут отставать на EVERY шагов)
    hot = heapq.nlargest(KEEP, zip(logits, count()))
    for _, at in hot:                                                   # горячие — точно
        logits[at] = priors[at] + min(cap, max(-cap, exact(harr, flat, d, at)))
    return words, logits, hot, harr, qarr, hp, feats, flat, flatT, priors, tail, state_in, darr


def step_full(net, ctx, target: int, vocab, classes=None, learn: bool = True) -> float:
    """Один токен полным softmax: -> потеря цели ДО обновления; при learn — шаг входных и выходных векторов."""
    if learn:
        net._evict()
    words, logits, hot, harr, qarr, hp, feats, flat, flatT, priors, tail, state_in, darr = _logits(net, ctx, vocab, classes, learn)
    if net.rec:
        net.state = pack.exact(hp, net.d)                # память состояния двигается вперёд (этап 493)
    if logits is None:                                  # словарь пуст: нечему учиться, потеря — частотная база
        if learn:
            net.orow(target)
        return -log(vocab.smooth(target))
    top = max(value for value, _ in hot)
    exps = array('d', map(exp, map((-top).__add__, logits)))
    total = sum(exps) + tail * exp(-top)                  # + масса номеров без встреч (частотная, вектор нулевой) в масштабе exps
    at = bisect_left(words, target)
    hit = at < len(words) and words[at] == target
    loss = log(total) + top - (logits[at] if hit else vocab.log_prior(target))
    if not learn:
        return loss
    probs = array('d', map((1.0 / total).__mul__, exps))
    expect = [sumprod(probs, col) for col in flatT]      # Σ_w p_w·U_w
    if hit:
        row = at * net.d
        expect = [value - flat[row + i] for i, value in enumerate(expect)]   # − U_цели
    ds = net._step_input(feats, pack.unpack(pack.pack([int(value * GQ) for value in expect]), net.d), qarr)
    if net.rec:
        net._recur(feats, state_in, darr, ds)
    cap = net.dev_max
    ups = []
    for _, w in hot:
        dev = logits[w] - priors[w]
        g = probs[w] - (1.0 if hit and w == at else 0.0)
        if abs(dev) >= cap and dev * g > 0:
            continue                                   # под потолком отклонения и градиент тянет наружу — не растёт
        n = quant(g)
        if n:
            ups.append((words[w], n))
    if not hit:
        ups.append((target, -ONE))                     # цель без вектора: вектор рождается шагом
    net._step_output(ups, hp)
    net.steps += 1
    return loss


# Точный полный softmax дорог в чистом Python (~25 мс на токен при 6,5 тыс. слов: Σ p·U и сумма по всем
# словам — Python-объекты). Живой путь — learn_cands(own=40): трудные соперники берутся из своего топа
# (cands_mixed), а мерка — losses_full (для замера Σ p·U не нужно). step_full/learn_full — лаборатория.


def learn_full(net, ids, vocab, lead=(), classes=None, carry=False) -> float:
    """Учесть номера полным softmax (каждый предсказан ДО обновления). -> сумма −ln P.
    carry — продолжить память состояния коры (иначе прогрев на lead; этап 493)."""
    if not carry:
        net.warm(lead, vocab, classes)
    ctx = list(lead)[-net.span:]
    total = 0.0
    for sym in ids:
        total += step_full(net, ctx, sym, vocab, classes)
        ctx = (ctx + [sym])[-net.span:]
    return total


def losses_full(net, ids, vocab, lead=(), classes=None, carry=False) -> list:
    """Потеря каждого номера по ПОЛНОМУ словарю (без учёбы) — честная мерка своих слов.
    Столбцы пересобираются один раз перед замером (во время него веса не меняются).
    carry — продолжить память состояния коры (иначе прогрев на lead; этап 493)."""
    matrix(net, vocab, fresh=True)
    if not carry:
        net.warm(lead, vocab, classes)
    ctx = list(lead)[-net.span:]
    out = []
    for sym in ids:
        out.append(step_full(net, ctx, sym, vocab, classes, learn=False))
        ctx = (ctx + [sym])[-net.span:]
    return out
