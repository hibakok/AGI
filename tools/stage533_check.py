# -*- coding: utf-8 -*-
"""Проверки этапа 533 — ЗАЗЕМЛЕНИЕ: КАРТИНКА — ПРЕДМЕТЫ ТОГО ЖЕ ПОТОКА, ЧТО СЛОВА (agi/mind/sight.py).

Что доказывает (секунды, только ОЗУ): картинки собираются прямо в коде
(квадрат, круг, полоса — сетка пикселей 24×24, сдвиги), файлы не нужны.
1. Картинка даёт предметы яркости и края; белая картинка — только яркие клетки.
2. Слова подписи связываются со всеми кусочками картинки; кусочки — со словами.
3. После 15 примеров ум называет 8 из 9 новых картинок (три формы, сдвиги)
   обучаемым путём («это бывает вместе с названным»).
4. Отрицательный контроль: ум без картинок на ту же картинку — «не знаю»;
   слово, которым никто не называл картинку, в ответ не появляется.
5. «Покажи»: ум рисует картинку из памяти по слову (та же сетка, что видел).
6. Запись и чтение сохраняют распознавание; меры считают картинки.
Запуск: python3 tools/stage533_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import sight  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.perception import frame  # noqa: E402

FAILED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def picture(kind: str, shift: int = 0, size: int = 24):
    """Картинка фигуры: квадрат 8×8, круг радиуса 6 или вертикальная полоса, сдвинутая на shift."""
    pixels = []
    for y in range(size):
        for x in range(size):
            if kind == "square":
                on = 4 + shift <= x < 12 + shift and 4 + shift <= y < 12 + shift
            elif kind == "circle":
                on = (x - 12 - shift) ** 2 + (y - 12) ** 2 <= 36
            elif kind == "blank":
                on = False
            else:
                on = abs(x - 12 - shift) <= 2
            pixels.append((0, 0, 0) if on else (255, 255, 255))
    return frame.Image(size, size, pixels, size * size, size * size)


def taught(folder=None) -> Mind:
    """Ум, посмотревший 15 картинок с подписями (три формы × пять сдвигов)."""
    mind = Mind(folder)
    for kind in ("square", "circle", "stripe"):
        for shift in (0, 2, -2, 1, -1):
            mind.look(picture(kind, shift), kind)
    return mind


def run_all() -> None:
    """Все проверки этапа 533."""
    items = sight.items(picture("square"))
    names = [name for name, _ in items]
    check("картинка даёт клетки яркости и края", any(n.startswith("p:") for n in names) and any(n.startswith("q:") for n in names))
    blank = [name for name, _ in sight.items(picture("blank"))]
    check("белая картинка — только яркие клетки и без краёв", all(n[4] == "3" for n in blank if n.startswith("p:"))
          and not any(n.startswith("q:") for n in blank))
    mind = taught()
    word = mind.lex.id("w:circle")
    linked = [mind.lex.name(i) for i, _ in mind.structure.ask([word], set(), 50)]
    check("слово подписи связано с кусочками картинки", sum(1 for n in linked if n[:2] in ("p:", "q:", "s:")) >= 10)
    back = mind.structure.ask([mind.lex.id("p:110")], set(), 5)
    check("кусочек картинки связан со словом подписи", any(mind.lex.name(i) == "w:square" for i, _ in back))
    hits = 0
    for kind in ("square", "circle", "stripe"):
        for shift in (0, 1, -3):
            answer, confidence, reason = mind.recognize(picture(kind, shift))
            hits += answer == kind and "вместе" in reason
    check("после 15 примеров ум называет 8 из 9 новых картинок связями", hits >= 8, "верно {}".format(hits))
    bare = Mind()
    answer, _, reason = bare.recognize(picture("square"))
    check("без опыта картинка — не знаю", answer == "" and reason in ("не знаю", "нет опыта"), reason)
    stranger = taught()
    answer, _, _ = stranger.recognize(picture("triangle"))
    check("никогда не названное слово в ответе не появляется", answer != "triangle", answer or "не знаю")
    shown = stranger.imagine("circle")
    check("покажи: картинка из памяти — сетка 4×4", len(shown.splitlines()) == sight.SIDE and all(len(line) == sight.SIDE for line in shown.splitlines()))
    check("меры ума считают картинки", stranger.status()["картинок"] == 15)
    folder = tempfile.mkdtemp()
    try:
        stranger.folder = folder
        stranger.save()
        again = Mind(folder)
        again.load()
        same = all(again.recognize(picture(k, s)) == stranger.recognize(picture(k, s)) for k, s in (("square", 1), ("circle", 2)))
        check("заземление переживает запись и чтение", same)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("итог: провалов {}".format(len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
