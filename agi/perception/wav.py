# -*- coding: utf-8 -*-
"""Звук WAV: свой декодер PCM и громкость во времени — этап 87, R8.

Ступень R8 «Поток: видео и звук как опыт» (docs/Лестница AGI.md, этаж 2
«Единое восприятие»), шаг 3 — ЗВУК: временной поток громкости. Сторонних
библиотек нет (требование цели: чистый Python), поэтому декодер свой:
WAV — контейнер RIFF с чанками, понимаем несжатый PCM (8 бит без знака,
16 бит со знаком — самые ходовые), стерео честно смешивается в моно
(среднее каналов: ухо слышит один поток). Чанки перебираются по размерам
(LIST и прочие чужие — пропускаются), fmt обязан быть PCM.

СЛУШАНИЕ (listen) — то же правило, что у видео (perception/video.py):
временной поток режется ОКНАМИ по WINDOW_MS миллисекунд, громкость
окна — средний квадрат (RMS) семплов, нормированный в 0…1 (честная
громкость: не пик, а энергия — ухо слышит именно её); ОТРЕЗОК —
устоявшийся уровень: громкость соседних окон меняется не сильнее
SOUND_STEP — тот же смысл, что сцена у видео (смена, а не шевеление:
плавное нарастание НЕ отрезок). Пауза — окно тише SILENCE_LEVEL:
тишина честно видна отдельным уровнем, а не «нулевым звуком».

Правила честности (потолки этажа: средний ПК):

- SOUND_SECONDS — сколько секунд звука слушать за одну встречу:
  длинная запись честно обрезается («услышал первые 30 с» — как
  MAX_ROWS у таблиц, прочитанным помечается целиком);
- битый файл, чужой кодек (сжатый MP3-в-WAV, float, 24 бита),
  пустой data-чанк — None: звук не услышан, выдумывать нечего
  (вызывающий не помечает прочитанным — починят, услышится в
  следующую встречу).

Модуль — ветвь восприятия (как video.py): знает только стандартную
библиотеку; ни про память, ни про консоль. Хранение отрезков между
встречами — соседний кирпичик soundlib.py.
"""
from __future__ import annotations

import struct
from pathlib import Path
from typing import List, NamedTuple, Optional, Tuple

from ..system import files

# Длительность окна громкости: 100 мс — окно короче ловит шум,
# длиннее смазывает границы отрезков (тот же компромисс, что сетка
# просмотра у картинок: статистика против точности границ).
WINDOW_MS = 100

# Сколько секунд звука слушать за одну встречу (потолок этажа:
# средний ПК не ждёт старта; звук лёгкий — потолок щедрее видео).
SOUND_SECONDS = 30

# Смена громкости соседних окон, БОЛЬШЕ которой начинается новый
# отрезок (RMS 0…1: тишина ~0, разговор ~0.2–0.4; смена тишины
# на речь ~0.3 — порог посередине, с запасом от шума).
SOUND_STEP = 0.15

# Окно тише этого — пауза (честный уровень: тишина записи всегда
# чуть шумит, ноль — не тишина, а её отсутствие).
SILENCE_LEVEL = 0.02


class Sound(NamedTuple):
    """Услышанный звук: семплы 0…1 (моно), честные числа.

    samples — смешанные в моно нормированные семплы; rate — частота
    (семплов в секунду); heard_ms — сколько честно услышали (потолок
    SOUND_SECONDS мог обрезать); total_ms — сколько длится запись
    целиком (по заголовку data-чанка).
    """

    samples: List[float]
    rate: int
    heard_ms: int
    total_ms: int


class Listened(NamedTuple):
    """Звук как временной поток: окна громкости и отрезки.

    windows — сколько окон прослушано (heard_ms / WINDOW_MS);
    levels — громкость каждого окна 0…1; segments — номера окон,
    где начинается новый отрезок (первый — всегда 0); pauses — окна
    тише SILENCE_LEVEL (пауза — тоже событие времени, не «ничего»).
    """

    total_ms: int
    heard_ms: int
    windows: int
    levels: List[float]
    segments: List[int]
    pauses: List[int]
    pitches: Optional[List[int]] = None    # корзины высоты тона по окнам (этап 547); None — старая запись


def _chunks(data: bytes) -> Optional[Tuple[int, int, int, int, bytes]]:
    """Заголовок WAV: (формат, каналы, частота, бит, данные) / None.

    RIFF…WAVE, затем чанки «имя + размер + данные»: fmt ('fmt ')
    обязан быть PCM (формат 1), data — сами семплы; чужие чанки
    (LIST, fact) пропускаются по размеру. Битые размеры (чанк
    вылезает за файл) — None: файл не услышан.
    """
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return None
    position = 12
    fmt: Optional[Tuple[int, int, int, int]] = None
    raw: Optional[bytes] = None
    while position + 8 <= len(data):
        name, size = struct.unpack_from("<4sI", data, position)
        position += 8
        if size < 0 or position + size > len(data):
            return None  # чанк вылезает за файл — битый файл
        body = data[position:position + size]
        position += size
        if name == b"fmt ":
            if size < 16:
                return None
            audio_format, channels, rate, _byte_rate, _align, bits = \
                struct.unpack_from("<HHIIHH", body)
            fmt = (audio_format, channels, rate, bits)
        elif name == b"data":
            raw = body
    if fmt is None or raw is None:
        return None
    return fmt + (raw,)


def decode(path) -> Optional[Sound]:
    """Файл WAV -> звук (моно-семплы 0…1) / None (не услышал).

    Честные границы: не RIFF/WAVE — None; кодек не PCM (сжатый,
    float) — None; биты не 8 и не 16 — None (24 бита — честный отказ,
    редкость); data пуст — None. Стерео и больше — среднее каналов:
    ухо слышит один поток. Дольше SOUND_SECONDS — честно обрезано
    (heard_ms < total_ms).
    """
    data = files.read_bytes(path)
    if data is None:
        return None
    head = _chunks(data)
    if head is None:
        return None
    audio_format, channels, rate, bits, raw = head
    if audio_format != 1 or bits not in (8, 16) or channels < 1:
        return None
    if rate <= 0 or not raw:
        return None
    width = bits // 8
    frame = width * channels
    count = len(raw) // frame
    limit = min(count, rate * SOUND_SECONDS)
    samples: List[float] = []
    for index in range(limit):
        offset = index * frame
        if bits == 8:
            # 8 бит — БЕЗ ЗНАКА, тишина в середине шкалы (128):
            # центрируем, иначе тишина звучала бы половиной громкости.
            total = sum(raw[offset + channel * width] - 128
                        for channel in range(channels))
            samples.append(total / channels / 128.0)
        else:
            total = 0
            for channel in range(channels):
                (value,) = struct.unpack_from("<h", raw,
                                              offset + channel * width)
                total += value
            samples.append(total / channels / 32768.0)
    if not samples:
        return None
    return Sound(samples, rate,
                 len(samples) * 1000 // rate, count * 1000 // rate)


def _rms(window: List[float]) -> float:
    """Громкость окна: корень из среднего квадрата (0…1).

    Не пик, а энергия: ухо слышит именно её (один громкий щелчок
    в тихом окне не делает окно громким).
    """
    if not window:
        return 0.0
    return (sum(one * one for one in window) / len(window)) ** 0.5


def _pitch(window: List[float], rate: int) -> int:
    """Корзина частоты по переходам через нуль (0..7; 60 Гц — низ, затем октавы).
    Для периодической волны переходов около двух на период. Шум тоже получает
    признак — это не название ноты, а измерение формы сигнала."""
    if len(window) < 2:
        return 0
    positive = window[0] >= 0.0
    crossings = 0
    for value in window[1:]:
        current = value >= 0.0
        if current != positive:
            crossings += 1
            positive = current
    frequency = crossings * rate / (2.0 * (len(window) - 1))
    low, bucket = 60.0, 0
    while frequency >= low and bucket < 7:
        low *= 2.0
        bucket += 1
    return bucket


def listen(path) -> Optional[Listened]:
    """Слушает WAV: окна громкости и отрезки во времени / None.

    Поток режется окнами WINDOW_MS, каждое меряется RMS; отрезок —
    устоявшийся уровень (смена соседних окон громче SOUND_STEP —
    новый отрезок, как сцена у видео: плавное нарастание — не смена);
    пауза — окно тише SILENCE_LEVEL. Не услышан — None.
    """
    sound = decode(path)
    if sound is None:
        return None
    per_window = max(1, sound.rate * WINDOW_MS // 1000)
    levels: List[float] = []
    pitches: List[int] = []
    start = 0
    while start < len(sound.samples):
        window = sound.samples[start:start + per_window]
        levels.append(_rms(window))
        pitches.append(_pitch(window, sound.rate) if levels[-1] >= SILENCE_LEVEL else 0)
        start += per_window
    segments: List[int] = [0]
    pauses: List[int] = []
    for position in range(1, len(levels)):
        if abs(levels[position] - levels[position - 1]) > SOUND_STEP:
            segments.append(position)
        if levels[position] < SILENCE_LEVEL:
            pauses.append(position)
    if levels[0] < SILENCE_LEVEL:
        pauses.insert(0, 0)
    return Listened(sound.total_ms, sound.heard_ms, len(levels),
                    levels, segments, pauses, pitches)
