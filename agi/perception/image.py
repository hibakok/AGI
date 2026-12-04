# -*- coding: utf-8 -*-
"""Загрузка картинки: реестр форматов и один вход ветви — этапы 74–81, R7.

Реестр суффиксов ветви восприятия: какой файл какая ветвь разбирает.
Сейчас — PPM (P3/P6, ppm.py), BMP (24 бита, bmp.py), PNG (8-битные
типы с фильтрами 0–4 и чересстрочностью Adam7, png.py — zlib
стандартной библиотеки) и JPEG (ч/б и цветной, jpeg.py — этапы 81–82);
новые форматы добавляются строкой в DECODERS — как команды в реестр
console/commands.py: одно место, один вход.

load — единственная дверь в ветвь для ядра (filefeed читает файлы
опыта): прочитать байты (system.files.read_bytes — надёжно, None
при ошибке), узнать формат по суффиксу (мгновенно, содержимое
не трогается), взять сетку (frame.plan — по заголовку, до разбора
пикселей) и декодировать только нужное. Сторонние форматы (WebP, GIF)
и нечитаемые файлы — None: вызывающий честно скажет «не смог
посмотреть», не выдумав картинку.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Dict, Optional

from ..system import files
from . import bmp, frame, jpeg, png, ppm

# Реестр декодеров: суффикс (маленькими буквами) -> модуль ветви.
# Новый формат — строка здесь + модуль рядом (методика, раздел 7).
# У JPEG два суффикса (.jpg/.jpeg), модуль один.
DECODERS: Dict[str, Callable] = {
    ".ppm": ppm,
    ".bmp": bmp,
    ".png": png,
    ".jpg": jpeg,
    ".jpeg": jpeg,
}


def suffix_of(name: str) -> str:
    """Суффикс файла маленькими буквами: «КОТ.PPM» -> «.ppm»."""
    return Path(name).suffix.lower()


def is_image(name: str) -> bool:
    """Правда ли, что файл — картинка ветви (по имени, без чтения)."""
    return suffix_of(name) in DECODERS


def _head(data: bytes, module) -> Optional[tuple]:
    """Заголовок файла декодером: (ширина, высота) / None."""
    found = module.header(data)
    if found is None:
        return None
    if module is ppm:
        _magic, width, height, _top, _pos = found
    elif module is png or module is jpeg:
        width, height = found
    else:
        width, height, _offset = found
    return width, abs(height)


def load(path) -> Optional[frame.Image]:
    """Файл картинки -> кадр (пиксели сетки) / None (не смог).

    Честный порядок: байты не читаются — None; суффикс чужой — None
    (без чтения содержимого: формат узнаётся по имени, как TABLE_
    SUFFIXES у таблиц); заголовок не разобрался — None; сетка
    выбирается ПО ЗАГОЛОВКУ (маленькая картинка — целиком, большая —
    frame.plan) и декодер берёт только выбранные пиксели.
    """
    data = files.read_bytes(path)
    if data is None:
        return None
    module = DECODERS.get(suffix_of(str(path)))
    if module is None:
        return None
    size = _head(data, module)
    if size is None:
        return None
    width, height = size
    row_step, col_step = frame.plan(width, height)
    return module.decode(data, row_step, col_step)
