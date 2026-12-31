# -*- coding: utf-8 -*-
"""Пиксели картинки — слова для Потока (этап 518): сама картинка как последовательность токенов.

ДО ЭТАПА единая модель слышала о картинке лишь 4–5 рукописных слов признаков
(perception/words.py: «яркая», «красная», «квадратная») — признаками ведал
рукописный код, и модель никогда не видела самого изображения. Требование цели
«для ИИ нет разницы между текстом, фото и видео» начиналось с корзин, а не с опыта.

ТЕПЕРЬ картинка входит в Поток тем же путём, что и речь: сетка яркостей SIZE×SIZE
(средняя яркость клетки, 16 уровней) читается словами «пиксели ряд 0 a f … ряд …» —
одна строка на ряд клеток, одна шестнадцатеричная цифра на клетку. Слово «пиксели»
открывает запись, «ряд» разделяет ряды: счёт и Башня видят структуру, а не только
среднюю яркость. Клетки считаются из пробы пикселей кадра (Image: выбранные по сетке
пиксели в порядке строк) — большая картинка читается той же пробой, что и признаки.

Поток слышит запись событием чувств (история: сон учится «пиксели -> описание»)
и запоминает её в память разговора (core/streammind.hear_picture): голос модели,
отвечая на «что на картинке», видит само изображение. Грубость честная: 8×8 клеток
различают крупные формы, стороны и свет, мелкие детали — нет; рост сетки — вопрос
замера (планы).

Кирпичики (вход → выход → функция):
- cells(image) -> [число] — SIZE×SIZE средних яркостей 0..15 в порядке рядов;
- words(image) -> [слово] — запись сетки словами Потока;
- hexes(числа) -> [слово] — уровни шестнадцатеричными цифрами (одна клетка — одно слово).
"""
from __future__ import annotations

from typing import List, Sequence

from .frame import Image, plan

SIZE = 8        # клеток по стороне
LEVELS = 16     # уровней яркости
OPEN, ROW = "пиксели", "ряд"
DIGITS = "0123456789abcdef"


def hexes(cells: Sequence[int]) -> List[str]:
    """Уровни яркости — шестнадцатеричными цифрами (0 — чёрная, f — белая)."""
    return [DIGITS[max(0, min(LEVELS - 1, int(one)))] for one in cells]


def cells(image: Image, size: int = SIZE) -> List[int]:
    """Сетка size×size средних яркостей (0..15) из пробы пикселей кадра, в порядке рядов."""
    width, height, pixels = image.width, image.height, image.pixels
    if not pixels or width <= 0 or height <= 0:
        return [0] * (size * size)
    _, col_step = plan(width, height)
    cols = max(1, len(range(0, width, col_step)))
    rows = max(1, (len(pixels) + cols - 1) // cols)
    sums = [0] * (size * size)
    counts = [0] * (size * size)
    for at, (red, green, blue) in enumerate(pixels):
        row, col = divmod(at, cols)
        cell = min(size - 1, row * size // rows) * size + min(size - 1, col * size // cols)
        sums[cell] += (red + green + blue) / 3
        counts[cell] += 1
    return [int(round(sums[at] / counts[at] / 255 * (LEVELS - 1))) if counts[at] else 0
            for at in range(size * size)]


def words(image: Image, size: int = SIZE) -> List[str]:
    """Картинка -> слова Потока: «пиксели ряд … ряд …» (size рядов по size клеток)."""
    out = [OPEN]
    values = hexes(cells(image, size))
    for row in range(size):
        out.append(ROW)
        out.extend(values[row * size:(row + 1) * size])
    return out
