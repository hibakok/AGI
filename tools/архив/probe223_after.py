#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Живая проба этапа 223: проекция зрения в пространство смысла (ДО/ПОСЛЕ).

Ревизия 27 «Критического разбора»: материал «Наработок»
(embedspace_проекция.py, отвергнутый этапом 204 из-за кластеризации
выходных векторов малого корпуса 0.6–0.87) возвращается по своему
собственному условию возврата — «когда живой корпус речи разведёт
выходные векторы класс-слов (взаимные косинусы заметно ниже 0.5)».

Эта проба — честная ПРОВЕРКА ГОТОВНОСТИ на живом сценарии:
речь (как в probe223_before) + картинки (как в stage204) + обучение
проекции. Вопросы:
1. Сходится ли проекция на разведённом корпусе (счёт своего слова
   выше чужих на НОВЫХ картинках)?
2. Не деградирует ли от обучения публичная геометрия речи?
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SPEECH = (
    "море это большая вода",
    "море шумит вечером",
    "волны на море",
    "море солёное",
    "шторм это сильное море",
    "шторм шумит громко",
    "снег это белая вода",
    "снег падает зимой",
    "снег скрипит",
    "зимой лежит снег",
    "закат это красное небо",
    "закат бывает вечером",
    "солнце садится в закат",
    "ночь это тёмное время",
    "ночь приходит после закат",
    "ночью видно звёзды",
    "море глубокое",
    "снег холодный",
    "закат красивый",
    "ночь тихая",
)

PICTURES = (
    ("море1.ppm", 60, 90, 255), ("море2.ppm", 70, 70, 220),
    ("снег1.ppm", 240, 240, 240), ("снег2.ppm", 250, 250, 250),
    ("закат1.ppm", 255, 90, 60), ("закат2.ppm", 255, 70, 70),
    ("ночь1.ppm", 10, 10, 30), ("ночь2.ppm", 5, 5, 15),
)

FRESH = (
    ("море", 80, 80, 240),
    ("снег", 250, 244, 244),
    ("закат", 255, 80, 80),
    ("ночь", 8, 8, 20),
)


def _ppm(path: Path, red: int, green: int, blue: int) -> None:
    path.write_bytes("P6\n8 8\n255\n".encode()
                     + bytes([red, green, blue]) * 64)


def cos(a, b):
    num = sum(x * y for x, y in zip(a, b))
    da = sum(x * x for x in a) ** 0.5
    db = sum(x * x for x in b) ** 0.5
    return num / (da * db) if da and db else 0.0


def main():
    root = Path(tempfile.mkdtemp(prefix="agi_probe223_"))
    (root / "опыт").mkdir()
    os.environ["AGI_DATA"] = str(root)
    try:
        for name, r, g, b in PICTURES:
            _ppm(root / "опыт" / name, r, g, b)
        from agi.core.state import AppState
        from agi.core import embedvision, embedspace, mind, filefeed
        from agi.perception import features, frame

        state = AppState()
        filefeed.read_new(state)
        embedvision.replay_album(state)
        for phrase in SPEECH:
            mind.think(phrase, state)
        embedvision.replay_album(state)

        # Готовность корпуса: косинусы класс-слов
        targets = ["море", "снег", "закат", "ночь"]
        vectors = {}
        for word in targets:
            resolved = state.embed.resolve(word)
            if resolved and resolved in state.embed._vocab:
                vectors[word] = state.embed._vec_out[state.embed._vocab[resolved]]
        print("КОРПУС: косинусы класс-слов (готово, если < 0.5):")
        keys = sorted(vectors)
        worst = 0.0
        for i, one in enumerate(keys):
            for two in keys[i + 1:]:
                value = cos(vectors[one], vectors[two])
                worst = max(worst, value)
                print("  cos({}, {}) = {:.2f}".format(one, two, value))
        print("ХУДШИЙ: {:.2f} — {}".format(
            worst, "ГОТОВО" if worst < 0.5 else "НЕ ГОТОВО"))

        # Сколько взглядов набрала проекция
        print("ВЗГЛЯДОВ ПРОЕКЦИИ:", state.embed.space.looks())

        # Проверка узнавания на НОВЫХ картинках
        print("УЗНАВАНИЕ НОВЫХ КАРТИНОК ПРОЕКЦИЕЙ (свой класс первым):")
        good = 0
        for klass, r, g, b in FRESH:
            picture = frame.Image(8, 8, [(r, g, b)] * 64, 64, 64)
            feats = features.of_record(picture)
            seen = state.embed.space.view(state.embed, feats)
            top = seen[0][0] if seen else None
            ok = top == klass
            good += ok
            print("  {} -> {} {}".format(
                klass, seen[:3] if seen else "тишина",
                "OK" if ok else "!!!"))
        print("ИТОГ: {}/{} узнано".format(good, len(FRESH)))
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    main()
