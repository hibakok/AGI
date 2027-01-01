# -*- coding: utf-8 -*-
"""Фраза как ОДИН предмет: голограмма позиций и мягкие коды слов (этап 543).

Раньше ум хранил фразу «мешком» предметов. Голограмма связывает каждое слово с
его позицией сдвигом (hshift.bind) и собирает связи поразрядным ИЛИ. Тогда:
- слово читается обратно по номеру позиции (unbind + поиск ближайшего в словаре);
- две фразы похожи, если совпадают слова на тех же местах — мера различает и
  состав, и порядок слов (замер: общие 2/3 слов — 0,667, чужая фраза — 0,010,
  та же фраза со сдвигом порядка — 0,000).

Мягкий код слова — его собственный код плюс прореженный код КОНТЕКСТА: с какими
словами оно встречалось в утверждениях. Слова с общими соседями получают общие
разряды контекста и становятся похожими — это похожесть по смыслу, выученная
только из опыта, без словарей. Частый сосед (встречался много раз) вносит
меньше разрядов: слово, которое бывает рядом со всеми, ничего не говорит о
сходстве (урок структуры связей, этап 532).

Кирпичики (вход -> выход):
- Phrases.value(item) -> прореженный код предмета (32 разряда) для связки;
- Phrases.encode(items, soft=None) -> голограмма фразы; Phrases.at(holo, i) ->
  образец слова на позиции i; Phrases.word_at(holo, i, pool) -> (номер, похожесть);
- Soft.learn(words, degree) — слова одной фразы учат контекст друг друга;
- Soft.code(item) -> мягкий код; Soft.shared(a, b) -> число общих разрядов контекста.
"""
from __future__ import annotations

from typing import Callable, Dict, Iterable, Optional, Sequence, Tuple

from . import bits, hshift, text
from .lexicon import Lexicon

CTX_BITS = 2          # разрядов соседа в контексте слова (редкий сосед); для «вероятно» нужно >= 3, то есть ДВА общих свидетеля
CTX_CAP = 64          # потолок контекста слова: дальше прореживается
SOFT_CTX = 24         # сколько разрядов контекста входит в мягкий код


class Phrases:
    """Голограммы фраз над словарём ума."""

    def __init__(self, lex: Lexicon) -> None:
        self.lex = lex
        self._values: Dict[int, int] = {}

    def value(self, item: int) -> int:
        """Прореженный код предмета для связки (считается один раз и помнится)."""
        found = self._values.get(item)
        if found is None:
            found = bits.thin(self.lex.code_of(item), hshift.VALUE_BITS)
            self._values[item] = found
        return found

    def encode(self, items: Sequence[int], soft: Optional[Dict[int, int]] = None) -> int:
        """Голограмма фразы: слово на позиции i связано со сдвигом i·STEP."""
        return hshift.gather(hshift.bind(soft[i] if soft and i in soft else self.value(i), pos * hshift.STEP)
                             for pos, i in enumerate(items[:63]))

    def at(self, holo: int, pos: int) -> int:
        """Образец слова на позиции pos (развязка позиции)."""
        return hshift.unbind(holo, pos * hshift.STEP)

    def word_at(self, holo: int, pos: int, pool: Iterable[int]) -> Tuple[int, float]:
        """Слово на позиции pos: ближайший предмет пула к образцу — (номер, похожесть)."""
        return bits.cleanup(self.at(holo, pos), [self.lex.code_of(i) for i in pool])

    def like(self, a: int, b: int) -> float:
        """Похожесть двух фраз по голограммам."""
        return hshift.like(a, b)


def _bits_for(degree: int) -> int:
    """Сколько разрядов сосед вносит в контекст по числу своих встреч."""
    if degree < 8:
        return CTX_BITS
    if degree < 32:
        return 1
    return 0


class Soft:
    """Мягкие коды слов: свой код + код контекста из опыта."""

    def __init__(self, lex: Lexicon) -> None:
        self.lex = lex
        self.ctx: Dict[int, int] = {}
        self._thin: Dict[Tuple[int, int], int] = {}
        self._heads: Dict[int, List[int]] = {}

    def _part(self, item: int, k: int) -> int:
        """Прореженный код предмета до k разрядов (помнится)."""
        key = (item, k)
        found = self._thin.get(key)
        if found is None:
            found = bits.thin(self.lex.code_of(item), k)
            self._thin[key] = found
        return found

    def learn(self, words: Sequence[int], degree: Callable[[int], int]) -> None:
        """Слова одной фразы (без повторов) учат контекст друг друга."""
        unique = sorted(set(words))
        if len(unique) < 2 or len(unique) > 24:
            return
        parts = [(w, self._part(self.family(w), _bits_for(degree(w)))) for w in unique]   # свидетель — семья соседа, не форма
        for w, _ in parts:
            add = 0
            for other, part in parts:
                if other != w:
                    add |= part
            if add:
                for item in [w] + self.heads(w):
                    ctx = self.ctx.get(item, 0) | add
                    self.ctx[item] = bits.thin(ctx, CTX_CAP) if bits.popcount(ctx) > CTX_CAP else ctx

    def family(self, item: int) -> int:
        """Семья слова — самое длинное из его начал (предмет-кусок «^…»; или само слово, если начал нет):
        «летает» и «летают» — одна семья «^лет», поэтому общий сосед считается один раз при любой форме."""
        heads = self.heads(item)
        if not heads:
            return item
        return max(heads, key=lambda head: len(text.plain(self.lex.name(head))))

    def heads(self, item: int) -> List[int]:
        """Начала слова («^пти», «^птиц») — предметы-куски, по которым формы одного слова узнают друг друга."""
        found = self._heads.get(item)
        if found is None:
            found = [self.lex.id(g) for g in text.grams(self.lex.name(item)) if g.startswith("g:^")]
            self._heads[item] = found
        return found

    def context(self, item: int) -> int:
        """Контекст слова вместе с контекстами его начал (формы слова делят соседей)."""
        out = self.ctx.get(item, 0)
        for head in self.heads(item):
            out |= self.ctx.get(head, 0)
        return out

    def shared(self, a: int, b: int) -> int:
        """Число общих разрядов контекста двух слов с учётом форм (0 — нет общих соседей)."""
        return bits.popcount(self.context(a) & self.context(b))

    def code(self, item: int) -> int:
        """Мягкий код: свой код и прореженный код контекста."""
        ctx = self.ctx.get(item)
        if not ctx:
            return self.lex.code_of(item)
        return self.lex.code_of(item) | self._part_of(ctx)

    def _part_of(self, ctx: int) -> int:
        """Прореженный код контекста (детерминированный для этого контекста)."""
        return bits.thin(ctx, SOFT_CTX) if bits.popcount(ctx) > SOFT_CTX else ctx
