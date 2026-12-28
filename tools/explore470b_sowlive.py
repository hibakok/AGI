#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Разведка 470-б: сам-сеятель вживую — посадка и монтаж."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402

SCENES = [
    ("номер слова твига: твига ворс лунт = 1, ворс твига лунт = 2, "
     "твигаворс твига ворс = 2, ворствига твига ворс = 2, "
     "ворс ворс твига = 3",
     "номер слова твига: твига ворс твига = 1, ворс твига твига = 2, "
     "твигаворс твига твига = 2, ворствига ворс твига = 3"),
    ("слова на кудо: кудора кудо кудол = кудора кудо кудол, кудора ворс = "
     "кудора, ворс кудол твига = кудол, кудо пельдо = кудо",
     "слова на кудо: кудо твига кудора = кудо кудора, кудол ворс = "
     "кудол, твига кудо = кудо, кудора кудол = кудора кудол"),
    ("счёт слов равных лунт: лунт ворс лунт = 2, ворс твига лунт = 1, "
     "лунтус ворс = 0, ворслунт твига = 0, лунт лунт = 2",
     "счёт слов равных лунт: лунт твига лунт = 2, ворс лунт = 1, "
     "лунтус твига = 0, ворслунт ворс = 0, лунт твига = 1"),
]


def main() -> int:
    from agi.core import forge_night, forge_vocab
    from agi.core.state import AppState

    for battery, fresh in SCENES:
        forge_vocab.reset()
        state = AppState(ram=True)
        subject = battery.split(":")[0].strip()
        repl_turn(battery, state)
        for shift in (1, 2, 3):
            banner = forge_night.practice(state)
            print("  ночь {}: {}".format(shift,
                                        (banner or "None")[:100]))
        mounted = subject in state.sandbox.subjects()
        reply = repl_turn(fresh, state)
        flat = " ".join(reply.split())
        print("[{}] {} | вырос={} смонтировано={}".format(
            "ЗЕЛЁНО" if mounted and "уже есть" in flat else "КРАСНО",
            subject, forge_vocab.has_grown(), mounted))
        grown = [n for n in forge_lang_names()
                 if n not in HANDWRITTEN]
        print("  выращены:", grown)
        print("  свежая:", flat[:100])
    return 0


def forge_lang_names():
    from agi.core import forge_lang

    return set(forge_lang.PRIMITIVES)


HANDWRITTEN = set()


def _init():
    from agi.core import forge_lang

    global HANDWRITTEN
    HANDWRITTEN = set(forge_lang._SOURCE)


if __name__ == "__main__":
    _init()
    raise SystemExit(main())
