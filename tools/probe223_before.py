#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Диагностика ревизии 27: живые пробы «описывается ≠ есть».

Вопросы к ФАКТИЧЕСКОМУ состоянию программы (не к документации):

A. КОРПУС: из чего ФАКТИЧЕСКИ состоит словарь модели на живом опыте?
B. КОРПУС РАЗВЕДЁН ЛИ? (задача Наработок: косинусы выходных векторов
   класс-слов — готовы ли условия для возврата проекции зрения?);
C. ВСТРЕЧА: что ФАКТИЧЕСКИ происходит между встречами — растёт ли
   смысл только от разговора (инвариант старта)?
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState
from checklib import isolated_data_dir, repl_turn


def cos(a, b):
    """Косинус двух векторов (для проб геометрии)."""
    num = sum(x * y for x, y in zip(a, b))
    da = sum(x * x for x in a) ** 0.5
    db = sum(x * x for x in b) ** 0.5
    if da == 0 or db == 0:
        return 0.0
    return num / (da * db)


DIALOG = [
    "море это большая вода",
    "море шумит вечером",
    "шторм это сильное море",
    "шторм шумит громко",
    "снег это белая вода",
    "снег падает зимой",
    "закат это красное небо",
    "закат бывает вечером",
    "ночь это тёмное время",
    "ночь приходит после закат",
    "море глубокое",
    "снег холодный",
    "закат красивый",
    "ночь тихая",
    "шторм это ветер и волны",
]


def probe_corpus():
    """A+B: словарь живого опыта и разведённость геометрии."""
    data_dir = isolated_data_dir()
    try:
        state = AppState()
        for phrase in DIALOG:
            repl_turn(phrase, state)
        embed = state.embed
        words = embed.all_words()
        print("A. СЛОВАРЬ ПУБЛИЧНОЙ ПОВЕРХНОСТИ:", len(words))
        streams = {}
        for word in words:
            mark = word.split(":")[0] + ":" if ":" in word else "речь"
            streams[mark] = streams.get(mark, 0) + 1
        print("   по потокам:", streams)
        # B: косинусы выходных векторов класс-слов
        targets = ["море", "снег", "закат", "ночь"]
        vectors = {}
        for word in targets:
            resolved = embed.resolve(word)
            if resolved and resolved in embed._vocab:
                vectors[word] = embed._vec_out[embed._vocab[resolved]]
        print("B. КОСИНУСЫ выходных векторов класс-слов (Наработки: <0.5 = готово):")
        keys = sorted(vectors)
        for i, one in enumerate(keys):
            for two in keys[i + 1:]:
                print("   cos({}, {}) = {:.2f}".format(
                    one, two, cos(vectors[one], vectors[two])))
    finally:
        shutil.rmtree(data_dir, ignore_errors=True)


def probe_between_meetings():
    """C: что растёт между встречами — мера инварианта старта."""
    data_dir = isolated_data_dir()
    try:
        state = AppState()
        repl_turn("море это большая вода", state)
        words_first = state.embed.words()
        state.embed.flush()
        # Вторая встреча: перезапуск
        state2 = AppState()
        repl_turn("что такое море", state2)
        print("C. МЕЖДУ ВСТРЕЧАМИ: слов после 1-й встречи: {}, после старта 2-й: {},"
              " реплик учтено: {}".format(
                  words_first, state2.embed.words(), state2.embed.total()))
    finally:
        shutil.rmtree(data_dir, ignore_errors=True)


def main():
    print("=== РЕВИЗИЯ 27: ЖИВЫЕ ПРОБЫ (описывается ≠ есть) ===")
    probe_corpus()
    probe_between_meetings()
    print("=== КОНЕЦ ПРОБ ===")


if __name__ == "__main__":
    main()
