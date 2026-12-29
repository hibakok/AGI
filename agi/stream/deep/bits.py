# -*- coding: utf-8 -*-
"""Двоичные кирпичики Глубины: маски, упаковка и раскладка битов, решение о перевороте.

Вектор из n битов живёт в двух видах, и все переходы делают функции C:
- упакованный int: бит j — j-й бит (младший — нулевой); для таблиц выбора
  (lut.py) — n/8 байтов, восемь битов в байте;
- широкий (wide): байт на бит (0x01 — «плюс», 0x00 — «минус»); сложение
  широких целых считает голоса по каждой клетке отдельно.
Клетки по 16 бит — суммы двоичной матрицы (восемь клеток в 16 байтах).

Кирпичики: popcount (целое -> число единичных битов), wide (маска широкого
вектора), pack (широкие байты -> упакованный int), spread (int -> широкие
байты), cells16 (широкие байты -> int с клетками 16 бит), bits_of (int ->
номера единичных битов), decide (голоса, счёт, доля -> широкая маска
переворотов), ceil_share (n, доля -> порог голосов).
"""
from __future__ import annotations

from typing import List

from ..binary import popcount

LADDER = (0.0, 0.5, 0.65, 0.8, 0.9)   # пороги переворота, когда переворотов больше бюджета
_GE: dict = {}     # порог -> таблица translate «значение >= порога»
_LE: dict = {}     # порог -> таблица translate «значение <= порога»


def wide(n: int) -> int:
    """Широкая маска из n байтов по единице (маска клеток)."""
    return int.from_bytes(b"\x01" * n, "little")


def pack(wide_bytes: bytes) -> int:
    """Широкие байты 0/1 -> упакованный int: бит j равен j-му байту."""
    out = 0
    for c in range(8):
        out += (1 << c) * int.from_bytes(wide_bytes[c::8], "little")
    return out


def spread(packed: int, n: int) -> bytes:
    """Упакованный int -> широкие байты 0/1 длины n (кратно восьми)."""
    out = bytearray(n)
    size = n // 8
    for c in range(8):
        out[c::8] = ((packed >> c) & wide(size)).to_bytes(size, "little")
    return bytes(out)


def cells16(wide_bytes: bytes) -> int:
    """Широкие байты 0/1 -> int с клетками по 16 бит (единичный бит — младший)."""
    raw = bytearray(2 * len(wide_bytes))
    raw[0::2] = wide_bytes
    return int.from_bytes(raw, "little")


def wide16(value: int, n: int) -> bytes:
    """int с клетками 16 бит -> широкие байты 0/1 (младший байт каждой клетки)."""
    return value.to_bytes(2 * n, "little")[0::2]


def bits_of(packed: int) -> List[int]:
    """Номера единичных битов целого (возрастание)."""
    out = []
    while packed:
        low = packed & -packed
        out.append(low.bit_length() - 1)
        packed ^= low
    return out


def ceil_share(count: int, share: float) -> int:
    """Порог голосов: доля от count, округлённая вверх (минимум 1)."""
    value = int(share * count)
    if value < share * count:
        value += 1
    return max(1, value)


def decide(votes: int, n: int, count: int, share: float, weights: int,
           budget: int = 0) -> int:
    """Широкая маска переворотов строки битов (не больше budget битов за шаг).

    votes — широкое целое (байт на клетку): сколько раз голос «за» совпал с
    плюсом; count — сколько голосов было; weights — широкие биты строки
    (0x01 — плюс). Переворот: вес «плюс» переворачивается, когда голосов
    «за» больше доли share от всех (минус перевёрнутого знака), вес «минус» —
    когда их заметно меньше; иначе бит стоит.
    """
    raw = votes.to_bytes(n, "little")
    if not budget:
        return _mask(raw, n, count, share, weights)
    best, best_count = 0, n + 1
    for step in LADDER:
        mask = _mask(raw, n, count, max(step, share), weights)
        count_now = mask.bit_count()
        if count_now <= budget:
            return mask
        if count_now < best_count:
            best, best_count = mask, count_now
    return best      # порог на вершине лестницы: меньше переворотов, чем позволяет бюджет, нет


def _mask(raw: bytes, n: int, count: int, share: float, weights: int) -> int:
    """Маска одним порогом: вес «+1» — голосов «за» больше доли, «−1» — заметно меньше."""
    tau = ceil_share(count, share)
    hi = (count + tau) // 2 + 1
    lo = (count - tau - 1) // 2 if count > tau else -1
    m_hi = int.from_bytes(raw.translate(_table(_GE, hi, True)), "little") if hi <= 255 else 0
    m_lo = int.from_bytes(raw.translate(_table(_LE, lo, False)), "little") if lo >= 0 else 0
    return (weights & m_hi) | ((weights ^ wide(n)) & m_lo)


def _table(cache: dict, edge: int, upward: bool) -> bytes:
    """Таблица translate: байт >= edge (upward) или <= edge — единица."""
    found = cache.get(edge)
    if found is None:
        if upward:
            found = bytes(1 if value >= edge else 0 for value in range(256))
        else:
            found = bytes(1 if value <= edge else 0 for value in range(256))
        cache[edge] = found
    return found
