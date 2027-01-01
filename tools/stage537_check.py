# -*- coding: utf-8 -*-
"""Проверки этапа 537 — ЗВУК В ПОТОКЕ: запись -> предметы того же потока, что слова (agi/mind/hearing.py).

Звуки собираются прямо в коде как поток громкости (agi.perception.wav.Listened):
«стук» — короткие громкие окна с паузами, «шум» — ровная громкость.
Что доказывает (секунды, только ОЗУ):
1. Предметы звука: пять долей времени с корзиной громкости и два признака ритма;
   пустой поток — нет предметов.
2. Слова подписи связываются с кусочками звука.
3. После 10 записей ум называет 10 из 10 новых записей («стук», «шум»).
4. Отрицательный контроль: без записей — «не знаю»; никогда не звучавшее слово
   в ответе не появляется.
5. Запись и чтение сохраняют распознавание.
Запуск: python3 tools/stage537_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import random
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import hearing  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.perception.wav import Listened  # noqa: E402

FAILED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def knock(shift: int, n: int = 40) -> Listened:
    """Стук: громкое окно каждые четыре, сдвиг по времени."""
    levels = [0.0 if (i + shift) % 4 else 0.8 for i in range(n)]
    segments = [i for i in range(n) if levels[i] > 0 and (i == 0 or levels[i - 1] == 0)]
    return Listened(4000, 4000, n, levels, segments, [i for i in range(n) if levels[i] < 0.02])


def noise(level: float, n: int = 40) -> Listened:
    """Шум: ровная громкость с дрожью."""
    return Listened(4000, 4000, n, [level + random.uniform(-0.05, 0.05) for _ in range(n)], [0], [])


def run_all() -> None:
    """Все проверки этапа 537."""
    random.seed(1)
    items = [name for name, _ in hearing.items(knock(0))]
    check("предметы звука: пять долей громкости и два ритма", len(items) == 7 and sum(1 for n in items if n[2:3].isdigit()) == 5
          and "u:d3" in items, " ".join(items))
    check("пустой поток — нет предметов", hearing.items(Listened(0, 0, 0, [], [], [])) == [])
    mind = Mind()
    for k in range(5):
        mind.listen(knock(k), "стук")
        mind.listen(noise(0.3 + 0.1 * k), "шум")
    linked = [mind.lex.name(i) for i, _ in mind.structure.ask([mind.lex.id("w:шум")], set(), 20)]
    check("слово подписи связано с кусочками звука", sum(1 for n in linked if n.startswith("u:")) >= 4)
    hits = 0
    for k in range(5):
        hits += mind.recognize_sound(knock(k + 2))[0] == "стук"
        hits += mind.recognize_sound(noise(0.25 + 0.12 * k))[0] == "шум"
    check("после 10 записей ум называет 10 из 10 новых", hits == 10, "верно {}".format(hits))
    bare = Mind()
    answer, _, reason = bare.recognize_sound(knock(0))
    check("без записей — не знаю", answer == "" and reason in ("не знаю", "нет опыта"), reason)
    answer, _, _ = mind.recognize_sound(noise(0.9))
    check("никогда не звучавшее слово в ответе не появляется", answer in ("шум", "стук", ""), answer or "не знаю")
    folder = tempfile.mkdtemp()
    try:
        mind.folder = folder
        mind.save()
        again = Mind(folder)
        again.load()
        same = again.recognize_sound(knock(3)) == mind.recognize_sound(knock(3))
        check("слух переживает запись и чтение", same)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("итог: провалов {}".format(len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
