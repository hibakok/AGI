# -*- coding: utf-8 -*-
"""Обучение и замер Коры: проход по токенам потока.

Учёба: каждый токен предсказывается ДО обновления (честная онлайновая
потеря), затем получает шаг весов. Замер живой (quick_losses) — та же
сэмплированная оценка без учёбы: дёшево, для строки состояния и доли в
смеси. Замер честный (losses) — вероятности по ПОЛНОМУ словарю опыта:
дороже, поэтому только для измерений (scripts/bench_neuro.py).

Кирпичики: uniform_table (словарь -> номера пропорционально частоте),
negatives (таблица, цель -> соперники и их q), learn (кора, номера,
словарь -> сумма потерь; веса обновлены), quick_losses (кора, номера ->
сэмплированная потеря каждого), losses (кора, номера -> −ln P каждого по
полному словарю).
"""
from __future__ import annotations

from math import log
from typing import List, Sequence

from .net import Neuro

SMOOTH = 1e-6      # страховка от нуля при полном замере (неслышанное слово и так имеет частоту)


def uniform_table(vocab, cache: Optional[list] = None) -> List[int]:
    """Номера пропорционально частоте (откуда берутся соперники — как и априорная частота).

    cache = [таблица, total на момент сборки]: пересобирается, когда опыт вырос на треть.
    """
    if cache is not None and cache and vocab.total <= cache[1] * 1.3:
        return cache[0]
    table = [word for word, n in sorted(vocab.counts().items()) for _ in range(n)]
    if cache is not None:
        cache[:] = [table, vocab.total]
    return table


def negatives(rng, table: List[int], vocab, target: int, count: int):
    """k соперников из таблицы частот (не равных цели) и их q — априорная доля."""
    size = len(table)
    out: List[int] = []
    qs: List[float] = []
    while len(out) < count:
        pick = table[rng.randrange(size)]
        if pick != target:
            out.append(pick)
            qs.append(vocab.smooth(pick))
    return out, qs


def learn(net: Neuro, ids: Sequence[int], vocab, lead: Sequence[int] = (),
          count: int = 32, cache: Optional[list] = None) -> float:
    """Учесть номера (каждый предсказан ДО обновления). -> сумма −ln P."""
    ctx = list(lead)[-net.span:]
    rng = net.rng
    table = uniform_table(vocab, cache)
    total = 0.0
    for sym in ids:
        negs, qs = negatives(rng, table, vocab, sym, count)
        total += net.step(ctx, sym, negs, qs, vocab)
        ctx = (ctx + [sym])[-net.span:]
    return total


def quick_losses(net: Neuro, ids: Sequence[int], vocab, lead: Sequence[int] = (),
                 count: int = 32, cache: Optional[list] = None) -> List[float]:
    """Сэмплированная потеря каждого номера после lead (без учёбы)."""
    ctx = list(lead)[-net.span:]
    rng = net.rng
    table = uniform_table(vocab, cache)
    out = []
    for sym in ids:
        negs, qs = negatives(rng, table, vocab, sym, count)
        out.append(net.step(ctx, sym, negs, qs, vocab, learn=False))
        ctx = (ctx + [sym])[-net.span:]
    return out


def losses(net: Neuro, ids: Sequence[int], vocab, lead: Sequence[int] = ()) -> List[float]:
        """−ln P каждого номера после lead (без учёбы), softmax по всему словарю опыта.

        Слово, которого не было в опыте, получает ровно априорную частоту
        (у него нет вектора — отклонение ноль): поэтому до учёбы потеря
        равна частотной базе, и замер показывает только наученное.
        """
        ctx = list(lead)[-net.span:]
        counted = sorted(vocab.counts().keys() | set(ids))   # слова опыта + слова замера
        place = {word: at for at, word in enumerate(counted)}
        smooth = SMOOTH
        out = []
        for sym in ids:
            probs = net.probs(ctx, counted, vocab)
            model = probs[place[sym]] if sym in place else 0.0
            out.append(-log((1.0 - smooth) * model + smooth * vocab.smooth(sym)))
            ctx = (ctx + [sym])[-net.span:]
        return out


def cands_rest(ctx, target: int, propose, vocab):
    """Кандидаты продолжения (предложены другими взглядами) и масса «остального»."""
    cands = list(dict.fromkeys(propose(ctx, target)))
    rest = max(1e-9, 1.0 - sum(map(vocab.freq, cands)))
    return cands, rest


def learn_cands(net: Neuro, ids: Sequence[int], vocab, lead: Sequence[int], propose,
                cache: Optional[list] = None) -> float:
    """Учесть номера softmax по кандидатам ∪ «остальное» (каждый предсказан ДО обновления)."""
    ctx = list(lead)[-net.span:]
    total = 0.0
    for sym in ids:
        cands, rest = cands_rest(ctx, sym, propose, vocab)
        total += net.step_cands(ctx, sym, cands, rest, vocab)
        ctx = (ctx + [sym])[-net.span:]
    return total


def losses_cands(net: Neuro, ids: Sequence[int], vocab, lead: Sequence[int], propose) -> List[float]:
    """Потеря каждого номера по кандидатам ∪ «остальное» (без учёбы)."""
    ctx = list(lead)[-net.span:]
    out = []
    for sym in ids:
        cands, rest = cands_rest(ctx, sym, propose, vocab)
        out.append(net.step_cands(ctx, sym, cands, rest, vocab, learn=False))
        ctx = (ctx + [sym])[-net.span:]
    return out
