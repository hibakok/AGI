# -*- coding: utf-8 -*-
"""Цвет JPEG: YCbCr ↔ RGB — этап 82, ступень R7.

Цветной JPEG не хранит RGB: яркость (Y) и две цветоразности (Cb, Cr)
— человеческий глаз видит яркость точнее цвета, и формат жмёт цвет
отдельно (субдискретизация — следующий этап). Преобразование —
стандартное ITU-R BT.601 (полный диапазон, как в JPEG):

- Y  = 0.299·R + 0.587·G + 0.114·B (яркость);
- Cb = 128 − 0.168736·R − 0.331264·G + 0.5·B (синяя цветоразность);
- Cr = 128 + 0.5·R − 0.418688·G − 0.081312·B (красная).

Обратный ход — те же числа в зеркале; значения честно округляются
и обрезаются до 0…255 (квантование гонит за края — обрезка
по спецификации). Модуль — чистая математика ветви восприятия:
никаких файлов, только числа; используется декодером (jpeg.py)
и строителем (jpegmake.py) — один кирпичик на оба направления.
"""
from __future__ import annotations

from typing import Tuple


def from_rgb(red: int, green: int, blue: int) -> Tuple[int, int, int]:
    """RGB (0…255) -> (Y, Cb, Cr): цветной JPEG хранит так.

    Округление от нуля — честное (как квантователи JPEG): обратный
    ход вернёт пиксель не точно, а в пределах округления.
    """
    luma = 0.299 * red + 0.587 * green + 0.114 * blue
    blue_diff = 128.0 - 0.168736 * red - 0.331264 * green + 0.5 * blue
    red_diff = 128.0 + 0.5 * red - 0.418688 * green - 0.081312 * blue
    return (_clip(round(luma)), _clip(round(blue_diff)),
            _clip(round(red_diff)))


def to_rgb(luma: int, blue_diff: int, red_diff: int
           ) -> Tuple[int, int, int]:
    """(Y, Cb, Cr) -> RGB (0…255): обратный ход BT.601.

    R = Y + 1.402·(Cr−128); G = Y − 0.344136·(Cb−128) − 0.714136·(Cr−128);
    B = Y + 1.772·(Cb−128). Обрезка 0…255 — по спецификации
    (квантование гонит сумму за края).
    """
    blue_side = blue_diff - 128
    red_side = red_diff - 128
    red = luma + 1.402 * red_side
    green = luma - 0.344136 * blue_side - 0.714136 * red_side
    blue = luma + 1.772 * blue_side
    return (_clip(round(red)), _clip(round(green)), _clip(round(blue)))


def _clip(value) -> int:
    """Честная обрезка в 0…255 (квантование гонит за края)."""
    number = int(value)
    if number < 0:
        return 0
    if number > 255:
        return 255
    return number
