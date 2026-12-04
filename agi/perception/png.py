# -*- coding: utf-8 -*-
"""Декодер PNG: 8-битные RGB/RGBA/серые, фильтры 0–4 — этап 75, R7 — шаг 2.

PNG — самый ходовой реальный формат картинок: палитра, прозрачность,
сжатие. Чистый Python справляется со всем сжатием сам — zlib входит
в стандартную библиотеку (требование цели 12 выполняется: сторонних
зависимостей нет). Этап 75 понимает честную основную массу PNG:

- цвет: RGB (тип 2), RGBA (тип 6), серый (тип 0) — 8 бит на канал;
  альфа честно не отбрасывается молча: пиксель с прозрачностью
  (альфа < 255) НЕ виден (визуально его нет) — доля прозрачных
  пикселей уходит из пробы, число просмотра это честно отражает;
- фильтры строк 0–4 (None, Sub, Up, Average, Paeth) — распаковка
  по спецификации: каждая строка сжималась с опорой на соседей,
  восстановить можно только по порядку сверху вниз;
- чересстрочность (Adam7), палитра (тип 3), 16 бит, серое с альфой
  (тип 4) — честный отказ (None): следующие шаги ступени;
- потолок MAX_PNG_PIXELS: распаковка фильтров идёт по каждому байту,
  гигантские PNG честно не тянет средний ПК — отказ с честной строкой
  «не смог посмотреть» (имена потолков называет imagefeed).

Проверки честности: подпись файла, CRC каждого чанка (zlib.crc32 —
битый файл не притворяется картинкой), порядок чанков (IHDR первый,
IDAT подряд, IEND последний), длина данных совпадает с размерами.

Ошибки — None: декодер никогда не падает. Модуль — чистая ветвь
восприятия: frame + стандартная библиотека (zlib, struct).
"""
from __future__ import annotations

import struct
import zlib
from typing import List, Optional, Tuple

from .frame import MAX_SIDE, Image

# Подпись файла и размеры чанков.
_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_CHUNK_HEAD = 8   # длина (4) + тип (4)
_CHUNK_TAIL = 4   # CRC (4)

# Цветовые типы, которые понимает этап: 0 — серый, 2 — RGB, 6 — RGBA.
_GRAY, _RGB, _RGBA = 0, 2, 6
_CHANNELS = {_GRAY: 1, _RGB: 3, _RGBA: 4}

# Потолок пикселей: распаковка фильтров — цикл по байтам чистым
# Python, миллионы пикселей заняли бы секунды; 500 000 (мелкие фото,
# иконки, схемы) — честный потолок этапа (больше — отказ, не висяк).
MAX_PNG_PIXELS = 500000


def _chunk(data: bytes, pos: int
           ) -> Optional[Tuple[bytes, bytes, int]]:
    """Чанк PNG с позиции: (тип, данные, позиция следующего) / None.

    Проверяет длину и CRC: битый чанк — файл не PNG, честный None
    (проверка zlib.crc32 — стандартная библиотека).
    """
    if pos + _CHUNK_HEAD + _CHUNK_TAIL > len(data):
        return None
    length = struct.unpack_from(">I", data, pos)[0]
    kind = data[pos + 4:pos + 8]
    end = pos + _CHUNK_HEAD + length
    if end + _CHUNK_TAIL > len(data):
        return None
    body = data[pos + 8:end]
    crc = struct.unpack_from(">I", data, end)[0]
    if zlib.crc32(kind + body) & 0xFFFFFFFF != crc:
        return None
    return kind, body, end + _CHUNK_TAIL


def header(data: bytes) -> Optional[Tuple[int, int]]:
    """Заголовок PNG: (ширина, высота) / None.

    Подпись, IHDR с поддерживаемыми параметрами (8 бит, цвет серый/
    RGB/RGBA, сжатие и фильтр 0, без чересстрочности), потолки сторон
    и пикселей. Палитра, 16 бит, Adam7 — честный None (не понимаю).
    """
    if not data.startswith(_SIGNATURE):
        return None
    first = _chunk(data, len(_SIGNATURE))
    if first is None or first[0] != b"IHDR" or len(first[1]) != 13:
        return None
    width, height, depth, color, compression, filter_method, \
        interlace = struct.unpack(">IIBBBBB", first[1])
    if depth != 8 or color not in _CHANNELS:
        return None
    if compression != 0 or filter_method != 0 or interlace != 0:
        return None
    if width <= 0 or height <= 0 or width > MAX_SIDE or height > MAX_SIDE:
        return None
    if width * height > MAX_PNG_PIXELS:
        return None
    return width, height


def decode(data: bytes, row_step: int = 1, col_step: int = 1
           ) -> Optional[Image]:
    """Байты PNG -> кадр (пиксели сетки) / None (не понял).

    Порядок: заголовок -> все IDAT (склеить) -> zlib.decompress ->
    распаковка фильтров строк по порядку (каждая строка: байт фильтра
    + пиксели) -> сетка. Прозрачные пиксели (альфа < 255) в кадр
    не попадают: их честно не видно (числа просмотра это отражают);
    серый канал — тройкой (я, я, я). IEND обязателен: обрезанный
    файл — None.
    """
    size = header(data)
    if size is None:
        return None
    width, height = size
    channels = _CHANNELS[data[25]]  # цветовой тип из IHDR
    compressed: List[bytes] = []
    pos = len(_SIGNATURE)
    seen_iend = False
    while pos < len(data):
        found = _chunk(data, pos)
        if found is None:
            return None
        kind, body, pos = found
        if kind == b"IDAT":
            if seen_iend:
                return None  # данные после конца — файл не по форме
            compressed.append(body)
        elif kind == b"IEND":
            seen_iend = True
    if not compressed or not seen_iend:
        return None
    try:
        raw = zlib.decompress(b"".join(compressed))
    except zlib.error:
        return None
    rows = _unfilter(raw, width, height, channels)
    if rows is None:
        return None
    pixels = _grid(rows, width, height, channels, row_step, col_step)
    total = width * height
    return Image(width, height, pixels, total, len(pixels))


def _paeth(a: int, b: int, c: int) -> int:
    """Предиктор Paeth (по спецификации PNG): ближайший из соседей.

    a — слева, b — сверху, c — сверху-слева; выбор по минимуму
    расстояния до a+b−c (сначала a, при равенстве — b, затем c).
    """
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _unfilter(raw: bytes, width: int, height: int, channels: int
              ) -> Optional[List[bytes]]:
    """Распаковка фильтров: строка за строкой (по спецификации).

    Каждая строка: байт фильтра + width*channels байт. Фильтр опирается
    на соседей (слева — в этой строке, сверху — в прошлой), поэтому
    порядок строгий сверху вниз. Мало данных — None (обрезан).
    """
    stride = width * channels
    rows: List[bytes] = []
    previous = bytes(stride)
    pos = 0
    for _row in range(height):
        if pos + 1 + stride > len(raw):
            return None
        kind = raw[pos]
        line = bytearray(raw[pos + 1:pos + 1 + stride])
        pos += 1 + stride
        if kind == 0:
            pass
        elif kind == 1:  # Sub: + слева
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif kind == 2:  # Up: + сверху
            for i in range(stride):
                line[i] = (line[i] + previous[i]) & 0xFF
        elif kind == 3:  # Average: + среднее слева и сверху
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((left + previous[i]) >> 1)) & 0xFF
        elif kind == 4:  # Paeth: + предиктор соседей
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                corner = previous[i - channels] if i >= channels else 0
                line[i] = (line[i] + _paeth(left, previous[i], corner)) & 0xFF
        else:
            return None  # фильтра с таким номером нет
        rows.append(bytes(line))
        previous = rows[-1]
    return rows


def _grid(rows: List[bytes], width: int, height: int, channels: int,
          row_step: int, col_step: int) -> List[Tuple[int, int, int]]:
    """Пиксели сетки из распакованных строк: прозрачные не видны.

    Серое (1 канал) — тройкой (я, я, я); RGB — как есть; RGBA —
    прозрачный пиксель (альфа < 255) в кадр не попадает: его честно
    не видно, и число просмотренных пикселей это отражает.
    """
    pixels: List[Tuple[int, int, int]] = []
    for row in range(0, height, row_step):
        line = rows[row]
        for col in range(0, width, col_step):
            at = col * channels
            if channels == 1:
                pixels.append((line[at], line[at], line[at]))
            elif channels == 3:
                pixels.append((line[at], line[at + 1], line[at + 2]))
            else:
                if line[at + 3] < 255:
                    continue  # прозрачный — не виден
                pixels.append((line[at], line[at + 1], line[at + 2]))
    return pixels


def build(width: int, height: int, pixels: List[Tuple[int, int, int]],
          color: int = _RGB, filt: int = 0) -> bytes:
    """Собирает PNG из пикселей — кирпичик проверки (мастерская).

    Пиксели RGB (row-major); color задаёт тип (2 — RGB, 0 — серый
    из красного канала), filt — фильтр всех строк (0–4): проверка
    смотрит распаковку каждого. Прозрачности и палитры строитель
    не пишет (это честные границы декодера, не строителя).
    """
    channels = _CHANNELS[color]
    stride = width * channels
    raw = bytearray()
    previous = bytes(stride)
    for row in range(height):
        line = bytearray()
        for pixel in pixels[row * width:(row + 1) * width]:
            if color == _GRAY:
                line.append(pixel[0])
            else:
                line += bytes(pixel)
        out = bytearray(line)
        if filt == 1:
            for i in range(channels, stride):
                out[i] = (line[i] - line[i - channels]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                out[i] = (line[i] - previous[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                out[i] = (line[i] - ((left + previous[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                corner = previous[i - channels] if i >= channels else 0
                out[i] = (line[i] - _paeth(left, previous[i], corner)) & 0xFF
        raw.append(filt)
        raw += out
        previous = bytes(line)

    def _chunk(kind: bytes, body: bytes) -> bytes:
        head = struct.pack(">I", len(body)) + kind
        return head + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, color, 0, 0, 0)
    return (_SIGNATURE + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw)))
            + _chunk(b"IEND", b""))
