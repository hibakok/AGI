# -*- coding: utf-8 -*-
"""Замер времени модулей проверок этапов (диагностика системы тестов).

Запускает каждый модуль отдельно (как tiers.run_stage_checks) и пишет
строки «имя TAB секунды TAB итог» в tools/timing_report.txt — видно,
какие модули тяжёлые (рост времени перестаёт быть тихим; сессия 218,
лечение долгих тестов). Запуск:

    python tools/timing.py            # все модули этапов
    python tools/timing.py 156-165    # только окно

Вывод модулей глушится (времени нужны строки, не баннеры); упавший
модуль виден в отчёте строкой «упало: …». Это инструмент мастерской
ИИ (папка tools/), не часть программы.
"""
import contextlib
import io
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stages import STAGE_MODULES, pick_stages  # noqa: E402


def measure_one(name: str) -> str:
    """Прогоняет один модуль с глушением вывода; строка отчёта."""
    started = time.monotonic()
    status = "ok"
    sink = io.StringIO()
    try:
        with contextlib.redirect_stdout(sink):
            __import__(name).run_all()
    except Exception as err:  # диагностика: падение — тоже результат
        status = "упало: " + repr(err)[:120]
    return "{:<22} {:.2f}\t{}".format(name, time.monotonic() - started,
                                      status)


if __name__ == "__main__":
    names = list(STAGE_MODULES)
    if len(sys.argv) > 1:  # например: python tools/timing.py 156-165
        names = pick_stages(sys.argv[1])
    rows = []
    total = time.monotonic()
    for one in names:
        row = measure_one(one)
        rows.append(row)
        print(row)
    total = time.monotonic() - total
    slowest = sorted(rows, key=lambda line: float(line.split()[1]),
                     reverse=True)[:5]
    summary = ("Модулей: {}, суммарно {:.1f} с (последовательно). "
               "Самые медленные: {}.".format(
                   len(names), total,
                   "; ".join("{} — {} с".format(
                       line.split()[0], line.split()[1])
                       for line in slowest)))
    print(summary)
    report = Path(__file__).resolve().parent / "timing_report.txt"
    report.write_text(
        "\n".join(rows) + "\n" + summary + "\n", encoding="utf-8")
