# -*- coding: utf-8 -*-
"""Свои слова Коры: модель предлагает продолжения СВОИМИ выходными векторами.

Зачем (этап 489): прежде Кора оценивала только кандидаты, предложенные
счётом и весами, и её потолок был памятью этих взглядов — 41% целей обучения
вне кандидатов получал лишь отрицательный градиент. Теперь у каждого слова
словаря есть выходной вектор U_w, и после контекста модель сама называет
слова с наибольшим логитом «частота + U_w·h» по ВСЕМУ словарю.

Арифметика: выходные векторы лежат СТОЛБЦАМИ (pack.cols) — столбец i хранит
поле i всех слов. Тогда произведение «слова × h» — d умножений столбца на
скаляр h_i и d сложений (C-операции над большими целыми), а не по одному
скалярному произведению на слово. Поле h перед умножением сдвигается на
SHIFT битов: произведение поля на скаляр не переливается через 63 бита.
Масштабы: U — 2^(B+G), поле h — 2^B, после сдвига — 2^(B−SHIFT); произведение
— 2^(2B+G−SHIFT), откуда INV.

Таблица (matrix): АКТИВНЫЙ набор — слова с ненулевым вектором плюс 512 самых
частых (соперники даже без вектора); остальные номера соревнуются частотой
(их масса — tail). Слова сортированы; плоская таблица (строка = слово) и
столбцы кэшируются на коре. После шага весов плоская таблица обновляется
только по затронутым словам (Neuro.touched), столбцы пересобираются раз в
EVERY шагов; для точного замера (fresh=True) — сразу. «Горячие» слова
(с наибольшим логитом) пересчитываются по плоской таблице точно (exact).

Вход — кора, контекст, словарь; выход — список номеров слов (топ по логиту)
и потеря цели по «своим» кандидатам; функция — собственное предложение слов
и мерка его покрытия (доля целей, попавших в свой топ). Полный softmax по
всему словарю — full.py.

Кирпичики: matrix (кора, словарь, fresh -> слова, столбцы, частоты, плоско, срезы, tail),
_build (словарь -> таблица целиком),
scores (h, столбцы -> упакованные отклонения логитов всех слов), exact
(h, плоско, слово -> точное отклонение), suggest (кора, контекст, словарь ->
топ слов), losses_own (кора, номера -> потери по своим кандидатам и доля
целей в своём топе).
"""
from __future__ import annotations

import heapq
from array import array
from math import sumprod
from typing import List, Optional, Sequence

from . import pack

SHIFT = 12                                      # снятых битов поля h перед умножением на столбец
INV = 1.0 / (1 << (2 * pack.B + pack.G - SHIFT))   # поле произведения -> отклонение логита
EXACT = 1.0 / (1 << pack.Q)                     # U·h без сдвига -> отклонение (как в net._logits)
EVERY = 16                                      # шагов весов между пересборками столбцов
TOP_KEEP = 8                                    # частых слов в списке «своих» всегда (страховка)
ACTIVE_TOP = 512                                # частых слов всегда в активном наборе (соперники даже без вектора)
NEW = 64                                        # столько новых слов с вектором — повод пересобрать таблицу


def _build(net, vocab, known) -> tuple:
    """Собрать таблицу целиком: активные слова (с ненулевым вектором + ACTIVE_TOP частых), их столбцы,
    частоты, плоско, места, шаг столбцов, вещественные срезы, масса остальных номеров (tail).

    Слова без вектора конкурируют частотой: их масса входит в tail, а вектор
    рождается, когда слово становится целью (оно всегда в списке обучения)."""
    d = net.d
    active = {word for word, vec in net.out.items() if vec} | set(vocab.top(ACTIVE_TOP))
    words = sorted(active)
    flat = array('q')
    for word in words:
        flat.extend(pack.unpack(net.out.get(word, 0), d))
    priors = array('d', (vocab.log_prior(word) for word in words))
    place = {word: at for at, word in enumerate(words)}
    scale = vocab.total + 0.5 * vocab.size()
    tail = sum(count + 0.5 for word, count in known.items() if word not in active) + 0.5 * (vocab.size() - len(known))
    net.touched.clear()
    net._mx = (words, pack.cols(flat, d), priors, flat, place, vocab.total, net.steps,
               [array('d', flat[i::d]) for i in range(d)], tail / scale)
    return net._mx


def _view(mx: tuple):
    """Кэш -> (слова, столбцы, частоты, плоско, вещественные срезы, масса номеров без встреч)."""
    return mx[0], mx[1], mx[2], mx[3], mx[7], mx[8]


def matrix(net, vocab, fresh: bool = False):
    """Слова, столбцы, априорные логиты, плоская таблица, вещественные срезы, tail (кэш на коре).

    Затронутые слова обновляются в плоской таблице сразу; столбцы (и сам
    набор активных слов) пересобираются раз в EVERY шагов, при fresh — сразу,
    при росте числа слов с вектором на NEW — тоже."""
    known = vocab.counts()
    found = getattr(net, "_mx", None)
    if found is None or found[5] != vocab.total or len(net.out) - len(found[4]) > NEW:
        return _view(_build(net, vocab, known))
    words, cols, priors, flat, place, _, at, flatT, tail = found
    d = net.d
    for word in net.touched:                           # затронутые слова — в плоскую таблицу сразу
        row = place.get(word)
        if row is not None:
            flat[row * d:(row + 1) * d] = pack.unpack(net.out[word], d)
    net.touched.clear()
    if fresh or net.steps - at >= EVERY:
        return _view(_build(net, vocab, known))
    return words, cols, priors, flat, flatT, tail


def scores(harr, cols: Sequence[int]) -> int:
    """Упакованный счёт отклонений логитов всех слов: Σ_i h_i·столбец_i (h_i — со сдвигом SHIFT)."""
    acc = 0
    for h, col in zip(harr, cols):
        if h:
            acc += (h >> SHIFT) * col
    return acc


def exact(harr, flat, d: int, at: int) -> float:
    """Точное отклонение логита слова at (строка плоской таблицы) — без сдвига и запаздывания."""
    return sumprod(flat[at * d:(at + 1) * d], harr) * EXACT


def suggest(net, ctx, vocab, classes=None, limit: int = 40, extra: Sequence[int] = (),
             fresh: bool = True, carry: bool = False) -> List[int]:
    """Слова-кандидаты продолжения: топ limit по логиту «частота + U_w·h» по всему словарю, затем extra
    (fresh=False — столбцы могут отставать на EVERY шагов: так дешевле во время учёбы).
    Память состояния (этап 493): carry=True — по несомому состоянию коры (внутри прохода
    учёбы), иначе прогревается самим контекстом — ответ зависит только от ctx."""
    if not carry:
        net.warm(ctx, vocab, classes)
    words, cols, priors, flat, _, _ = matrix(net, vocab, fresh=fresh)
    feats = net._feats(ctx, vocab, classes)
    harr = net._activate(net._sum(feats)[0])[0]
    lanes = pack.unpack(scores(harr, cols), len(words))
    cap = net.dev_max
    keys = [p + (min(cap, max(-cap, lane * INV))) for p, lane in zip(priors, lanes)]
    order = heapq.nlargest(limit, zip(keys, range(len(keys))))
    picked = [words[at] for _, at in order]
    return picked + [word for word in extra if word not in picked]


def losses_own(net, ids: Sequence[int], vocab, lead: Sequence[int] = (), classes=None,
               limit: int = 40, hits: Optional[List[bool]] = None, carry: bool = False) -> List[float]:
    """Потеря каждого номера по «своим» кандидатам ∪ «остальное» (без учёбы; цель не подглядывается).

    hits — необязательный список: в него пишется, была ли цель в своём топе
    (покрытие собственного предложения модели). Честная потеря по всему
    словарю — full.losses_full; эта — для сравнения со старой меркой по
    чужим кандидатам (train.losses_cands). carry — продолжить память состояния
    коры (иначе она прогревается на предыстории lead; этап 493).
    """
    if not carry:
        net.warm(lead, vocab, classes)
    ctx = list(lead)[-net.span:]
    keep = vocab.top(TOP_KEEP)
    out: List[float] = []
    for sym in ids:
        own = suggest(net, ctx, vocab, classes, limit, keep, carry=carry)
        if hits is not None:
            hits.append(sym in own)
        rest = max(1e-9, 1.0 - sum(map(vocab.freq, own)))
        out.append(net.step_cands(ctx, sym, own, rest, vocab, classes, learn=False))
        ctx = (ctx + [sym])[-net.span:]
    return out
