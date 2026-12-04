# -*- coding: utf-8 -*-
"""Декодер PPM: форматы P3 (текст) и P6 (бинарный) — этап 74, ступень R7.

PPM (Portable Pixmap) — простейший честный формат картинок: заголовок
«магик — ширина — высота — максимум цвета», затем пиксели. P3 хранит их
текстом (числа через пробел), P6 — плотными байтами. Лестница R7 прямо
предлагает начать зрение с PPM/BMP: формат проще некуда, а собственный
декодер — требование цели (чистый Python, сторонних библиотек нет).

Что декодер понимает честно:

- магик P3 или P6 (другие Netpbm-форматы — P1/P2/P4/P5/P7 — не PPM:
  честный отказ, None);
- комментарии «# …» до конца строки — в заголовке и в данных P3;
- максимум цвета ≤ 255 (значения приводятся к шкале 255; большие
  двухбайтовые шкалы — честный отказ);
- сетку просмотра: decode сам берёт только выбранные пиксели
  (row_step/col_step от frame.plan) — остальное не разбирает;
- P3 слишком большой (> MAX_TEXT_PIXELS пикселей) — честный отказ:
  текстовый файл разбирался бы дольше секунд, сетка тут не спасает
  (числа в тексте переменной длины, к ним нет прямого доступа).

Ошибки (битый файл, мало данных, нулевые размеры, чужой магик) — None:
декодер никогда не падает, вызывающий честно скажет «не смог посмотреть».
Модуль — чистая ветвь восприятия: только frame и стандартная библиотека.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from .frame import MAX_SIDE, Image

# Магики формата: P3 — текстовые тройки чисел, P6 — бинарные байты RGB.
MAGIC_ASCII = b"P3"
MAGIC_BINARY = b"P6"

# Байты-пробелы между токенами заголовка (по спецификации PPM).
_WHITESPACE = b" \t\n\r\x0b\x0c"

# Потолок текстового P3: файл большего размера честно не читается
# (текстовые числа не адресуются напрямую — сетка не экономит разбор).
MAX_TEXT_PIXELS = 2000000


def _token(data: bytes, pos: int) -> Optional[Tuple[bytes, int]]:
    """Следующий токен заголовка: (токен, позиция после) / None (конец).

    Пропускает пробелы и комментарии «# …» до конца строки; токен —
    пробел-свободный кусок. Токен с прицепленным комментарием («255#х»)
    обрезается до «255», позиция остаётся на «#» — следующий вызов
    увидит его комментарием. Так живой файл с правками не ломает разбор.
    """
    while True:
        while pos < len(data) and data[pos] in _WHITESPACE:
            pos += 1
        if pos >= len(data):
            return None
        if data[pos:pos + 1] == b"#":
            while pos < len(data) and data[pos] not in (10, 13):
                pos += 1
            continue
        start = pos
        while pos < len(data) and data[pos] not in _WHITESPACE:
            pos += 1
        token = data[start:pos]
        cut = token.find(b"#")
        if cut > 0:
            return token[:cut], start + cut
        return token, pos


def header(data: bytes) -> Optional[Tuple[bytes, int, int, int, int]]:
    """Заголовок PPM: (магик, ширина, высота, максимум, позиция данных).

    Позиция данных — где начинаются пиксели (для P3 — первое число,
    для P6 — байт после ОДНОГО пробела за максимумом). None — файл
    не PPM или заголовок битый: чужой магик, не числа, нулевые или
    отрицательные размеры, максимум вне шкалы.
    """
    first = _token(data, 0)
    if first is None or first[0] not in (MAGIC_ASCII, MAGIC_BINARY):
        return None
    magic, pos = first
    fields: List[int] = []
    for _ in range(3):  # ширина, высота, максимум цвета
        found = _token(data, pos)
        if found is None:
            return None
        token, pos = found
        try:
            value = int(token)
        except ValueError:
            return None
        fields.append(value)
    width, height, top = fields
    if width <= 0 or height <= 0 or top <= 0 or top > 255:
        return None
    if width > MAX_SIDE or height > MAX_SIDE:
        return None
    if magic == MAGIC_ASCII and width * height > MAX_TEXT_PIXELS:
        return None  # текстовый гигант — честный отказ (см. модуль)
    if magic == MAGIC_BINARY:
        if pos >= len(data) or data[pos] not in _WHITESPACE:
            return None
        pos += 1  # ровно один пробел между максимумом и данными
    return magic, width, height, top, pos


def decode(data: bytes, row_step: int = 1, col_step: int = 1
           ) -> Optional[Image]:
    """Байты PPM -> кадр (только пиксели сетки) / None (не понял).

    Шаги сетки — от frame.plan: берутся пиксели строк 0, row_step,
    2*row_step… и столбцов 0, col_step… Мало данных (файл обрезан) —
    None: полкартинки не показывают. Значения приводятся к шкале 255
    (умножением на 255 и делением на максимум цвета).
    """
    head = header(data)
    if head is None:
        return None
    magic, width, height, top, pos = head
    if magic == MAGIC_ASCII:
        pixels = _decode_ascii(data, pos, width, height, top,
                               row_step, col_step)
    else:
        pixels = _decode_binary(data, pos, width, height, top,
                                row_step, col_step)
    if pixels is None:
        return None
    return Image(width, height, pixels, width * height, len(pixels))


def _scaled(value: int, top: int) -> int:
    """Значение цвета к шкале 255: максимум 15 остаётся шкалой 0–255."""
    return value * 255 // top if top != 255 else value


def _decode_ascii(data: bytes, pos: int, width: int, height: int,
                  top: int, row_step: int, col_step: int
                  ) -> Optional[List[Tuple[int, int, int]]]:
    """Пиксели сетки из текстового P3: тройки чисел после заголовка.

    Быстрый путь — data.split() без комментариев (обычный файл);
    с комментариями — медленный поголовный обход (_token). Чисел меньше
    ширины*высоты*3 — файл обрезан: None.
    """
    rest = data[pos:]
    tokens = rest.split() if b"#" not in rest else _all_tokens(rest)
    need = width * height * 3
    if len(tokens) < need:
        return None
    pixels: List[Tuple[int, int, int]] = []
    for row in range(0, height, row_step):
        for col in range(0, width, col_step):
            base = (row * width + col) * 3
            try:
                pixel = (_scaled(int(tokens[base]), top),
                         _scaled(int(tokens[base + 1]), top),
                         _scaled(int(tokens[base + 2]), top))
            except ValueError:
                return None
            pixels.append(pixel)
    return pixels


def _all_tokens(data: bytes) -> List[bytes]:
    """Все токены текста с комментариями: медленный путь P3."""
    tokens: List[bytes] = []
    pos = 0
    while True:
        found = _token(data, pos)
        if found is None:
            return tokens
        token, pos = found
        if token:
            tokens.append(token)


def _decode_binary(data: bytes, pos: int, width: int, height: int,
                   top: int, row_step: int, col_step: int
                   ) -> Optional[List[Tuple[int, int, int]]]:
    """Пиксели сетки из бинарного P6: плотные байты RGB.

    Строка берётся срезом (адрес вычисляется — сетка экономит и здесь:
    чужие строки не трогаются), столбцы — каждым col_step-м. Файл
    короче нужного — None.
    """
    row_bytes = width * 3
    if pos + row_bytes * height > len(data):
        return None
    pixels: List[Tuple[int, int, int]] = []
    for row in range(0, height, row_step):
        line = data[pos + row * row_bytes:pos + (row + 1) * row_bytes]
        for col in range(0, width, col_step):
            base = col * 3
            pixels.append((_scaled(line[base], top),
                           _scaled(line[base + 1], top),
                           _scaled(line[base + 2], top)))
    return pixels


def build(width: int, height: int, pixels: List[Tuple[int, int, int]],
          binary: bool = True) -> bytes:
    """Собирает PPM из пикселей — кирпичик проверки (мастерская).

    Сразу все пиксели (row-major): проверка мастерской пишет маленькие
    картинки и смотрит их программой — как файлы пользователя.
    """
    if binary:
        head = "P6\n{} {}\n255\n".format(width, height).encode("ascii")
    else:
        head = "P3\n{} {}\n255\n".format(width, height).encode("ascii")
    if binary:
        flat = bytes(value for pixel in pixels for value in pixel)
        return head + flat
    numbers = " ".join(str(value) for pixel in pixels
                       for value in pixel)
    return head + numbers.encode("ascii") + b"\n"
