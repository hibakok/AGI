#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Разведка 420: широкий прогон смежных и семейных этапов (без экспресса).

Урок сессии 206 (красный CI): сессия, поднимающая гейты/словарь, обязана
гонять ВСЕ живые прогоны, не только свои окна. stage309 упал на HEAD
(гейт 409 против честного бутстрапа семьи) — мера поражения нужна ДО
лечения: какие ещё этапы красные.

Запуск:  python tools/probe420c_sweep.py  (минуты, ОЗУ-состояния)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import checklib  # noqa: E402
from stages import run_stage_checks  # noqa: E402

# Смежные окна сессий 206–212 + семейные этапы 309–324 + синтез.
SWEEP = [
    176, 247, 309, 310, 313, 314, 315, 316, 317, 318, 319, 320, 321,
    322, 323, 324, 328, 329, 331, 332, 336, 337, 338, 339, 340, 344,
    349, 350, 355, 366, 398, 399, 400, 401, 402, 404, 405, 406, 407,
    408, 409, 410, 412, 413, 414, 415, 416, 418, 419,
]


def main() -> None:
    start = time.monotonic()
    before_pass = len(checklib.PASS)
    before_fail = len(checklib.FAIL)
    modules = ["stage{}_check".format(one) for one in SWEEP]
    run_stage_checks(modules)
    taken = time.monotonic() - start
    passed = len(checklib.PASS) - before_pass
    failed = len(checklib.FAIL) - before_fail
    print("=== РАЗВЕДКА 420: {} этапов, {:.0f} с ===".format(
        len(SWEEP), taken))
    print("=== ИТОГ: {}/{} проверок, красных: {} ===".format(
        passed, passed + failed, failed))
    if failed:
        print("=== КРАСНЫЕ: ===")
        for name in checklib.FAIL[before_fail:]:
            print("  [FAIL]", name)


if __name__ == "__main__":
    main()
