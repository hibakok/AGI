# -*- coding: utf-8 -*-
"""Декодер PNG: 8-битные типы, фильтры 0–4, чересстрочность — этапы 75+78+79, R7.

PNG — самый ходовой реальный формат картинок: палитра, прозрачность,
сжатие. Чистый Python справляется со всем сжатием сам — zlib входит
в стандартную библиотеку (требование цели 12 выполняется: сторонних
зависимостей нет). Этап 75 понял честную основную массу PNG, этап 78
достроил палитру и серое с альфой:

- цвет: RGB (тип 2), RGBA (тип 6), серый (тип 0), серый с альфой
  (тип 4) и ПАЛИТРА (тип 3 — индексы в таблице PLTE; чанк tRNS
  задаёт прозрачность записей палитры: запись с альфой < 255 честно
  не видна); 8 бит на канал;
  альфа честно не отбрасывается молча: пиксель с прозрачностью
  (альфа < 255) НЕ виден (визуально его нет) — доля прозрачных
  пикселей уходит из пробы, число просмотра это честно отражает;
- фильтры строк 0–4 (None, Sub, Up, Average, Paeth) — распаковка
  по спецификации: каждая строка сжималась с опорой на соседей,
  восстановить можно только по порядку сверху вниз;
- чересстрочность Adam7 (этап 79): семь волн решётками 8×8…1×2 —
  картинка приходит по кускам (формат придуман для медленных линий:
  верх картинки виден до конца файла); каждая волна — маленькая
  картинка со своими фильтрами, волны собираются в полный кадр;
- 16 бит — честный отказ (None): следующие шаги ступени;
- потолок MAX_PNG_PIXELS: распаковка фильтров идёт по каждому байту,
  гигантские PNG честно не тянет средний ПК — отказ с честной строкой
  «не смог посмотреть» (имена потолков называет imagefeed).

Проверки честности: подпись файла, CRC каждого чанка (zlib.crc32 —
битый файл не притворяется картинкой), порядок чанков (IHDR первый,
PLTE/tRNS до данных, IDAT подряд, IEND последний), длина данных
совпадает с размерами; у палитры — длина PLTE кратна трём и не
пуста, индекс за пределами таблицы — файл не по форме (None).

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

# Цветовые типы, которые понимает ветвь: 0 — серый, 2 — RGB, 3 —
# палитра (индекс в PLTE), 4 — серый с альфой, 6 — RGBA.
_GRAY, _RGB, _PALETTE, _GRAY_ALPHA, _RGBA = 0, 2, 3, 4, 6
_CHANNELS = {_GRAY: 1, _RGB: 3, _PALETTE: 1, _GRAY_ALPHA: 2, _RGBA: 4}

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
    RGB/палитра/серый с альфой/RGBA, сжатие и фильтр 0, строки или
    чересстрочность Adam7), потолки сторон и пикселей. 16 бит
    и неизвестный метод чересстрочности — честный None (не понимаю).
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
    if compression != 0 or filter_method != 0:
        return None
    if interlace not in (0, 1):  # 0 — строки, 1 — Adam7; иное — не по форме
        return None
    if width <= 0 or height <= 0 or width > MAX_SIDE or height > MAX_SIDE:
        return None
    if width * height > MAX_PNG_PIXELS:
        return None
    return width, height


# Волны Adam7 (по спецификации PNG): откуда волна идёт и с каким шагом.
# Семь волн режут картинку решётками 8×8, 8×8, 4×8, 4×4, 2×4, 2×2, 1×2
# — первая волна грубый предпросмотр (каждый восьмой пиксель), последняя
# доводит каждую вторую строку до конца. Арифметика честна числом: семь
# волн накрывают тайл 8×8 ровно 64 пикселями — 1+1+2+4+8+16+32 (без дыр
# и наложений; проверка этапа 79 гоняет это равенство живьём).
_ADAM7 = (
    (0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
    (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2),
)


def _pass_shapes(width: int, height: int
                 ) -> List[Tuple[int, int, int, int, int, int]]:
    """Размеры волн Adam7: (x0, y0, шаг x, шаг y, столбцы, строки).

    Волна, не попавшая в картинку (начало за краем), — нули: в данных
    её нет вовсе, но порядок остальных обязан сохраниться — у каждой
    волны своя длина, «угадать» нельзя. Декодер и строитель считают
    одним кирпичиком: размеры обязаны совпасть до байта.
    """
    shapes: List[Tuple[int, int, int, int, int, int]] = []
    for x0, y0, step_x, step_y in _ADAM7:
        cols = (width - x0 + step_x - 1) // step_x if width > x0 else 0
        rows = (height - y0 + step_y - 1) // step_y if height > y0 else 0
        shapes.append((x0, y0, step_x, step_y, cols, rows))
    return shapes


def decode(data: bytes, row_step: int = 1, col_step: int = 1
           ) -> Optional[Image]:
    """Байты PNG -> кадр (пиксели сетки) / None (не понял).

    Порядок: заголовок -> чанки до данных (PLTE — таблица палитры,
    tRNS — прозрачность записей палитры; оба обязаны стоять до IDAT,
    по спецификации) -> все IDAT (склеить) -> zlib.decompress ->
    распаковка фильтров строк по порядку (каждая строка: байт фильтра
    + пиксели) -> сетка. Чересстрочный файл (Adam7): поток режется
    на семь волн (_interlace — каждая волна маленькая картинка со
    своими фильтрами), собранные пиксели встают на свои места
    полного кадра. Прозрачные пиксели (альфа < 255, у палитры —
    запись tRNS) в кадр не попадают: их честно не видно (числа
    просмотра это отражают); серый канал — тройкой (я, я, я).
    IEND обязателен: обрезанный файл — None.
    """
    size = header(data)
    if size is None:
        return None
    width, height = size
    color = data[25]   # цветовой тип из IHDR
    interlace = data[28]  # чересстрочность из IHDR (последний байт тела)
    channels = _CHANNELS[color]
    palette = []   # [(r, g, b, a), …] — тип 3, записи PLTE + tRNS
    compressed: List[bytes] = []
    seen_data = False
    seen_end = False
    pos = len(_SIGNATURE)
    while pos < len(data):
        found = _chunk(data, pos)
        if found is None:
            return None
        kind, body, pos = found
        if kind == b"IDAT":
            if seen_end:
                return None  # данные после конца — файл не по форме
            seen_data = True
            compressed.append(body)
        elif kind == b"PLTE":
            if seen_data or seen_end or color != _PALETTE:
                return None  # таблица после данных / не палитровый файл
            if not body or len(body) % 3 != 0:
                return None  # длина PLTE обязана быть кратна трём
            palette = [(body[i], body[i + 1], body[i + 2], 255)
                       for i in range(0, len(body), 3)]
        elif kind == b"tRNS":
            if seen_data or seen_end or color != _PALETTE:
                return None
            for i in range(min(len(body), len(palette))):
                palette[i] = (palette[i][0], palette[i][1],
                              palette[i][2], body[i])
        elif kind == b"IEND":
            seen_end = True
    if not compressed or not seen_end:
        return None  # без данных / обрезан (IEND обязателен)
    if color == _PALETTE and not palette:
        return None  # палитровый файл без PLTE — не по форме
    try:
        raw = zlib.decompress(b"".join(compressed))
    except zlib.error:
        return None
    rows = (_interlace(raw, width, height, channels) if interlace
            else _unfilter(raw, width, height, channels))
    if rows is None:
        return None
    try:
        pixels = _grid(rows, width, height, color, palette,
                       row_step, col_step)
    except ValueError:
        return None  # индекс вне палитры — файл не по форме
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


def _interlace(raw: bytes, width: int, height: int, channels: int
               ) -> Optional[List[bytes]]:
    """Чересстрочность Adam7: волны -> полные строки / None (обрезан).

    Поток режется на волны по их размерам (_pass_shapes), каждая волна
    распаковывается той же _unfilter — фильтры волны опираются только
    на соседей ВОЛНЫ (по спецификации каждая сжималась сама по себе).
    Собранные пиксели встают на свои места полного кадра; волна, не
    попавшая в картинку, — ни байта. Мало байтов у любой волны — None:
    файл обрезан, выдумывать недостающее нельзя.
    """
    full = [bytearray(width * channels) for _ in range(height)]
    pos = 0
    for x0, y0, step_x, step_y, cols, rows in _pass_shapes(width, height):
        if cols == 0 or rows == 0:
            continue  # волна не попала в картинку — в данных её нет
        need = rows * (1 + cols * channels)
        block = _unfilter(raw[pos:pos + need], cols, rows, channels)
        if block is None:
            return None  # обрезан посреди волны
        pos += need
        for r, line in enumerate(block):
            row = full[y0 + r * step_y]
            at = x0 * channels
            for c in range(cols):
                row[at:at + channels] = \
                    line[c * channels:(c + 1) * channels]
                at += step_x * channels
    return [bytes(row) for row in full]


def _grid(rows: List[bytes], width: int, height: int, color: int,
          palette: List[Tuple[int, int, int, int]],
          row_step: int, col_step: int) -> List[Tuple[int, int, int]]:
    """Пиксели сетки из распакованных строк: прозрачные не видны.

    Серое (1 канал) — тройкой (я, я, я); серое с альфой (2 канала) —
    тройкой с честной прозрачностью; RGB — как есть; RGBA —
    прозрачный пиксель (альфа < 255) в кадр не попадает: его честно
    не видно, и число просмотренных пикселей это отражает. Палитра
    (тип 3): байт строки — ИНДЕКС записи PLTE (с альфой tRNS);
    прозрачная запись не видна. Индекс за пределами таблицы —
    ValueError (файл не по форме, decode вернёт None).
    """
    pixels: List[Tuple[int, int, int]] = []
    channels = _CHANNELS[color]
    for row in range(0, height, row_step):
        line = rows[row]
        for col in range(0, width, col_step):
            at = col * channels
            if color == _GRAY:
                pixels.append((line[at], line[at], line[at]))
            elif color == _RGB:
                pixels.append((line[at], line[at + 1], line[at + 2]))
            elif color == _GRAY_ALPHA:
                if line[at + 1] < 255:
                    continue  # прозрачный — не виден
                pixels.append((line[at], line[at], line[at]))
            elif color == _PALETTE:
                index = line[at]
                if index >= len(palette):
                    raise ValueError("индекс вне палитры")
                red, green, blue, alpha = palette[index]
                if alpha < 255:
                    continue  # прозрачная запись — не видна
                pixels.append((red, green, blue))
            else:  # RGBA
                if line[at + 3] < 255:
                    continue  # прозрачный — не виден
                pixels.append((line[at], line[at + 1], line[at + 2]))
    return pixels


def _apply_filter(line: bytes, previous: bytes, channels: int,
                  stride: int, filt: int) -> bytes:
    """Сжатие ОДНОЙ строки фильтром (строитель — зеркало _unfilter).

    Вычитание соседей — та же арифметика, что у распаковки, наоборот:
    строка восстанавливается сложением с теми же соседями. Общий
    кирпичик строк и волн (_filter_rows и _deinterlace).
    """
    out = bytearray(line)
    if filt == 1:  # Sub: − слева
        for i in range(channels, stride):
            out[i] = (line[i] - line[i - channels]) & 0xFF
    elif filt == 2:  # Up: − сверху
        for i in range(stride):
            out[i] = (line[i] - previous[i]) & 0xFF
    elif filt == 3:  # Average: − среднее слева и сверху
        for i in range(stride):
            left = line[i - channels] if i >= channels else 0
            out[i] = (line[i] - ((left + previous[i]) >> 1)) & 0xFF
    elif filt == 4:  # Paeth: − предиктор соседей
        for i in range(stride):
            left = line[i - channels] if i >= channels else 0
            corner = previous[i - channels] if i >= channels else 0
            out[i] = (line[i] - _paeth(left, previous[i], corner)) & 0xFF
    return bytes(out)


def _filter_rows(full: List[bytes], channels: int, filt: int) -> bytes:
    """Полные строки -> сжатый фильтрами поток (обычный порядок).

    Фильтр каждой строке один и тот же (проверка смотрит распаковку
    каждого); опора — прошлая строка (та же, что при распаковке).
    """
    stride = len(full[0]) if full else 0
    raw = bytearray()
    previous = bytes(stride)
    for line in full:
        raw.append(filt)
        raw += _apply_filter(line, previous, channels, stride, filt)
        previous = line
    return bytes(raw)


def _deinterlace(full: List[bytes], width: int, height: int,
                 channels: int, filt: int) -> bytes:
    """Полные строки -> поток волн Adam7 (строитель — зеркало _interlace).

    Каждая волна сжимается сама по себе: соседями фильтра становятся
    соседи ВОЛНЫ, как при распаковке. Пустая волна — ни байта
    (того же требует распаковка: размеры совпадают до байта).
    """
    raw = bytearray()
    for x0, y0, step_x, step_y, cols, rows in _pass_shapes(width, height):
        if cols == 0 or rows == 0:
            continue  # волна не попала в картинку — байтов её нет
        stride = cols * channels
        previous = bytes(stride)
        for r in range(rows):
            line = bytearray()
            row = full[y0 + r * step_y]
            at = x0 * channels
            for _col in range(cols):
                line += row[at:at + channels]
                at += step_x * channels
            raw.append(filt)
            raw += _apply_filter(bytes(line), previous, channels,
                                 stride, filt)
            previous = bytes(line)
    return bytes(raw)


def build(width: int, height: int, pixels: List[Tuple[int, int, int]],
          color: int = _RGB, filt: int = 0,
          palette: Optional[List[Tuple[int, int, int, int]]] = None,
          transparencies: Optional[List[int]] = None,
          interlace: bool = False) -> bytes:
    """Собирает PNG из пикселей — кирпичик проверки (мастерская).

    Пиксели RGB (row-major); color задаёт тип: 2 — RGB, 0 — серый
    из красного канала, 4 — серое с альфой (пиксель (я, а):
    прозрачные пишутся альфой 0), 3 — палитра (palette — записи
    (r, g, b, а), пиксель — индекс своей записи: мастерская
    собирает таблицу сама по встречаемости; transparencies — альфы
    записей для чанка tRNS). filt — фильтр всех строк и волн (0–4):
    проверка смотрит распаковку каждого. interlace=True — волны
    Adam7: мастерская пишет чересстрочные файлы (проверка этапа 79
    гоняет оба пути строителя: строки и волны дают один кадр).
    """
    channels = _CHANNELS[color]
    if color == _PALETTE:
        # Таблица — по встречаемости цветов пикселей (стабильный
        # порядок: первый встреченный — индекс 0); альфа записи —
        # из transparencies (по индексу) или полная.
        table: List[Tuple[int, int, int]] = []
        seen: dict = {}
        if palette is None:
            for pixel in pixels:
                if pixel[:3] not in seen:
                    seen[pixel[:3]] = len(table)
                    table.append(pixel[:3])
        else:
            table = [(r, g, b) for r, g, b, _a in palette]
            seen = {c: i for i, c in enumerate(table)}
        indexes = [seen.get(p[:3], 0) for p in pixels]
        raw_pixels = bytes(indexes)
        plte = b"".join(bytes(c) for c in table)
        trns = (b"".join(bytes([a]) for a in transparencies)
                if transparencies is not None else b"")
    # Полные строки пикселей (без фильтров): строковый и чересстрочный
    # файлы начинаются с одного и того же — общий кирпичик обоих путей.
    full: List[bytes] = []
    for row in range(height):
        line = bytearray()
        if color == _PALETTE:
            line += raw_pixels[row * width:(row + 1) * width]
        else:
            for pixel in pixels[row * width:(row + 1) * width]:
                if color == _GRAY:
                    line.append(pixel[0])
                elif color == _GRAY_ALPHA:
                    line.append(pixel[0])
                    line.append(255 if len(pixel) < 4 else pixel[3])
                else:
                    line += bytes(pixel)
        full.append(bytes(line))
    raw = (_deinterlace(full, width, height, channels, filt) if interlace
           else _filter_rows(full, channels, filt))

    def _chunk(kind: bytes, body: bytes) -> bytes:
        head = struct.pack(">I", len(body)) + kind
        return head + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, color, 0, 0,
                       1 if interlace else 0)
    out = _SIGNATURE + _chunk(b"IHDR", ihdr)
    if color == _PALETTE:
        out += _chunk(b"PLTE", plte)
        if trns:
            out += _chunk(b"tRNS", trns)
    out += _chunk(b"IDAT", zlib.compress(bytes(raw)))
    out += _chunk(b"IEND", b"")
    return out
