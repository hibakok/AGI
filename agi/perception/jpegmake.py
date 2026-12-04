# -*- coding: utf-8 -*-
"""Строитель JPEG: ч/б, цветной и субдискретизация — этапы 81–83, R7.

Зеркало декодера jpeg.py (как png.build у PNG): мастерская собирает
НАСТОЯЩИЕ JPEG — маркеры, таблицы, поток Хаффмана по спецификации, —
и проверки гоняют декодер на своих файлах. Пиксели — тройки RGB;
color=False (этап 81) — Ч/Б из красного канала (как color=0
у png.build), color=True (этапы 82–83) — ЦВЕТНОЙ: RGB переводится
в YCbCr (jpegcolor.from_rgb), компоненты жмутся раздельными таблицами
квантования (яркость и цветоразности — как у реальных кодеров);
«sampling» задаёт субдискретизацию (этап 83): «4:4:4» — цвет
в полный размер, «4:2:2»/«4:2:0»/«4:4:0» — цвет крупнее яркости
(ячейка цвета — усреднение ячеек полной плоскости, честная замена
деталей их средним: глаз видит яркость точнее цвета — на этом стоит
весь формат). Блоки чередуются по MCU (порядок спецификации: MCU
слева направо и сверху вниз, внутри — компоненты SOF, у каждого свои
Hc×Vc блоков строками, потом столбцами).

«quant» задаёт таблицы: «tight» — все единицы (ближайший к без
потерь: теряется только округление DCT и цвета), «photo» —
стандартные таблицы Приложения K (яркость и цветоразности, честные
потери настоящего фото-сжатия). Коды Хаффмана — простые канонические
(все длины 8, код = номер по порядку; таблицы общие на все
компоненты — спецификация это разрешает). Биты — с распаковкой
0xFF 0x00 (stuffing), конец блока добивается единицами; «restart»
пишет маркеры RST каждые N MCU (проверка перезапусков DRI у декодера
живьём). Сбор символов — ЗЕРКАЛО кодирования: сброс предикторов
на перезапусках обязателен и там, иначе файл назовёт не все нужные
символы.

Модуль — ветвь восприятия: jpegdct, jpegcolor + стандартная
библиотека; никем не импортируется программой (только мастерской,
как png.build).
"""
from __future__ import annotations

import struct
from typing import Dict, Iterator, List, Tuple

from . import jpegcolor, jpegdct

# Стандартная таблица квантования яркости (Приложение K JPEG,
# естественный порядок 8×8) — «photo»-режим честных потерь.
STANDARD = (
    16, 11, 10, 16, 24, 40, 51, 61,
    12, 12, 14, 19, 26, 58, 60, 55,
    14, 13, 16, 24, 40, 57, 69, 56,
    14, 17, 22, 29, 51, 87, 80, 62,
    18, 22, 37, 56, 68, 109, 103, 77,
    24, 35, 55, 64, 81, 104, 113, 92,
    49, 64, 78, 87, 103, 121, 120, 101,
    72, 92, 95, 98, 112, 100, 103, 99,
)

# Стандартная таблица квантования цветоразностей (Приложение K):
# глаз видит яркость точнее цвета — цвет жмётся сильнее.
CHROMA = (
    17, 18, 24, 47, 99, 99, 99, 99,
    18, 21, 26, 66, 99, 99, 99, 99,
    24, 26, 56, 99, 99, 99, 99, 99,
    47, 66, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
    99, 99, 99, 99, 99, 99, 99, 99,
)

# Субдискретизация: (H, V) каждого компонента (Y, Cb, Cr). Hmax×Vmax
# блоков яркости на MCU; цветоразности с фактором 1 — крупнее.
SAMPLINGS = {
    "4:4:4": ((1, 1), (1, 1), (1, 1)),
    "4:2:2": ((2, 1), (1, 1), (1, 1)),
    "4:2:0": ((2, 2), (1, 1), (1, 1)),
    "4:4:0": ((1, 2), (1, 1), (1, 1)),
}


def _round(value: float) -> int:
    """Округление от нуля (как у квантователей JPEG): 0.5 -> 1, −0.5 -> −1."""
    return int(value + 0.5) if value >= 0 else int(value - 0.5)


def _amplitude_bits(value: int, size: int) -> int:
    """Амплитуда в size бит (честная схема JPEG, зеркало jpeghuff).

    Положительное — само собой, отрицательное — «все нули в младших
    битах» (−1 кодируется нулём при size=1).
    """
    if value >= 0:
        return value
    return value + (1 << size) - 1


def _table(mode: str, chroma: bool = False) -> List[int]:
    """Таблица квантования по режиму: «tight» (единицы) / «photo»."""
    if mode == "tight":
        return [1] * 64
    return list(CHROMA if chroma else STANDARD)


def _segment(marker: int, body: bytes) -> bytes:
    """Сегмент-маркер с длиной: FF <маркер> <длина+2> <тело>."""
    return bytes((0xFF, marker)) + struct.pack(">H", len(body) + 2) + body


class _Bits:
    """Запись битов (старший первым) с распаковкой 0xFF 0x00."""

    def __init__(self):
        self.acc = 0
        self.count = 0
        self.out = bytearray()

    def put(self, value: int, bits: int) -> None:
        """bits бит значения (bits 0 — ничего, амплитуды size 0)."""
        if bits <= 0:
            return
        self.acc = (self.acc << bits) | (value & ((1 << bits) - 1))
        self.count += bits
        while self.count >= 8:
            self.count -= 8
            byte = (self.acc >> self.count) & 0xFF
            self.out.append(byte)
            if byte == 0xFF:
                self.out.append(0x00)  # stuffing: FF в данных — не маркер
        self.acc &= (1 << self.count) - 1

    def flush(self) -> None:
        """Добить остаток единицами до границы байта (спецификация)."""
        if self.count:
            self.put((1 << (8 - self.count)) - 1, 8 - self.count)


def _plane_blocks(values: List[int], width: int, height: int,
                   quant: List[int]) -> List[List[int]]:
    """Квантованные DCT-коэффициенты блоков одной плоскости.

    Края добиваются до кратности 8 повторением крайнего пикселя
    (декодер честно выбросит лишние пиксели за краем). Выход — список
    блоков по 64 коэффициента в естественном порядке.
    """
    blocks: List[List[int]] = []
    for block_row in range((height + 7) // 8):
        for block_col in range((width + 7) // 8):
            samples = []
            for y in range(8):
                row = min(block_row * 8 + y, height - 1)
                base = row * width
                for x in range(8):
                    col = min(block_col * 8 + x, width - 1)
                    samples.append(values[base + col])
            frequencies = jpegdct.fdct(samples)
            blocks.append([_round(value / quant[i])
                           for i, value in enumerate(frequencies)])
    return blocks


def _sample_plane(values: List[int], width: int, height: int, h: int, v: int,
                  hmax: int, vmax: int) -> List[int]:
    """Плоскость компонента (своя сетка) из полноразмерной плоскости.

    Субдискретизация: ячейка компонента с факторами (h, v) против общих
    (hmax, vmax) обслуживает hmax/h × vmax/v ячеек полной плоскости —
    их честное среднее (округление половиной вверх). Факторы равны
    общим — пиксель один в один (яркость не трогается).
    """
    comp_w = (width * h + hmax - 1) // hmax
    comp_h = (height * v + vmax - 1) // vmax
    out: List[int] = []
    for cy in range(comp_h):
        row_start = (cy * vmax + v - 1) // v
        row_end = min(((cy + 1) * vmax + v - 1) // v - 1, height - 1)
        for cx in range(comp_w):
            col_start = (cx * hmax + h - 1) // h
            col_end = min(((cx + 1) * hmax + h - 1) // h - 1, width - 1)
            total = 0
            count = 0
            for row in range(row_start, row_end + 1):
                base = row * width
                for col in range(col_start, col_end + 1):
                    total += values[base + col]
                    count += 1
            out.append((total + count // 2) // count)
    return out


def _pad(values: List[int], width: int, height: int, need_w: int,
         need_h: int) -> List[int]:
    """Добивка плоскости до need_w×need_h повторением края (MCU).

    MCU обязан быть целым: последний блок компонента читается целиком,
    а пиксели за краем декодер честно выбросит.
    """
    if width >= need_w and height >= need_h:
        return values
    out: List[int] = []
    for row in range(need_h):
        base = min(row, height - 1) * width
        for col in range(need_w):
            out.append(values[base + min(col, width - 1)])
    return out


def _block_symbols(quantized: List[int]) -> List[Tuple[int, int]]:
    """AC-пары блока: [(символ «пробег/размер», амплитуда), …].

    Зигзаг-обход (jpegdct.natural_to_zigzag), нули — пробегами
    (16 и больше — ZRL-парами), конец блока с нулями — EOB. Амплитуда
    ZRL и EOB — 0 (бита под неё нет).
    """
    zigzag = jpegdct.natural_to_zigzag(quantized)
    pairs: List[Tuple[int, int]] = []
    run = 0
    for i in range(1, 64):
        value = zigzag[i]
        if value == 0:
            run += 1
            continue
        while run > 15:
            pairs.append((0xF0, 0))  # ZRL — шестнадцать нулей
            run -= 16
        pairs.append(((run << 4) | abs(value).bit_length(), value))
        run = 0
    if run:
        pairs.append((0x00, 0))  # EOB — нули до конца блока
    return pairs


def _codes(symbols: set) -> Tuple[Dict[int, int], List[int]]:
    """Простые канонические коды: все длины 8, код = номер по порядку.

    Символов у JPEG не бывает больше 256 (DC — 12 категорий,
    AC — 152 пары + EOB + ZRL), длины 8 хватает всегда; порядок —
    возрастание: каноническое правило читает их тем же порядком.
    """
    ordered = sorted(symbols)
    if not ordered or len(ordered) > 256:
        raise ValueError("символов больше, чем кодов")
    return {symbol: index for index, symbol in enumerate(ordered)}, ordered


def _mcu_stream(blocks_list: List[List[List[int]]], factors,
                mcus_x: int, mcus_y: int
                ) -> Iterator[Tuple[int, int, List[int]]]:
    """Порядок блоков потока: (номер MCU, индекс компонента, блок).

    Порядок спецификации: MCU слева направо и сверху вниз, внутри MCU
    компоненты в порядке SOF, у каждого Hc×Vc своих блоков (строками,
    потом столбцами). Номер MCU несут перезапуски (RST — на границах).
    """
    for mcu_row in range(mcus_y):
        for mcu_col in range(mcus_x):
            for index, (h, v) in enumerate(factors):
                blocks = blocks_list[index]
                blocks_x = mcus_x * h
                for vy in range(v):
                    for hx in range(h):
                        row = mcu_row * v + vy
                        col = mcu_col * h + hx
                        yield (mcu_row * mcus_x + mcu_col, index,
                               blocks[row * blocks_x + col])


def _symbols(stream: Iterator[Tuple[int, int, List[int]]], restart: int,
             comp_count: int) -> Tuple[set, set]:
    """Использованные символы всех компонентов (DC-категории, AC-пары).

    ЗЕРКАЛО кодирования: сброс предикторов на границах MCU
    с перезапуском обязателен и здесь, иначе файл назовёт не все
    нужные символы.
    """
    dc_symbols, ac_symbols = set(), set()
    previous = [0] * comp_count
    last_mcu = -1
    for mcu, index, quantized in stream:
        if restart and mcu > 0 and mcu != last_mcu and mcu % restart == 0:
            previous = [0] * comp_count
        last_mcu = mcu
        dc_symbols.add(abs(quantized[0] - previous[index]).bit_length())
        previous[index] = quantized[0]
        for symbol, _value in _block_symbols(quantized):
            ac_symbols.add(symbol)
    return dc_symbols, ac_symbols


def _write_component(bits: _Bits, quantized: List[int],
                     dc_codes: Dict[int, int], ac_codes: Dict[int, int],
                     previous: int) -> int:
    """Блок одного компонента в поток (DC-разность + AC-пары).

    Возвращает новый предиктор DC компонента.
    """
    diff = quantized[0] - previous
    size = abs(diff).bit_length()
    bits.put(dc_codes[size], 8)
    if size:
        bits.put(_amplitude_bits(diff, size), size)
    for symbol, value in _block_symbols(quantized):
        bits.put(ac_codes[symbol], 8)
        if symbol & 0x0F:
            bits.put(_amplitude_bits(value, symbol & 0x0F), symbol & 0x0F)
    return quantized[0]


def build(width: int, height: int, pixels: List[Tuple[int, int, int]],
          quant: str = "tight", restart: int = 0, color: bool = False,
          sampling: str = "4:4:4") -> bytes:
    """Собирает JPEG из пикселей — кирпичик проверки (мастерская).

    Пиксели RGB (row-major); color=False — ч/б (красный канал, один
    компонент), color=True — цветной: RGB → YCbCr, раздельные таблицы
    квантования (яркость — слот 0, цветоразности — слот 1), блоки
    чередуются по MCU. sampling (с цветом): «4:4:4» — цвет в полный
    размер, «4:2:2»/«4:2:0»/«4:4:0» — цвет крупнее яркости (усреднение
    ячеек — честная субдискретизация формата). quant — таблицы
    («tight» / «photo»); restart > 0 — маркеры перезапуска RST каждые
    N MCU (DRI в файле, предикторы DC всех компонентов честно
    обнуляются на границах — как у декодера). Файл честный: SOI, DQT,
    SOF0, DHT, SOS, поток, EOI.
    """
    if width <= 0 or height <= 0 or len(pixels) != width * height:
        raise ValueError("пиксели не сходятся с размерами")
    if color:
        if sampling not in SAMPLINGS:
            raise ValueError("не знаю сэмплинг " + sampling)
        factors = SAMPLINGS[sampling]
        ycc = [jpegcolor.from_rgb(*pixel) for pixel in pixels]
        full = [[item[part] for item in ycc] for part in range(3)]
        quants = [_table(quant), _table(quant, chroma=True),
                  _table(quant, chroma=True)]
        frame = bytes([3]) + bytes(
            value for number, (h, v) in enumerate(factors)
            for value in (number + 1, h << 4 | v,
                          0 if number == 0 else 1))
        scan_head = bytes([3, 1, 0x00, 2, 0x00, 3, 0x00, 0, 63, 0])
    else:
        factors = ((1, 1),)
        full = [[pixel[0] for pixel in pixels]]
        quants = [_table(quant)]
        frame = bytes([1, 1, 0x11, 0])
        scan_head = bytes([1, 1, 0x00, 0, 63, 0])
    hmax = max(h for h, _v in factors)
    vmax = max(v for _h, v in factors)
    mcus_x = (width + 8 * hmax - 1) // (8 * hmax)
    mcus_y = (height + 8 * vmax - 1) // (8 * vmax)
    # Плоскости компонентов: своя сетка (субдискретизация) + добивка
    # до целых MCU повторением края.
    planes = []
    for part, (h, v) in enumerate(factors):
        plane = _sample_plane(full[part], width, height, h, v, hmax, vmax)
        planes.append(_pad(plane, (width * h + hmax - 1) // hmax,
                           (height * v + vmax - 1) // vmax,
                           mcus_x * h * 8, mcus_y * v * 8))
    blocks_list = [_plane_blocks(plane, mcus_x * h * 8, mcus_y * v * 8,
                                  table)
                   for plane, (h, v), table
                   in zip(planes, factors, quants)]
    dc_symbols, ac_symbols = _symbols(
        _mcu_stream(blocks_list, factors, mcus_x, mcus_y),
        restart, len(factors))
    dc_codes, dc_ordered = _codes(dc_symbols)
    ac_codes, ac_ordered = _codes(ac_symbols)

    out = bytearray(b"\xFF\xD8")  # SOI
    # Таблицы квантования по НОМЕРАМ (не по содержимому — дубликаты
    # честно пишутся, SOF ссылается на номера): ч/б — одна (0), цвет —
    # две (0 яркость, 1 цветоразности).
    quant_tables = ([(0, quants[0])] if not color
                    else [(0, quants[0]), (1, quants[1])])
    quant_segment = bytearray()
    for number, table in quant_tables:
        quant_segment += bytes([number]) + bytes(
            jpegdct.natural_to_zigzag(list(table)))
    out += _segment(0xDB, bytes(quant_segment))
    out += _segment(0xC0, bytes([8]) + struct.pack(">HH", height, width)
                    + frame)
    counts = [0] * 16
    counts[7] = len(dc_ordered)  # все коды — длина 8
    out += _segment(0xC4, bytes([0x00]) + bytes(counts) + bytes(dc_ordered))
    counts = [0] * 16
    counts[7] = len(ac_ordered)
    out += _segment(0xC4, bytes([0x10]) + bytes(counts) + bytes(ac_ordered))
    if restart:
        out += _segment(0xDD, struct.pack(">H", restart))
    out += _segment(0xDA, scan_head)

    bits = _Bits()
    previous = [0] * len(factors)
    last_mcu = -1
    for mcu, index, quantized in _mcu_stream(blocks_list, factors,
                                             mcus_x, mcus_y):
        if restart and mcu > 0 and mcu != last_mcu and mcu % restart == 0:
            bits.flush()
            number = (mcu // restart - 1) % 8
            out += bits.out + bytes((0xFF, 0xD0 + number))
            bits = _Bits()
            previous = [0] * len(previous)  # предикторы обнуляются
        last_mcu = mcu
        previous[index] = _write_component(bits, quantized, dc_codes,
                                           ac_codes, previous[index])
    bits.flush()
    out += bits.out
    out += b"\xFF\xD9"  # EOI
    return bytes(out)
