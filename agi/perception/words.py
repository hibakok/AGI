# -*- coding: utf-8 -*-
"""Слова восприятия: признаки картинки и звука — корзины-слева для Потока.

Единое восприятие (требование 5 цели) начинается с того, что картинка и
звук описываются ТЕМ ЖЕ способом, что и речь, — словами в потоке токенов.
Признаки квантуются в корзины: цвет (каналы с яркой долей; два — смешанный),
яркость всей картинки, пропорции и размер; у звука — громкость, ровность,
доля пауз и длина. Слова грубые (корзины), но честные: всё вычислено из
признаков, ничего не выдумано; поток сам свяжет их с именем файла, вопросом
и ответом. Уточнение словаря — дело следующих шагов (планы, часть 16).

Кирпичики: image_words (ширина, высота, вектор признаков -> слова),
frame_words (вектор кадра -> слова), video_words (векторы, сцены -> слова
сцен по порядку времени), sound_words (громкости окон, паузы, длина -> слова).
"""
from __future__ import annotations

from typing import List, Sequence

BINS = 4               # корзины на канал в векторе цвета (features.BINS)
CHANNELS = ("красная", "зелёная", "синяя")   # канал с яркой долей
MIXED = {("красная", "зелёная"): "жёлтая", ("зелёная", "синяя"): "голубая",
         ("красная", "синяя"): "фиолетовая"}
LIGHT = ("тёмная", "сумрачная", "светлая", "яркая")
SHARE = 0.25            # доля, ниже которой признак не называется
LOUD = ("тихий", "негромкий", "громкий")
EVEN = ("ровный", "неровный")
LENGTH = ("короткий", "длинный")


def _color(vector: Sequence[float]) -> str:
    """Цвет картинки: каналы с яркой долей >= SHARE; два — смешанный цвет, ни одного — чёрная."""
    bright = [vector[c * BINS + 2] + vector[c * BINS + 3] for c in range(3)]
    names = [CHANNELS[c] for c in range(3) if bright[c] >= SHARE]
    if len(names) == 3:
        return "белая"
    if not names:
        return "чёрная"
    if len(names) == 2:
        return MIXED[tuple(names)]
    return names[0]


def image_words(width: int, height: int, vector: Sequence[float]) -> List[str]:
    """Картинка -> слова: яркость, цвет, пропорции, размер."""
    if len(vector) < 16:
        return ["картинка"]
    light = max(range(BINS), key=lambda one: vector[3 * BINS + one])
    words = ["картинка", LIGHT[light]] if vector[3 * BINS + light] >= SHARE * 2 else ["картинка"]
    words.append(_color(vector))
    tall, wide = height / max(width, 1), width / max(height, 1)
    words.append("высокая" if tall > 1.5 else "широкая" if wide > 1.5 else "квадратная")
    size = width * height
    words.append("маленькая" if size < 64 * 64 else "большая" if size > 256 * 256 else "средняя")
    return words


def frame_words(vector: Sequence[float]) -> List[str]:
    """Кадр видео -> слова: яркость и цвет (без пропорций — их запись кадра не несёт)."""
    if len(vector) < 16:
        return ["кадр"]
    light = max(range(BINS), key=lambda one: vector[3 * BINS + one])
    words = ["кадр"] + ([LIGHT[light]] if vector[3 * BINS + light] >= SHARE * 2 else [])
    return words + [_color(vector)]


def video_words(vectors: Sequence[Sequence[float]], scenes: Sequence[int], limit: int = 24) -> List[str]:
    """Видео -> слова: сцены по порядку времени, каждая — кадр-представитель своими словами."""
    words = ["видео"]
    for at in scenes[:limit]:
        if at < len(vectors):
            words += frame_words(vectors[at])
    return words


def sound_words(levels: Sequence[float], pauses: Sequence[int], total_ms: int) -> List[str]:
    """Звук -> слова: громкость, ровность, паузы, длина."""
    if not levels:
        return ["звук", "пустой"]
    mean = sum(levels) / len(levels)
    loud = LOUD[0] if mean < 0.1 else LOUD[2] if mean > 0.4 else LOUD[1]
    spread = max(levels) - min(levels)
    words = ["звук", loud, EVEN[1] if spread > 0.3 else EVEN[0]]
    if pauses and len(pauses) >= len(levels) // 4:
        words.append("с паузами")
    words.append(LENGTH[1] if total_ms >= 5000 else LENGTH[0])
    return words
