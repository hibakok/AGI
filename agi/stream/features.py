# -*- coding: utf-8 -*-
"""Признаки контекста Потока: последние токены -> ключи признаков «Весов».

Признак — целое число (ключ). Контекст — список номеров, последний токен в
конце. Признаки смотрят на контекст с разных сторон, и каждый получает свой
обучаемый вес: слово, пропуски (слово 2 и 3 назад — дальняя зависимость),
точные пары и тройки соседних слов (этап 484: прежний запрет «точные
n-граммы вредят» был артефактом ошибочного замера на чужом документе; на
продолжении потока они дают ~6%), голова фразы (первый токен после
служебного маркера или точки — предмет длинного вопроса), суффиксы двух
последних слов (морфология), классы слов (classes.py) и их пары.
Бесполезный признак отсыхает: его вес учится к нулю.

Память разговора (этап 517): последнее слово прошлого ответа (21), первое слово
прошлой фразы (22) и пара «прошлое слово + голова текущего вопроса» (24) — так
взгляд, который обобщает по признакам, отвечает на уточнение («а цвет?») по разговору.

Кирпичики: suffix (слово -> номер суффикса), head_of (контекст -> голова
фразы), previous (контекст -> прошлое слово ответа, головы прошлой и текущей фразы),
featurize (контекст, словарь, классы -> ключи), HEAD_SCAN (глубина взгляда назад).
"""
from __future__ import annotations

import zlib
from typing import List, Optional, Sequence, Tuple

from .tokens import RESERVED, USER_ID

MASK = (1 << 61) - 1
MULT = 1000003
HEAD_SCAN = 32        # как далеко назад смотрит голова фразы
SUFFIX = 3            # длина суффикса-признака


def suffix(word: Optional[str]) -> int:
    """Суффикс слова (последние 3 знака) -> номер; короткого или чужого — 0."""
    if not word or len(word) <= SUFFIX:
        return 0
    return zlib.crc32(word[-SUFFIX:].encode("utf-8")) & 0xFFFFF


def _key(kind: int, *ids: int) -> int:
    """Ключ признака из рода и номеров (61-битное хэш-смешивание)."""
    key = kind
    for one in ids:
        key = (key * MULT + one + 1) & MASK
    return key


def head_of(ctx: Sequence[int], marks) -> int:
    """Голова фразы: первый токен после ближайшего маркера в последних HEAD_SCAN."""
    for at in range(len(ctx) - 1, max(-1, len(ctx) - 1 - HEAD_SCAN), -1):
        if ctx[at] in marks:
            return ctx[at + 1] if at + 1 < len(ctx) else 0
    return 0


def previous(ctx: Sequence[int]) -> Tuple[int, int, int]:
    """Память разговора (этап 517): (последнее слово прошлого ответа, первое слово прошлой фразы,
    первое слово текущей фразы).

    Нули — памяти нет (контекст одной фразы). Служебные номера словом не считаются."""
    if USER_ID not in ctx[:-1]:
        return 0, 0, 0
    at = len(ctx) - 1 - ctx[::-1].index(USER_ID)      # маркер ТЕКУЩЕЙ фразы
    before = ctx[:at]
    head = last = 0
    for pos, one in enumerate(before):
        if one == USER_ID and pos + 1 < len(before):
            head = before[pos + 1]                # первое слово последней перед текущей фразы
        elif one >= len(RESERVED):
            last = one                             # последнее слово перед текущей фразей — из прошлого ответа
    return last, head, ctx[at + 1] if at + 1 < len(ctx) and ctx[at + 1] >= len(RESERVED) else 0


def featurize(ctx: Sequence[int], vocab, classes) -> List[int]:
    """Ключи признаков контекста ctx (последний токен — в конце)."""
    if not ctx:
        return []
    w1 = ctx[-1]
    w2 = ctx[-2] if len(ctx) > 1 else 0
    w3 = ctx[-3] if len(ctx) > 2 else 0
    keys = [_key(1, w1)]
    if w2:
        keys.append(_key(2, w2))
        keys.append(_key(4, w1, w2))      # точная триграмма: пара слов -> продолжение (этап 484:
        if w3:                           # честный замер продолжения показал — помогает, а не вредит)
            keys.append(_key(3, w3))
            keys.append(_key(13, w1, w2, w3))
    head = head_of(ctx, vocab.sentence_marks())
    if head and head != w1 and head != w2:
        keys.append(_key(9, head))
    last, prev_head, cur_head = previous(ctx)   # этап 517: память разговора — прошлое слово ответа, головы прошлой и текущей фраз
    if last:
        keys.append(_key(21, last))
        if cur_head:
            keys.append(_key(24, last, cur_head))     # «что было сказано + о чём спросили» — уточняющий вопрос
    if prev_head:
        keys.append(_key(22, prev_head))
    s1 = suffix(vocab.word_of(w1))
    s2 = suffix(vocab.word_of(w2)) if w2 else 0
    if s1:
        keys.append(_key(5, s1))
        if s2:
            keys += [_key(6, s2), _key(56, s1, s2)]
    c1 = classes.of(w1) if classes is not None else -1
    c2 = classes.of(w2) if classes is not None and w2 else -1
    if c1 >= 0:
        keys.append(-_key(7, c1))          # классы — отрицательные ключи:
        if c2 >= 0:                        # пересчёт классов забывает их скопом
            keys += [-_key(78, c1, c2), -_key(79, c1, w2)]
    if c2 >= 0:
        keys.append(-_key(8, c2))
    return keys
