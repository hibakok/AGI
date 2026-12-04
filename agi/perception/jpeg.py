# -*- coding: utf-8 -*-
"""Декодер JPEG: маркеры, таблицы, сборка кадра — этапы 81–83, R7.

JPEG — последний ходовой формат реальных картинок. Файл — цепочка
сегментов-маркеров (FF …): SOI, DQT (таблица квантования), SOF0 (кадр),
DHT (таблицы Хаффмана), SOS (начало данных), EOI; между SOS и EOI —
сжатый поток коэффициентов (биты и коды — jpeghuff.py, математика —
jpegdct.py, цвет — jpegcolor.py).

Этап 81 понял БАЗОВЫЙ ЧЁРНО-БЕЛЫЙ JPEG (один компонент). Этап 82
достроил ЦВЕТНОЙ 4:4:4 (SOF0, три компонента YCbCr, все сэмплинги
1×1, один блок каждого компонента на MCU — чередование по
спецификации): фото и снимки реального мира. Субдискретизация
(4:2:0 и родня) — следующий этап, честный отказ; 12 бит,
прогрессивный, арифметическое кодирование — то же.

Честные границы (None — «не смог посмотреть», не выдумывая):

- файл не по форме: нет SOI/EOI (обрезан), мусор после EOI, длина
  сегмента за краем файла, таблиц меньше, чем нужно, поток кончился
  посреди блока, маркер посреди блока, коды Хаффмана длиннее 16 бит,
  компоненты SOS не совпадают с SOF;
- потолок MAX_JPEG_PIXELS: поток читается по всем блокам картинки
  (порядок последовательный — пропускать нельзя), гигантские файлы
  честно не тянет средний ПК (тот же потолок, что у PNG).

Кирпичик экономии среднего ПК: поток читается ЦЕЛИКОМ, но обратное
DCT считается только для блоков, попавших в сетку просмотра
(frame.plan) — у сетки шаг больше единицы, и большинство блоков
не нужно вовсе. Ошибки — None: декодер никогда не падает. Модуль —
ветвь восприятия: frame + братья по ветви + стандартная библиотека.
"""
from __future__ import annotations

from typing import List, NamedTuple, Optional, Tuple

from . import jpegcolor, jpegdct, jpeghuff
from .frame import MAX_SIDE, Image

# Потолок пикселей — тот же, что у PNG (честная граница «не тяну»):
# поток Хаффмана читается по каждому блоку, и миллионы пикселей
# заняли бы секунды на среднем ПК.
MAX_JPEG_PIXELS = 500000

# Маркеры: начало/конец файла и сегменты с длиной (спецификация JPEG).
_SOI, _EOI = 0xD8, 0xD9
_DQT, _DHT, _SOF, _SOS, _DRI = 0xDB, 0xC4, 0xC0, 0xDA, 0xDD


class _Comp(NamedTuple):
    """Компонент кадра: сэмплинг, таблицы и своя плоскость (порядок SOF)."""

    ident: int
    h: int                          # фактор сэмплинга по горизонтали (1–2)
    v: int                          # фактор сэмплинга по вертикали (1–2)
    width: int                      # ширина плоскости компонента (≤ кадра)
    height: int                     # высота плоскости компонента
    quant: List[int]                # таблица квантования, естественный порядок
    dc: jpeghuff.HuffmanTable      # таблица DC-разностей компонента
    ac: jpeghuff.HuffmanTable       # таблица AC-пар компонента


class _Plan(NamedTuple):
    """Разобранный файл: всё, что нужно для чтения потока блоков."""

    width: int
    height: int
    components: List[_Comp]        # 1 — ч/б, 3 — цветной 4:4:4 (Y, Cb, Cr)
    scan: bytes                    # сжатый поток (между SOS и EOI)
    restart: int                   # интервал DRI (0 — маркеров нет)


def _tables(body: bytes) -> Optional[Tuple[dict, dict]]:
    """Таблицы Хаффмана из сегмента DHT: (DC-словарь, AC-словарь) / None.

    Один сегмент может нести несколько таблиц (каждая: байт класс/номер,
    16 счётчиков длин, символы). Класс 0 — DC, 1 — AC; номер — слот.
    Кривая таблица (символов не хватает или лишок) — None.
    """
    dc, ac = {}, {}
    offset = 0
    while offset < len(body):
        if offset + 17 > len(body):
            return None
        kind = body[offset]
        counts = list(body[offset + 1:offset + 17])
        total = sum(counts)
        if offset + 17 + total > len(body):
            return None
        symbols = list(body[offset + 17:offset + 17 + total])
        try:
            table = jpeghuff.HuffmanTable(counts, symbols)
        except jpeghuff.StreamError:
            return None
        if kind >> 4:
            ac[kind & 0x0F] = table
        else:
            dc[kind & 0x0F] = table
        offset += 17 + total
    return dc, ac


def _quant(body: bytes) -> Optional[dict]:
    """Таблицы квантования из DQT: словарь «номер -> 64 значений» / None.

    Значения лежат зигзагом (спецификация) — перевод в естественный
    порядок делает jpegdct.zigzag_to_natural. 16-битные таблицы — None
    (честный отказ: 8-битный базовый JPEG). Цветной файл несёт две
    таблицы (яркость и цветоразности), ч/б — одну.
    """
    tables = {}
    offset = 0
    while offset < len(body):
        if offset + 65 > len(body):
            return None
        kind = body[offset]
        if kind >> 4:
            return None  # 16 бит — не понимаю
        values = jpegdct.zigzag_to_natural(list(body[offset + 1:offset + 65]))
        if not values:
            return None
        tables[kind & 0x0F] = values
        offset += 65
    return tables


def _frame(body: bytes) -> Optional[Tuple[int, int, List[Tuple[int, int, int]]]]:
    """Кадр из SOF0: (ширина, высота, [(id, сэмплинг, таблица), …]) / None.

    Базовый JPEG: точность 8, один компонент (ч/б) или три (цветной),
    сэмплинг каждого — факторы 1–2 по обеим сторонам (4:4:4, 4:2:2,
    4:2:0, 4:4:0 и родня; субдискретизация — цвет крупнее яркости,
    глаз видит яркость точнее цвета); факторы больше двух — редкие
    форматы, честный None. Таблица квантования — номер любая.
    Иное число компонентов и 12 бит — None.
    """
    if len(body) < 6:
        return None
    precision, height, width, count = (
        body[0], (body[1] << 8) | body[2], (body[3] << 8) | body[4], body[5])
    if precision != 8 or count not in (1, 3):
        return None
    if len(body) != 6 + 3 * count:
        return None
    components = []
    for index in range(count):
        comp, sampling, table = body[6 + 3 * index:9 + 3 * index]
        if not (1 <= sampling >> 4 <= 2 and 1 <= sampling & 0x0F <= 2):
            return None  # факторы 3+ — редкий формат, честный отказ
        if count == 1 and sampling != 0x11:
            return None  # в ч/б сэмплинг не бывает
        components.append((comp, sampling, table))
    if width <= 0 or height <= 0:
        return None
    if width > MAX_SIDE or height > MAX_SIDE:
        return None
    if width * height > MAX_JPEG_PIXELS:
        return None
    return width, height, components


def _start(body: bytes, frame: Optional[Tuple[int, int, List[Tuple[int, int, int]]]]
           ) -> Optional[List[Tuple[int, int, int]]]:
    """Заголовок скана SOS: [(id компонента, Td, Ta), …] / None.

    Базовый СЧЁТНЫЙ скан: компонентов столько же, сколько в кадре,
    и в том же порядке (чередование по спецификации), спектр 0…63,
    точность Ah/Al=0. Таблицы Td/Ta — слоты DHT (свои у каждого
    компонента: у реальных файлов яркость и цвет часто жмутся разными
    таблицами). Иное — None.
    """
    if frame is None or len(body) < 4 or body[0] != len(frame[2]):
        return None
    if len(body) != 4 + 2 * body[0]:
        return None
    if body[1 + 2 * body[0]] != 0 or body[2 + 2 * body[0]] != 63 \
            or body[3 + 2 * body[0]] != 0:
        return None
    order = []
    for index in range(body[0]):
        comp, tables = body[1 + 2 * index:3 + 2 * index]
        if comp != frame[2][index][0]:
            return None  # не тот компонент — скан не по форме
        order.append((comp, tables >> 4, tables & 0x0F))
    return order


def _plan(data: bytes) -> Optional[_Plan]:
    """Разбор файла: маркеры до скана + поток до EOI / None.

    Порядок честен: SOI обязан открыть файл, EOI — закрыть (обрезанный
    файл и мусор после EOI не притворяются картинками — тот же закон,
    что у PNG с IEND). Сегменты APPn и COM пропускаются честно
    (длина несёт сам сегмент). Прогрессивный и всякий не-базовый
    SOF, 12 бит, субдискретизация — None: файл понят, но не этим
    этапом. Таблиц меньше, чем просят компоненты, — None.
    """
    if len(data) < 4 or data[0] != 0xFF or data[1] != _SOI:
        return None
    quant: dict = {}
    dc_tables: dict = {}
    ac_tables: dict = {}
    frame: Optional[Tuple[int, int, List[Tuple[int, int, int]]]] = None
    restart = 0
    scan: Optional[bytes] = None
    order: Optional[List[Tuple[int, int, int]]] = None
    pos = 2
    while pos + 1 < len(data):
        if data[pos] != 0xFF:
            return None  # вне сегментов данных не бывает
        marker = data[pos + 1]
        if marker == _EOI:
            return None  # конец раньше скана — файла нет
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            return None  # RST/TEM вне скана не бывают
        if pos + 4 > len(data):
            return None
        length = (data[pos + 2] << 8) | data[pos + 3]
        if length < 2 or pos + 2 + length > len(data):
            return None
        body = data[pos + 4:pos + 2 + length]
        after = pos + 2 + length
        if marker == _DQT:
            found = _quant(body)
            if found is None:
                return None
            quant.update(found)
        elif marker == _DHT:
            found = _tables(body)
            if found is None:
                return None
            dc_tables.update(found[0])
            ac_tables.update(found[1])
        elif marker == _SOF:
            if frame is not None:
                return None  # два кадра в одном файле
            frame = _frame(body)
            if frame is None:
                return None
        elif marker == _DRI:
            if len(body) != 2:
                return None
            restart = (body[0] << 8) | body[1]
        elif marker == _SOS:
            order = _start(body, frame)
            if order is None:
                return None
            end = data.find(b"\xFF\xD9", after)
            if end < 0:
                return None  # EOI нет — файл обрезан
            if end + 2 != len(data):
                return None  # мусор после EOI — файл не по форме
            scan = data[after:end]
            break
        elif 0xC0 <= marker <= 0xCF:
            return None  # прогрессивный/расширенный/арифметика — не этап
        # остальные сегменты (APPn, COM) — пропускаются честно
        pos = after
    if frame is None or scan is None or order is None:
        return None
    width, height = frame[0], frame[1]
    hmax = max(sampling >> 4 for _id, sampling, _t in frame[2])
    vmax = max(sampling & 0x0F for _id, sampling, _t in frame[2])
    components: List[_Comp] = []
    for index, (_comp, td, ta) in enumerate(order):
        ident, sampling, table = frame[2][index]
        quant_table = quant.get(table)
        if quant_table is None or td not in dc_tables or ta not in ac_tables:
            return None  # таблиц меньше, чем просят компоненты
        components.append(_Comp(
            ident, sampling >> 4, sampling & 0x0F,
            (width * (sampling >> 4) + hmax - 1) // hmax,
            (height * (sampling & 0x0F) + vmax - 1) // vmax,
            quant_table, dc_tables[td], ac_tables[ta]))
    return _Plan(width, height, components, scan, restart)


def header(data: bytes) -> Optional[Tuple[int, int]]:
    """Заголовок JPEG: (ширина, высота) / None.

    Полный разбор _plan (честность: файл, который header принял,
    decode обязан прочесть или честно отказаться — граница одна).
    """
    plan = _plan(data)
    if plan is None:
        return None
    return plan.width, plan.height


def _hit(start: int, end: int, step: int) -> bool:
    """Есть ли число сетки (кратное step) в диапазоне start…end.

    Кирпичик «нужен ли блок»: сетка просмотра (frame.plan) задаёт шаг,
    блок нужен, если хоть одна его строка/столбец попадает в сетку.
    """
    if start > end:
        return False
    return ((start + step - 1) // step) * step <= end


def _luma_span(block_at: int, factor: int, total: int,
               bound: int) -> Tuple[int, int]:
    """Диапазон строк КАДРА для 8 строк плоскости компонента.

    Компонент с фактором factor (Hc/Vc) против общего total (Hmax/Vmax):
    строка компонента служит total/factor строк кадра — субдискретизация
    хранит цвет крупнее яркости. factor == total — строки кадра один
    в один (яркость 4:4:4). Конец честно обрезается границей кадра.
    """
    start = (block_at * total + factor - 1) // factor
    end = ((block_at + 8) * total + factor - 1) // factor - 1
    return start, min(end, bound - 1)


def _needed(comp: _Comp, y0: int, x0: int, width: int, height: int,
            row_step: int, col_step: int, hmax: int, vmax: int) -> bool:
    """Попадает ли блок 8×8 компонента в сетку просмотра (frame.plan)?

    Поток читается по всем блокам подряд (порядок строгий), но DCT
    считается только для нужных — диапазон строк/столбцов КУБА
    (в координатах кадра, _luma_span) пересекается с сеткой.
    """
    rows = _luma_span(y0, comp.v, vmax, height)
    cols = _luma_span(x0, comp.h, hmax, width)
    return (_hit(rows[0], rows[1], row_step)
            and _hit(cols[0], cols[1], col_step))


def _scatter(plane: bytearray, samples: List[int], y0: int, x0: int,
             width: int, height: int) -> None:
    """Пиксели блока -> плоскость компонента (в его координатах)."""
    for row in range(y0, min(y0 + 8, height)):
        base = row * width
        for col in range(x0, min(x0 + 8, width)):
            plane[base + col] = samples[(row - y0) * 8 + (col - x0)]


def decode(data: bytes, row_step: int = 1, col_step: int = 1
           ) -> Optional[Image]:
    """Байты JPEG -> кадр (пиксели сетки) / None (не понял).

    Порядок: разбор маркеров (_plan) -> поток MCU слева направо
    и сверху вниз (MCU — Hmax×Vmax блоков яркости: 4:4:4 — один,
    4:2:0 — четыре) -> каждый MCU: блоки компонентов в порядке SOF,
    у каждого Hc×Vc своих (яркость — все, цветоразности — меньше:
    субдискретизация) -> коэффициенты (jpeghuff.block), деквантование
    таблицей компонента, DCT (jpegdct.idct) и пиксели в СВОЮ плоскость
    — только если блок попал в сетку просмотра. Маркеры перезапуска
    (DRI) обнуляют предикторы всех компонентов. Плоскости собираются
    в пиксели сетки: ч/б — тройкой (я, я, я); цвет — каждый компонент
    читается СВОЕЙ точкой (строка кадра y идёт к строке y·Vc/Vmax
    компонента — replication, честная ближайшая; яркость с факторами
    меньше максимальных читается так же честно укрупнённой).
    Ошибка потока — None: обрезан или не по форме, выдумывать нельзя.
    """
    plan = _plan(data)
    if plan is None:
        return None
    width, height = plan.width, plan.height
    hmax = max(comp.h for comp in plan.components)
    vmax = max(comp.v for comp in plan.components)
    mcus_x = (width + 8 * hmax - 1) // (8 * hmax)
    mcus_y = (height + 8 * vmax - 1) // (8 * vmax)
    reader = jpeghuff.BitReader(plan.scan)
    planes = [bytearray(comp.width * comp.height)
              for comp in plan.components]
    predictors = [0] * len(plan.components)
    done = 0
    try:
        for mcu_row in range(mcus_y):
            for mcu_col in range(mcus_x):
                if plan.restart and done and done % plan.restart == 0:
                    number = (done // plan.restart - 1) % 8
                    if not reader.restart(number):
                        return None  # потеря синхронизации — не по форме
                    predictors = [0] * len(predictors)
                for index, comp in enumerate(plan.components):
                    for vy in range(comp.v):
                        for hx in range(comp.h):
                            values, predictors[index] = jpeghuff.block(
                                reader, predictors[index], comp.dc, comp.ac)
                            y0 = (mcu_row * comp.v + vy) * 8
                            x0 = (mcu_col * comp.h + hx) * 8
                            if _needed(comp, y0, x0, width, height,
                                       row_step, col_step, hmax, vmax):
                                samples = jpegdct.idct(
                                    [value * comp.quant[i]
                                     for i, value in enumerate(values)])
                                _scatter(planes[index], samples, y0, x0,
                                         comp.width, comp.height)
                done += 1
    except jpeghuff.StreamError:
        return None
    pixels = []
    if len(planes) == 1:
        for row in range(0, height, row_step):
            base = row * width
            for col in range(0, width, col_step):
                gray = planes[0][base + col]
                pixels.append((gray, gray, gray))
    else:
        luma_comp, cb_comp, cr_comp = plan.components
        for row in range(0, height, row_step):
            luma_row = row * luma_comp.v // vmax
            cb_row = row * cb_comp.v // vmax
            cr_row = row * cr_comp.v // vmax
            for col in range(0, width, col_step):
                luma = planes[0][luma_row * luma_comp.width
                                + col * luma_comp.h // hmax]
                blue = planes[1][cb_row * cb_comp.width
                                 + col * cb_comp.h // hmax]
                red = planes[2][cr_row * cr_comp.width
                                + col * cr_comp.h // hmax]
                pixels.append(jpegcolor.to_rgb(luma, blue, red))
    return Image(width, height, pixels, width * height, len(pixels))
