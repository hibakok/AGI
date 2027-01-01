# -*- coding: utf-8 -*-
"""Проверки этапа 547 — ЗРЕНИЕ ПРИ СДВИГЕ И ВЫСОТА ТОНА.

Что доказывает (секунды, ОЗУ, без внешних данных):
1. непустая картинка даёт относительные признаки, пустая — нет;
2. у одной фигуры лучший сдвиг общий с оригиналом больше, чем с другой фигурой;
3. после прежних 15 примеров распознавание сохраняется на 12 сдвигах;
4. настоящий WAV различает 100 и 800 Гц; тишина не получает ноты;
5. ум переносит подпись ноты на соседнюю корзину частоты; без опыта молчит;
6. старые записи без поля высоты дают прежние семь предметов; обучение переживает чтение.

Запуск: python3 tools/stage547_check.py (из корня репозитория).
"""
from __future__ import annotations

import collections
import math
import os
import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import hearing, sight  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.perception import frame, wav  # noqa: E402
from agi.perception.wav import Listened  # noqa: E402

FAILED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Печать проверки и накопление провалов."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def picture(kind: str, shift: int = 0, size: int = 24):
    """Квадрат, круг или полоса на белом фоне, сдвинутая на shift пикселей."""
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


def relations(image):
    """Мешок относительных переходов фигуры."""
    return collections.Counter(name for name, _ in sight.items(image) if name.startswith("v:"))


def common(one, two) -> float:
    """Доля общих относительных переходов в объединении двух наборов."""
    left, right = relations(one), relations(two)
    return sum((left & right).values()) / max(1, sum((left | right).values()))


def vision() -> None:
    """1–3. Относительные признаки и распознавание."""
    check("пустая картинка не получает признаков структуры", not relations(picture("blank")))
    check("непустая картинка даёт разные относительные переходы",
          len(relations(picture("square"))) >= 8 and len(set(relations(picture("square")))) >= 3)
    for kind, other in (("square", "circle"), ("circle", "square"), ("stripe", "square")):
        base = picture(kind)
        shifted = max(common(base, picture(kind, 1)), common(base, picture(kind, 2)))
        alien = common(base, picture(other))
        check("«{}»: сдвиг сохраняет больше признаков, чем чужая фигура".format(kind), shifted > alien,
              "{:.2f} против {:.2f}".format(shifted, alien))
    mind = Mind()
    for kind in ("square", "circle", "stripe"):
        for shift in (0, 2, -2, 1, -1):
            mind.look(picture(kind, shift), kind)
    hits = 0
    for kind in ("square", "circle", "stripe"):
        for shift in (0, 1, -3, 3):
            hits += mind.recognize(picture(kind, shift))[0] == kind
    check("после 15 примеров узнаны не менее 9 из 12 сдвинутых картинок", hits >= 9, "верно {}".format(hits))


def wave(folder: Path, frequency: int) -> Path:
    """Настоящий WAV 16 бит с синусоидой заданной частоты (0 — тишина)."""
    rate = 8000
    data = b"".join(struct.pack("<h", int(12000 * math.sin(2 * math.pi * frequency * i / rate)))
                    for i in range(rate // 5))
    body = b"fmt " + struct.pack("<I", 16) + struct.pack("<HHIIHH", 1, 1, rate, rate * 2, 2, 16)
    body += b"data" + struct.pack("<I", len(data)) + data
    path = folder / ("{}.wav".format(frequency))
    path.write_bytes(b"RIFF" + struct.pack("<I", 4 + len(body)) + b"WAVE" + body)
    return path


def note(pitch: int) -> Listened:
    """Запись одинаковой громкости с заданной корзиной высоты."""
    return Listened(4000, 4000, 40, [0.3] * 40, [0], [], [pitch] * 40)


def sound(folder: Path) -> None:
    """4–6. Настоящий сигнал, перенос высоты, совместимость и хранение."""
    low, high, silence = (wav.listen(wave(folder, f)) for f in (100, 800, 0))
    check("WAV различает 100 и 800 Гц", low.pitches[0] < high.pitches[0],
          "корзины {} и {}".format(low.pitches[0], high.pitches[0]))
    check("тишина не получает предмет высоты тона",
          not any(name.startswith("u:p") for name, _ in hearing.items(silence)))
    check("старая запись без высоты даёт прежние семь предметов", len(hearing.items(note(1)._replace(pitches=None))) == 7)
    mind = Mind()
    for _ in range(5):
        mind.listen(note(1), "низкий")
        mind.listen(note(5), "высокий")
    hits = sum(mind.recognize_sound(note(p))[0] == want
               for p, want in ((1, "низкий"), (2, "низкий"), (5, "высокий"), (6, "высокий")))
    check("подпись ноты переносится на соседнюю высоту", hits == 4, "верно {}".format(hits))
    check("без записей высота не получает выдуманного имени", not Mind().recognize_sound(note(1))[0])
    store = tempfile.TemporaryDirectory(prefix="agi547store_")
    mind.folder = store.name
    mind.save()
    again = Mind(store.name)
    check("различение высоты переживает запись и чтение",
          again.load() and again.recognize_sound(note(6))[0] == "высокий")
    store.cleanup()


def run_all() -> None:
    """Все проверки этапа 547."""
    vision()
    folder = tempfile.TemporaryDirectory(prefix="agi547_")
    sound(Path(folder.name))
    folder.cleanup()
    print("итог: провалов {}".format(len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
