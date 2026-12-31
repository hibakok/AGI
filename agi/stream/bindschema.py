# -*- coding: utf-8 -*-
"""Схемы связей: вывод по ОБЩЕМУ ПРИЗНАКУ — обобщение за пределами точных пар (этап 520).

Память связей (bindings.py) отвечает лишь тем, что слышала о самом предмете
вопроса. Схема делает шаг дальше: если предмет вопроса и другое слово делят
ОДИН признак («дельфины дышат лёгкими» и «киты дышат лёгкими»), они, вероятно,
одного класса, и другое знание о соседе («киты это звери») переносится на
предмет: «дельфины, вероятно, звери». Признак обязан быть СВОЙСТВЕННЫМ: он
связывает не больше CLASS_MAX слов (признак «это» или «это животное» есть у
всех и ничего не переносит) и не служебный.

Это та же аналогия, что у рукописной ветви (core/analogy.py), но без вписанных
отношений: классы растут из опыта связей. Ответ честно назван выводом, не фактом.

Вход — слова вопроса и разбор (множество ключей, тема, слово вопроса); выход —
Found с пометкой вывода или None. Кирпичик: analogy (вопрос -> вывод).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from .bindkeys import is_word, key, novel
from .bindings import Bindings, Found, Pair

CLASS_MAX = 8        # признак связывает не больше стольких слов — иначе он общий для всех
MARGIN = 1.5         # победитель обязан набрать во столько раз больше второго
MIN_SCORE = 1.0      # один перенос через свойственный признак
FOCUS_WEIGHT = 1.0   # слово вопроса стоит рядом со знанием соседа (допускается предлог между)
REASON = "по общему признаку с"


def analogy(b: Bindings, words: Sequence[str], qset: set, topic: set, focus: Optional[str],
            content: List[str]) -> Optional[Found]:
    """Вопрос без точного ответа -> вывод по общему признаку или None (опыта или соперники равны)."""
    votes: Dict[str, Tuple[float, Pair, str, str, Pair]] = {}
    for subject in topic:
        for pk in b._by_stem.get(subject, ()):
            pair = b._pairs[pk]
            feature = pair.b if pair.a == subject else pair.a
            if feature in qset or b.functions.is_function(feature):
                continue             # признак из вопроса или служебный — класс не строит
            side = _side(pair, subject, feature)
            if not _touch(pair, subject, feature):
                continue             # признак предмета — слово ВПЛОБНУЮ к нему («дельфины дышат»);
                                     # «дельфины … лёгкими» — не признак, между ними глагол
            mates = _mates(b, feature, side, pair, subject, feature) - {subject}
            mates = {one for one in mates if one not in qset}
            if not mates or len(mates) > CLASS_MAX:
                continue             # нет соседа по признаку, или признак общий для всех
            weight = 0.5 + 0.5 / len(mates)   # один сосед по признаку — 1,0; два — 0,75; восемь — 0,56
            for mate in mates:
                _vote(b, votes, mate, subject, feature, pair, qset, content, weight, focus)
    if not votes:
        return None
    ranked = sorted(((score, one, mate, feature, proof, source) for one, (score, source, feature, mate, proof) in votes.items()),
                    key=lambda item: -item[0])
    top = ranked[0]
    second = ranked[1][0] if len(ranked) > 1 else 0.0
    if top[0] < MIN_SCORE or top[0] < MARGIN * second:
        return None
    found = Found(b._text(top[5], (top[5].surface(top[1]) or top[1],)), top[5].quote, top[0], second)
    found.inferred = (top[2], top[3], top[4].quote)
    return found


def _side(pair: Pair, word: str, feature: str) -> int:
    """С какой стороны признака стоит слово в предложении пары: -1 — до, +1 — после."""
    keys = [key(one) for one in pair.quote if is_word(one)]
    at = keys.index(word) if word in keys else 0
    return -1 if at < keys.index(feature) else 1


def _near(pair: Pair, a: str, b: str) -> bool:
    """Стоят ли два слова в предложении пары не дальше чем через одно короткое слово («живут в океане»)."""
    keys = [key(one) if is_word(one) else None for one in pair.quote]
    for at, one in enumerate(keys):
        if one == a:
            for other in (at - 2, at - 1, at + 1, at + 2):
                if 0 <= other < len(keys) and keys[other] == b:
                    return True
    return False


def _touch(pair: Pair, a: str, b: str) -> bool:
    """Стоят ли два слова в предложении пары вплотную друг к другу."""
    keys = [key(one) if is_word(one) else None for one in pair.quote]
    for at, one in enumerate(keys):
        if one == a and ((at > 0 and keys[at - 1] == b) or (at + 1 < len(keys) and keys[at + 1] == b)):
            return True
    return False


def _mates(b: Bindings, feature: str, side: int, shared: Pair, subject: str, feature_key: str) -> set:
    """Слова с этим признаком, стоящие к нему с ТОЙ ЖЕ стороны, что и предмет вопроса.

    «дельфины дышат» и «киты дышат» — соседи (обо до признака); «дышат лёгкими» —
    объект признака, не сосед: иначе «дельфины» переносилось бы знание объекта.
    """
    out = set()
    for pk in b._by_stem.get(feature, ()):
        pair = b._pairs[pk]
        for one in (pair.a, pair.b):
            if one != feature and _touch(pair, one, feature) and _side(pair, one, feature) == side:
                out.add(one)
    return out


def _vote(b: Bindings, votes, mate: str, subject: str, feature: str, shared: Pair, qset: set,
          content: List[str], weight: float, focus: Optional[str] = None) -> None:
    """Знание соседа о другом — голос за перенос на предмет вопроса.

    Слово вопроса рядом со знанием соседа («где ЖИВУТ» и «киты живут В ОКЕАНЕ») —
    +FOCUS_WEIGHT: вопрос о месте не должен отвечаться «зверями».
    """
    if focus is not None and b.functions.is_function(focus):
        focus = None
    known = {pk for pk in b._pairs if subject in pk}   # что предмет вопроса уже знает о себе
    for pk in b._by_stem.get(mate, ()):
        pair = b._pairs[pk]
        one = pair.b if pair.a == mate else pair.a
        if one in qset or one in (mate, subject, feature) or b.functions.is_function(one):
            continue
        if any(one in pk2 for pk2 in known):
            continue             # о предмете это уже слышано — переносить нечего
        surface = pair.surface(one)
        if surface is None or not novel(surface, content):
            continue
        score = weight + 0.1 * min(pair.count, 5)
        if focus is not None and _near(pair, focus, one):
            score += FOCUS_WEIGHT
        hit = votes.get(one)
        if hit is None or score > hit[0]:
            votes[one] = (score, pair, feature, mate, shared)
