# -*- coding: utf-8 -*-
"""Размеры Глубины — данные в одном месте.

span — сколько последних токенов видит вход; bits — битов в коде токена;
width — скрытых единиц слоя; layers — слоёв; batch — токенов на шаг обучения
(до 254: клетки голосов — байты); negatives — случайных соперников цели в
сэмплированном softmax; every — шагов сна между шагами Глубины; flip — доля
голосов для переворота веса; radix — входов в группе таблиц выбора (4 или 8);
rebuild — шагов обучения между пересборками таблиц (малой модели — каждый шаг);
hysteresis — опыт: переворот только по двум соседним окнам (по замеру на
живом тексте хуже, на повторяющемся — лучше; живая модель — False).

Кирпичик: DeepConfig (именованный набор чисел); DEEP_TINY — малая модель
для проверок мастерской.
"""
from __future__ import annotations

from typing import NamedTuple


class DeepConfig(NamedTuple):
    """Размеры и режимы обучаемой двоичной сети Потока."""
    span: int = 8
    bits: int = 128
    width: int = 512
    layers: int = 1
    batch: int = 254
    negatives: int = 32
    every: int = 1
    flip: float = 0.3
    radix: int = 8
    rebuild: int = 2       # шагов обучения между пересборками таблиц слоёв
    hysteresis: bool = False   # опыт: перевороты только по двум соседним окнам


DEEP_TINY = DeepConfig(span=4, bits=32, width=64, layers=1, batch=64,
                       negatives=16, every=2, rebuild=1)
