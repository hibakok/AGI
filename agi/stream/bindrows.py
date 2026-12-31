# -*- coding: utf-8 -*-
"""Строки файла связей: память «слова, сказанные вместе» <-> данные (вынесено из bindings.py
этапом 519 — потолок 500 строк методики). Формат описан в bindstore.py.

Кирпичики: rows_of (память -> [голова, строки пар]), load_rows (данные -> память,
-> сколько пар), read_pair (одна строка -> пара в памяти; битая пропускается).
"""
from __future__ import annotations

from .bindings import PRUNE_EVERY, Pair


def rows_of(b) -> list:
    """Память как данные файла: [голова, строки пар]."""
    with b._lock:
        head = [b.serial, b.heard, b.born, b.taught, b.asked, b.answered,
                b.functions.heard, b.functions.rows(),
                [[word, [[one, value] for one, value in bucket.items()]]
                 for word, bucket in b._klass.items()]]
        rows = [[p.count, p.serial, p.a, p.b, list(p.ctx.items()),
                 [[one, list(forms.items())] for one, forms in p.forms.items()], list(p.quote),
                 int(p.close)]
                for p in b._pairs.values()]
    return [head, rows]

def load_rows(b, data) -> int:
    """Прочитать память из данных файла (чужой формат — пустая). -> сколько пар прочитано."""
    if not isinstance(data, list) or len(data) != 2 or not isinstance(data[0], list):
        return 0
    head, rows = data
    try:
        b.serial, b.heard, b.born = int(head[0]), int(head[1]), int(head[2])
        b.taught, b.asked, b.answered = int(head[3]), int(head[4]), int(head[5])
        b.functions.heard = int(head[6])
    except (TypeError, ValueError, IndexError):
        return 0
    b.functions.load(head[7] if len(head) > 7 else [])
    b._klass = {}
    for row in head[8] if len(head) > 8 and isinstance(head[8], list) else []:
        try:
            b._klass[str(row[0])] = {str(one): float(value) for one, value in row[1]}
        except (TypeError, ValueError, IndexError):
            continue
    b._pairs, b._by_stem = {}, {}
    for row in rows if isinstance(rows, list) else []:
        read_pair(b, row)
    b.born = max(b.born, len(b._pairs))
    b._prune_at = b.born + PRUNE_EVERY
    b.touched = 0
    return len(b._pairs)

def read_pair(b, row) -> None:
    """Прочитать одну строку пары; битая строка пропускается."""
    try:
        pair = Pair(str(row[2]), str(row[3]))
        pair.count, pair.serial = int(row[0]), int(row[1])
        pair.ctx = {str(one): int(count) for one, count in row[4]}
        pair.forms = {str(one): {str(word): int(count) for word, count in forms}
                      for one, forms in row[5]}
        pair.quote = tuple(str(word) for word in row[6])
        pair.close = len(row) > 7 and bool(int(row[7]))
    except (TypeError, ValueError, IndexError):
        return
    pk = (pair.a, pair.b)
    b._pairs[pk] = pair
    b._by_stem.setdefault(pair.a, []).append(pk)
    b._by_stem.setdefault(pair.b, []).append(pk)
