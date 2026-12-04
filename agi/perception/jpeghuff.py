# -*- coding: utf-8 -*-
"""Биты и коды Хаффмана JPEG — этап 81, ступень R7.

JPEG жмёт коэффициенты DCT кодами переменной длины (Хаффман): частые
символы — короткие коды, редкие — длинные. Таблицы кодов лежат в файле
(сегмент DHT), и декодер обязан читать коды по битам, не зная заранее
их длины. Поток битов чтением и записью владеет этот модуль:

- BitReader — чтение битов из потока скана: старший бит первым
  (спецификация); байт 0xFF в потоке — особый: за ним обязан стоять
  0x00 (распаковка «stuffing»: настоящий байт 0xFF в данных), маркер
  перезапуска RST0–7 (FF D0–D7 — их ждут на границах блоков, посреди
  блока это потеря синхронизации — честная ошибка) или иной маркер
  (конец данных: если блоки не закончились — файл обрезан);
- HuffmanTable — каноническая таблица из DHT: 16 счётчиков длин
  и список символов; decode вытягивает код бит за битом и находит
  символ (словарь «длина+код -> символ»);
- block — декодирование ОДНОГО блока 8×8: DC-разность + AC-пары
  «пробег/размер», EOB и ZRL по спецификации; амплитуды — честная
  схема JPEG (отрицательные значения кодируются как «все нули в
  младших битах»).

Ошибки — исключения: читающий кирпичик не знает, что файл кончился,
а вызывающий (jpeg.decode) превращает любую в честное None (файл
не по форме — не выдумывать). Модуль — ветвь восприятия: только
стандартная библиотека, ничего про файлы и память.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from . import jpegdct


class StreamError(Exception):
    """Поток кончился или потерял синхронизацию — файл не по форме."""


class _End(StreamError):
    """Биты кончились до конца блока — файл обрезан."""


class BitReader:
    """Чтение битов из потока скана JPEG: старший бит первым."""

    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0     # позиция следующего байта
        self.acc = 0     # накопленный байт
        self.bits = 0    # сколько бит ещё не выдано

    def read_bit(self) -> int:
        """Один бит: 0/1. Кончились данные — _End (обрезан)."""
        if self.bits == 0:
            self.acc, self.bits = self._byte(), 8
        self.bits -= 1
        return (self.acc >> self.bits) & 1

    def read_bits(self, count: int) -> int:
        """count бит одним числом (старший первым)."""
        value = 0
        for _ in range(count):
            value = (value << 1) | self.read_bit()
        return value

    def align(self) -> None:
        """Выровняться на границу байта (недочитанные биты — мусор)."""
        self.bits = 0

    def restart(self, number: int) -> bool:
        """Съесть маркер перезапуска RST«number» на границе блока.

        Возвращает правду, если поток стоит ровно на нужном FF D0+number
        (после выравнивания): маркер съедается, декодер продолжает.
        Ложь — синхронизация потеряна: файл не по форме.
        """
        self.align()
        if self.pos + 1 >= len(self.data):
            return False
        if (self.data[self.pos] != 0xFF
                or self.data[self.pos + 1] != 0xD0 + number):
            return False
        self.pos += 2
        return True

    def _byte(self) -> int:
        """Следующий байт потока с распаковкой 0xFF 0x00 (stuffing)."""
        if self.pos >= len(self.data):
            raise _End()
        byte = self.data[self.pos]
        self.pos += 1
        if byte != 0xFF:
            return byte
        if self.pos >= len(self.data):
            raise _End()  # FF в самом конце — маркер обрезан
        nxt = self.data[self.pos]
        if nxt == 0x00:
            self.pos += 1  # распаковка: настоящий байт 0xFF
            return byte
        raise StreamError("маркер посреди блока")  # RST/иной — не данные


class HuffmanTable:
    """Каноническая таблица Хаффмана из сегмента DHT.

    DHT несёт 16 счётчиков (сколько кодов каждой длины 1–16) и символы
    в порядке кодов. Каноническое правило: первый код длины L следует
    за последним кодом длины L−1, умноженным на 2. Словарь
    «(длина, код) -> символ» делает декодирование одним чтением словаря
    на бит — быстро и без дерева.
    """

    def __init__(self, counts: List[int], symbols: List[int]):
        self.symbols = symbols
        self.lookup: Dict[Tuple[int, int], int] = {}
        code = 0
        index = 0
        for length in range(1, 17):
            for _ in range(counts[length - 1]):
                if index >= len(symbols):
                    raise StreamError("DHT: символов меньше, чем кодов")
                self.lookup[(length, code)] = symbols[index]
                index += 1
                code += 1
            code <<= 1
        if index != len(symbols):
            raise StreamError("DHT: символов больше, чем кодов")

    def decode(self, reader: BitReader) -> int:
        """Символ из потока: код вытягивается бит за битом."""
        code = 0
        for length in range(1, 17):
            code = (code << 1) | reader.read_bit()
            symbol = self.lookup.get((length, code))
            if symbol is not None:
                return symbol
        raise StreamError("код длиннее 16 бит")


def _amplitude(size: int, reader: BitReader) -> int:
    """Значение амплитуды из size бит (честная схема JPEG).

    Старший бит — знак: 0…0 в size битах — самое отрицательное,
    0…1 — следующее, 1…1 — самое положительное. size 0 — 0 (значения
    нет, только символ).
    """
    if size == 0:
        return 0
    code = reader.read_bits(size)
    if code < (1 << (size - 1)):
        return code - (1 << size) + 1
    return code


def block(reader: BitReader, dc_pred: int, dc_table: HuffmanTable,
          ac_table: HuffmanTable) -> Tuple[List[int], int]:
    """Декодирует один блок 8×8: (64 коэффициента, новый DC-предиктор).

    DC кодируется разностью с прошлым блоком (категория + амплитуда),
    AC — парами «пробег нулей / размер» по зигзагу: 0x00 — конец блока
    (EOB), 0xF0 — шестнадцать нулей подряд (ZRL). Выход — коэффициенты
    в естественном порядке (зигзаг переводит jpegdct), квантованные:
    деквантование — забота вызывающего (у него таблица).
    """
    values = [0] * 64  # естественный порядок
    size = dc_table.decode(reader)
    if size > 11:
        raise StreamError("DC-категория больше 11")
    dc = dc_pred + _amplitude(size, reader)
    values[0] = dc
    index = 1  # позиция зигзага следующего коэффициента
    while index <= 63:
        symbol = ac_table.decode(reader)
        run, size = symbol >> 4, symbol & 0x0F
        if size == 0:
            if run == 0:  # EOB — конец блока
                break
            if run == 15:  # ZRL — шестнадцать нулей
                index += 16
                if index > 64:
                    raise StreamError("ZRL за границу блока")
                continue
            raise StreamError("AC-символ без размера")
        if size > 10:
            raise StreamError("AC-размер больше 10")
        index += run
        if index > 63:
            raise StreamError("пробег за границу блока")
        values[jpegdct.ZIGZAG[index]] = _amplitude(size, reader)
        index += 1
    return values, dc
