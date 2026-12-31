# -*- coding: utf-8 -*-
"""Текст -> предметы опыта.

Предмет — строка с префиксом рода:
- «w:слово» — слово целиком (в нижнем регистре) или число;
- «e:.», «e:?», «e:!», «e:…» — знак конца предложения (ум сам учится, что после
  вопроса бывает ответ; никакого списка вопросительных слов нет);
- «g:^кни» — кусочек слова из 4 символов с границами «^» (начало) и «$» (конец).
  Кусочки дают похожесть форм без словарей: «книга», «книги», «книгу» делят
  «^кни» и «ниг», поэтому опыт одной формы помогает другим.

Кирпичики: words(text) -> слова; tokens(text) -> список пар (предмет, род) в
порядке текста; grams(word, n) -> кусочки слова; plain(item) -> предмет без
префикса; join(items) -> текст из предметов (знак конца пишется слитно).
"""
from __future__ import annotations

import re
from typing import List, Tuple

_TOK = re.compile(r"([^\W\d_]+|\d+)|([.?!…])", re.UNICODE)


def words(text: str) -> List[str]:
    """Слова и числа текста в нижнем регистре, в порядке появления."""
    return [m.group(1).lower() for m in _TOK.finditer(text) if m.group(1)]


def tokens(text: str) -> List[Tuple[str, str]]:
    """Предметы текста в порядке появления: (предмет, род), род — 'w' или 'e'."""
    out = []
    for m in _TOK.finditer(text):
        if m.group(1):
            out.append(("w:" + m.group(1).lower(), "w"))
        else:
            out.append(("e:" + m.group(2), "e"))
    return out


def grams(word: str, n: int = 4) -> List[str]:
    """Кусочки слова (предмет 'w:...') длиной n и n-1 с границами. Начало слова
    устойчивее окончания («дышат» и «дышит» делят «^ды», «^дыш», «дыш»), поэтому
    кусочки короче на один символ тоже входят. Короткое слово даёт один кусочек —
    себя целиком с границами."""
    body = "^" + word[2:] + "$"
    out = set()
    for size in (n - 1, n):
        if len(body) <= size:
            out.add("g:" + body)
        else:
            out.update("g:" + body[i:i + size] for i in range(len(body) - size + 1))
    return sorted(out)


def plain(item: str) -> str:
    """Предмет без префикса рода: 'w:кот' -> 'кот', 'e:?' -> '?', 'g:^кот' -> 'кот'."""
    if item.startswith("w:") or item.startswith("e:"):
        return item[2:]
    if item.startswith("g:"):
        return item[2:].strip("^$")
    return item


def join(items: List[str]) -> str:
    """Текст из предметов: слова через пробел, знак конца — слитно с предыдущим."""
    out = ""
    for item in items:
        if item.startswith("e:"):
            out += item[2:]
        else:
            out = (out + " " if out else "") + plain(item)
    return out
