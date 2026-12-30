# -*- coding: utf-8 -*-
"""Обучение и замер Коры: проход по токенам потока.

Учёба: каждый токен предсказывается ДО обновления (честная онлайновая
потеря), затем получает шаг весов. Замер живой (losses_cands) — по
кандидатам ∪ «остальное», как учится живая Кора; замер по полному словарю
(losses) — дороже, только для измерений (scripts/bench_stream.py).
Классы слов (classes) — необязательный аргумент: без них признаки классов
просто отсутствуют.

Память состояния (этап 493): каждый проход начинается с состояния после
предыстории lead (прогрев без учёбы), если carry=False; carry=True — проход
продолжает состояние, оставшееся в коре (сон несёт состояние через соседние
окна истории, а замер ДО учёбы и сама учёба отправляются от одного состояния).

Кирпичики: uniform_table (словарь -> номера пропорционально частоте),
negatives (таблица, цель -> соперники и их q), learn (кора, номера, словарь,
классы -> сумма потерь; веса обновлены), quick_losses (кора, номера ->
сэмплированная потеря каждого), losses (кора, номера -> −ln P каждого по
полному словарю), cands_rest (контекст, цель, предлагатель -> кандидаты и
масса «остального»), learn_cands (учёба по кандидатам), losses_cands (потеря
по кандидатам).
"""
from __future__ import annotations

from math import log as math_log
from typing import List, Optional, Sequence

from .net import Neuro
from .suggest import suggest

OWN = 40             # своих топ-слов модели в списке обучения (этап 489; 0 — прежний список с целью)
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


def _start(net: Neuro, lead: Sequence[int], vocab, classes, carry: bool) -> None:
    """Состояние на входе прохода: после предыстории (прогрев без учёбы) либо оставшееся в коре (carry)."""
    if not carry:
        net.warm(lead, vocab, classes)


def learn(net: Neuro, ids: Sequence[int], vocab, lead: Sequence[int] = (),
          count: int = 32, cache: Optional[list] = None, classes=None, carry: bool = False) -> float:
    """Учесть номера (каждый предсказан ДО обновления) сэмплированным softmax. -> сумма −ln P."""
    _start(net, lead, vocab, classes, carry)
    ctx = list(lead)[-net.span:]
    rng = net.rng
    table = uniform_table(vocab, cache)
    total = 0.0
    for sym in ids:
        negs, qs = negatives(rng, table, vocab, sym, count)
        total += net.step(ctx, sym, negs, qs, vocab, classes)
        ctx = (ctx + [sym])[-net.span:]
    return total


def quick_losses(net: Neuro, ids: Sequence[int], vocab, lead: Sequence[int] = (),
                 count: int = 32, cache: Optional[list] = None, classes=None,
                 carry: bool = False) -> List[float]:
    """Сэмплированная потеря каждого номера после lead (без учёбы)."""
    _start(net, lead, vocab, classes, carry)
    ctx = list(lead)[-net.span:]
    rng = net.rng
    table = uniform_table(vocab, cache)
    out = []
    for sym in ids:
        negs, qs = negatives(rng, table, vocab, sym, count)
        out.append(net.step(ctx, sym, negs, qs, vocab, classes, learn=False))
        ctx = (ctx + [sym])[-net.span:]
    return out


def losses(net: Neuro, ids: Sequence[int], vocab, lead: Sequence[int] = (),
           classes=None, carry: bool = False) -> List[float]:
    """−ln P каждого номера после lead (без учёбы), softmax по всему словарю опыта.

    Слово, которого не было в опыте, получает ровно априорную частоту
    (у него нулевой вектор — отклонение ноль): поэтому до учёбы потеря
    равна частотной базе, и замер показывает только наученное.
    """
    _start(net, lead, vocab, classes, carry)
    ctx = list(lead)[-net.span:]
    counted = sorted(vocab.counts().keys() | set(ids))   # слова опыта + слова замера
    place = {word: at for at, word in enumerate(counted)}
    smooth = SMOOTH
    out = []
    for sym in ids:
        probs = net.probs(ctx, counted, vocab, classes)   # память состояния прогревается самим ctx
        model = probs[place[sym]] if sym in place else 0.0
        out.append(-math_log((1.0 - smooth) * model + smooth * vocab.smooth(sym)))
        ctx = (ctx + [sym])[-net.span:]
    return out


def cands_rest(ctx, target: int, propose, vocab, learn: bool = False):
    """Кандидаты продолжения (предложены другими взглядами) и масса «остального».

    При learn=True цель — всегда в списке (этап 489): прежде 41% целей были
    вне чужих кандидатов и получали только отрицательный градиент; замер
    (learn=False) честен — цель не подглядывается."""
    cands = list(dict.fromkeys(propose(ctx, target)))
    if learn and target not in cands:
        cands.append(target)
    rest = max(1e-9, 1.0 - sum(map(vocab.freq, cands)))
    return cands, rest


def cands_mixed(net, ctx, target: int, propose, vocab, classes, own: int) -> list:
    """Кандидаты обучения: СВОИ топ-own слов модели (трудные соперники — их она переоценивает) + чужие
    кандидаты + цель + частые (этап 489). Без own — прежний список с целью."""
    cands = list(propose(ctx, target)) if propose is not None else []
    if own:
        cands += suggest(net, ctx, vocab, classes, own, vocab.top(8), fresh=False, carry=True)   # во время учёбы столбцы могут отставать; состояние — несомое
    if target not in cands:
        cands.append(target)                        # цель — всегда в списке обучения
    return list(dict.fromkeys(cands))


def learn_cands(net: Neuro, ids: Sequence[int], vocab, lead: Sequence[int], propose,
                cache: Optional[list] = None, classes=None, own: int = OWN, carry: bool = False) -> float:
    """Учесть номера softmax по кандидатам ∪ «остальное» (каждый предсказан ДО обновления; цель — в списке;
    own > 0 — в списке и свои топ-own слов модели, смотрите cands_mixed)."""
    _start(net, lead, vocab, classes, carry)
    ctx = list(lead)[-net.span:]
    total = 0.0
    for sym in ids:
        cands = cands_mixed(net, ctx, sym, propose, vocab, classes, own)
        rest = max(1e-9, 1.0 - sum(map(vocab.freq, cands)))
        total += net.step_cands(ctx, sym, cands, rest, vocab, classes)
        ctx = (ctx + [sym])[-net.span:]
    return total


def losses_cands(net: Neuro, ids: Sequence[int], vocab, lead: Sequence[int], propose,
                 classes=None, carry: bool = False) -> List[float]:
    """Потеря каждого номера по кандидатам ∪ «остальное» (без учёбы)."""
    _start(net, lead, vocab, classes, carry)
    ctx = list(lead)[-net.span:]
    out = []
    for sym in ids:
        cands, rest = cands_rest(ctx, sym, propose, vocab)
        out.append(net.step_cands(ctx, sym, cands, rest, vocab, classes, learn=False))
        ctx = (ctx + [sym])[-net.span:]
    return out
