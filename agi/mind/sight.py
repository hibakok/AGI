# -*- coding: utf-8 -*-
"""Зрение ума: картинка -> предметы того же потока, что слова (этап 533).

Для ума нет разницы между словом и кусочком картинки: и то и другое — предмет
с номером и кодом в общем словаре. Картинка превращается в небольшую сетку
SIDE×SIDE клеток; каждая клетка даёт предмет яркости «p:RCB» (ряд, столбец,
корзина яркости 0..3) и, если внутри клетки есть резкая смена яркости, —
предмет края «q:RC». Два предмета описывают картинку целиком: «s:fN» — доля
тёмных клеток (заполненность), «s:tN» — вытянутость по горизонтали против
вертикали. Никаких знаний о формах: «круг» и «квадрат» ум отличит только
потому, что человек называл картинки словами, а слова связались с кусочками.

Дополнительно (этап 547) сравниваются соседние клетки: знак разницы яркости
справа и снизу даёт предметы «v:…», не привязанные к абсолютным координатам.
Абсолютные клетки остаются для точной памяти и рисования; относительные
перенос опыт на сдвинутую фигуру. Полной инвариантности нет: сетка грубая,
а границы кадра меняют часть соседств.

Кирпичики: brightness(picture) -> (ряды, столбцы, яркости 0..1 пробы);
items(picture) -> [(предмет, род 'p')] — предметы картинки; render(names) ->
строки-картинка из предметов (для ответа «покажи»).
"""
from __future__ import annotations

from typing import List, Sequence, Tuple

from ..perception import frame

SIDE = 4            # сетка клеток SIDE×SIDE
BINS = 4            # корзины яркости: тёмный … яркий
EDGE = 0.08         # средняя разница яркости соседних пикселей внутри клетки — край
SHADE = " .:-=+*#%"  # рисование корзин яркости (0 — тёмная)


def brightness(picture) -> Tuple[int, int, List[float]]:
    """Размеры пробы (ряды, столбцы) и яркости её пикселей 0..1 в порядке сетки."""
    row_step, col_step = frame.plan(picture.width, picture.height)
    cols = len(range(0, picture.width, col_step))
    rows = len(range(0, picture.height, row_step))
    if rows * cols != len(picture.pixels):        # проба иной формы — считаем её квадратной
        cols = int(round(len(picture.pixels) ** 0.5)) or 1
        rows = max(1, len(picture.pixels) // cols)
    return rows, cols, [(r + g + b) / 765.0 for r, g, b in picture.pixels]


def _cell(rows: int, cols: int, bright: List[float], side_r: int, side_c: int) -> List[float]:
    """Яркости одной клетки сетки SIDE×SIDE."""
    out = []
    for r in range(rows):
        if r * SIDE // rows != side_r:
            continue
        for c in range(cols):
            if c * SIDE // cols == side_c:
                out.append(bright[r * cols + c])
    return out


def _edges(rows: int, cols: int, bright: List[float], side_r: int, side_c: int) -> float:
    """Средняя разница яркости соседних пикселей внутри клетки (сила края)."""
    diffs = []
    total = 0
    for r in range(rows):
        if r * SIDE // rows != side_r:
            continue
        for c in range(cols):
            if c * SIDE // cols != side_c:
                continue
            here = bright[r * cols + c]
            total += 1
            if c + 1 < cols and (c + 1) * SIDE // cols == side_c:
                diffs.append(abs(here - bright[r * cols + c + 1]))
            if r + 1 < rows and (r + 1) * SIDE // rows == side_r:
                diffs.append(abs(here - bright[(r + 1) * cols + c]))
    return sum(diffs) / len(diffs) if diffs else 0.0


def _relation(difference: float) -> str:
    """Направление и три градации силы разницы: u — светлее, d — темнее, e — близко."""
    size = abs(difference)
    if size < 0.04:
        return "e"
    strength = "1" if size < 0.16 else "2" if size < 0.4 else "3"
    return ("u" if difference > 0.0 else "d") + strength


def _relations(means: dict) -> List[Tuple[str, str]]:
    """Локальные переходы между клетками: сдвиг фигуры меняет их меньше, чем координаты."""
    out: List[Tuple[str, str]] = []
    if not means or max(means.values()) - min(means.values()) < 0.04:
        return out                               # однородный кадр не содержит структуры
    for (row, col), mean in means.items():
        for name, neighbor in (("r", (row, col + 1)), ("d", (row + 1, col))):
            if neighbor in means:
                out.append(("v:{}{}".format(name, _relation(mean - means[neighbor])), "p"))
    return out


def items(picture) -> List[Tuple[str, str]]:
    """Предметы картинки: клетки яркости, края и два общих признака."""
    rows, cols, bright = brightness(picture)
    out: List[Tuple[str, str]] = []
    dark_rows = [0] * SIDE
    dark_cols = [0] * SIDE
    means = {}
    for side_r in range(SIDE):
        for side_c in range(SIDE):
            cell = _cell(rows, cols, bright, side_r, side_c)
            if not cell:
                continue
            mean = sum(cell) / len(cell)
            means[(side_r, side_c)] = mean
            bucket = min(BINS - 1, int(mean * BINS))
            out.append(("p:{}{}{}".format(side_r, side_c, bucket), "p"))
            if bucket < BINS - 1:
                dark_rows[side_r] += 1
                dark_cols[side_c] += 1
            if _edges(rows, cols, bright, side_r, side_c) > EDGE:
                out.append(("q:{}{}".format(side_r, side_c), "p"))
    dark = sum(dark_rows)
    if dark:
        wide = (dark_cols[-1] - dark_cols[0] if SIDE > 1 else 0) >= (dark_rows[-1] - dark_rows[0])
        out.append(("s:f{}".format(min(BINS - 1, dark * BINS // (SIDE * SIDE))), "p"))
        out.append(("s:t{}".format(1 if wide else 0), "p"))
    out.extend(_relations(means))
    return out


def render(names: Sequence[str]) -> str:
    """Строки-картинка из предметов клетки: яркость — знак SHADE, край — «|» на краю."""
    grid = [[" "] * SIDE for _ in range(SIDE)]
    for name in names:
        if name.startswith("p:") and len(name) == 5:
            grid[int(name[2])][int(name[3])] = SHADE[int(name[4]) * len(SHADE) // BINS]
    for name in names:
        if name.startswith("q:") and len(name) == 4:
            r, c = int(name[2]), int(name[3])
            if grid[r][c] == " ":
                grid[r][c] = "|"
    return "\n".join("".join(row) for row in grid)
