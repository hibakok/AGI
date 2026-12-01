#!/usr/bin/env python3
"""Замер времени запуска программы (этап 7 docs/ROADMAP.md).

Это инструмент мастерской ИИ (папка tools/), не часть программы.
Запуск из корня репозитория:  python tools/measure.py

Замеряет «холодный» запуск (python -m agi с немедленным «выход») несколько
раз подряд и печатает лучший, средний и худший результат. Цель проекта —
меньше 0.5 с на среднем ПК; CI печатает замер, но не ломает сборку.
"""
from __future__ import annotations

import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Сколько запусков замерять и какой предел считать успехом.
RUNS = 5
LIMIT_SECONDS = 0.5


def measure_once(data_dir: str) -> float:
    """Замеряет один запуск программы (секунды).

    Подключение модулей + баннер + немедленный выход: так измеряется
    именно стоимость запуска, без диалога. AGI_DATA указывает в
    изолированную папку — замер не трогает данные пользователя.
    """
    env = dict(os.environ, AGI_DATA=data_dir)
    start = time.monotonic()
    subprocess.run(
        [sys.executable, "-m", "agi"],
        input="выход\n",
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(ROOT),
        env=env,
        timeout=30,
    )
    return time.monotonic() - start


def main() -> int:
    """Замеряет RUNS запусков и печатает итог. Код выхода всегда 0."""
    print("Замер запуска: {} прогонов (python -m agi)\n".format(RUNS))
    data_dir = tempfile.mkdtemp(prefix="agi_measure_")
    times = []
    try:
        for number in range(1, RUNS + 1):
            spent = measure_once(data_dir)
            times.append(spent)
            print("  запуск {}: {:.3f} с".format(number, spent))
    finally:
        shutil.rmtree(data_dir, ignore_errors=True)
    best = min(times)
    mean = statistics.mean(times)
    worst = max(times)
    print("\nЛучший: {:.3f} с; средний: {:.3f} с; худший: {:.3f} с".format(
        best, mean, worst))
    verdict = "в пределах цели" if worst < LIMIT_SECONDS else "МЕДЛЕННО"
    print("Цель < {:.2f} с — {}.".format(LIMIT_SECONDS, verdict))
    return 0


if __name__ == "__main__":
    sys.exit(main())
