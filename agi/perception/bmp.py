# -*- coding: utf-8 -*-
"""Декодер BMP: 24-битный несжатый Windows Bitmap — этап 74, ступень R7.

BMP — второй простой формат по лестнице R7 («начать с PPM/BMP»).
Поддерживается честный основной случай: 24 бита на пиксель, сжатие
BI_RGB (нет), строки дополнены до кратности 4 байт, порядок снизу вверх
(обычный) и сверху вниз (отрицательная высота). Остальное — палитра,
16 бит, JPEG-подобные вставки, RLE — честный отказ (None): вызывающий
скажет «не смог посмотреть», не выдумав содержимое.

Формат файла (смещения в байтах, little-endian):

    0  «BM»        10  адрес пикселей      14  размер DIB-заголовка
    18  ширина     22  высота              26  планы (1)
    28  биты       30  сжатие (0 = BI_RGB)

Модуль — чистая ветвь восприятия: только frame и стандартная
библиотека; сетка просмотра (row_step/col_step) пропускает чужие
строки — они не читаются вовсе (адрес строки вычисляется).
"""
from __future__ import annotations

import struct
from typing import List, Optional, Tuple

from .frame import MAX_SIDE, Image

# Магик файла и поддерживаемые параметры.
_MAGIC = b"BM"
_BITS = 24
_COMPRESSION_NONE = 0
_PLANES = 1

# Минимальный DIB-заголовок (BITMAPINFOHEADER, 40 байт): старший
# BITMAPCOREHEADER (12) не поддерживается — честный отказ.
_MIN_DIB = 40


def header(data: bytes) -> Optional[Tuple[int, int, int]]:
    """Заголовок BMP: (ширина, высота, адрес пикселей) / None.

    None — не BMP, чужое сжатие или глубина, странные размеры, файл
    короче заголовков. Отрицательная ширина — мусор (None);
    отрицательная высота — верхний порядок строк (разбирается).
    """
    if len(data) < 14 + _MIN_DIB:
        return None
    if data[:2] != _MAGIC:
        return None
    pixel_offset = struct.unpack_from("<I", data, 10)[0]
    width, height = struct.unpack_from("<ii", data, 18)
    planes, bits = struct.unpack_from("<HH", data, 26)
    compression = struct.unpack_from("<I", data, 30)[0]
    if planes != _PLANES or bits != _BITS:
        return None
    if compression != _COMPRESSION_NONE:
        return None
    if width <= 0 or width > MAX_SIDE:
        return None
    rows = abs(height)
    if rows <= 0 or rows > MAX_SIDE:
        return None
    if pixel_offset < 14 + _MIN_DIB or pixel_offset >= len(data):
        return None
    return width, height, pixel_offset


def _row_size(width: int) -> int:
    """Размер строки файла: пиксели дополнены до кратности 4 байт."""
    return ((width * 3 + 3) // 4) * 4


def decode(data: bytes, row_step: int = 1, col_step: int = 1
           ) -> Optional[Image]:
    """Байты BMP -> кадр (пиксели сетки) / None (не понял).

    Порядок строк: положительная высота — снизу вверх (нижняя строка
    файла — низ картинки, рисуем сверху), отрицательная — сверху вниз.
    Пиксели в файле — BGR (синий раньше красного): кадр хранит RGB,
    как PPM — единый вид для всей ветви восприятия. Обрезанный файл
    (строки короче нужного) — None: полкартинки не показывают.
    """
    head = header(data)
    if head is None:
        return None
    width, height, offset = head
    rows = abs(height)
    step = _row_size(width)
    if offset + step * rows > len(data):
        return None
    pixels: List[Tuple[int, int, int]] = []
    for row in range(0, rows, row_step):
        # Номер строки в файле: снизу вверх — разворот.
        file_row = rows - 1 - row if height > 0 else row
        base = offset + file_row * step
        for col in range(0, width, col_step):
            at = base + col * 3
            pixels.append((data[at + 2], data[at + 1], data[at]))
    return Image(width, rows, pixels, width * rows, len(pixels))


def build(width: int, height: int, pixels: List[Tuple[int, int, int]],
          top_down: bool = False) -> bytes:
    """Собирает 24-битный BMP из пикселей — кирпичик проверки.

    Пиксели — сверху вниз (row-major); в файле строки разворачиваются
    (снизу вверх), как в обычном BMP. top_down=True пишет отрицательную
    высоту (порядок сверху вниз) — проверка смотрит оба порядка.
    """
    step = _row_size(width)
    size = 14 + _MIN_DIB + step * height
    head = struct.pack("<2sIHHI", _MAGIC, size, 0, 0, 14 + _MIN_DIB)
    dib = struct.pack("<IiiHHIIiiII", _MIN_DIB, width,
                      -height if top_down else height, _PLANES,
                      _BITS, _COMPRESSION_NONE, 0, 0, 0, 0, 0)
    rows: List[bytes] = []
    for row in range(height):
        row_pixels = pixels[row * width:(row + 1) * width]
        line = bytearray()
        for red, green, blue in row_pixels:
            line += bytes((blue, green, red))
        line += b"\x00" * (step - width * 3)
        rows.append(bytes(line))
    if not top_down:
        rows.reverse()  # в файле нижняя строка первыми байтами
    return head + dib + b"".join(rows)
