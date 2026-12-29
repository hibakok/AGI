# -*- coding: utf-8 -*-
"""Глубина — обучаемая двоичная сеть Потока (взгляд «глубина»).

Импорты только вниз: bits -> lut -> layer/rows -> net -> train/dstorage.
Пакет поток/deep: config.py (размеры), bits.py, lut.py, layer.py, rows.py,
net.py, train.py, dstorage.py. Правила и замеры — docs/Поток.md, раздел 6в.
DeepNet импортируется лениво (PEP 562): config.py Потока читает размеры
Глубины из deep/config.py, и цепочка не должна замыкаться на tokens.py.
"""
from __future__ import annotations

from typing import Any

from .config import DEEP_TINY, DeepConfig

__all__ = ["DeepConfig", "DEEP_TINY", "DeepNet"]


def __getattr__(name: str) -> Any:
    if name == "DeepNet":
        from .net import DeepNet
        return DeepNet
    raise AttributeError(name)
