#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Тренды замеров между коммитами: журнал запуска программы (этап 134, R19).

Это инструмент мастерской ИИ (папка tools/), не часть программы.
Третий, последний шаг страховки ступени R19 «Самомодификация
структуры» («Глобальные планы», уровень 5): фаззинг (этап 132)
защищает от падений, золотые диалоги (этап 133) — от молчаливых
перемен поведения, а журнал замеров даёт то, без чего сценарий R19
не доказуем: «замер показывает улучшение». Ускорение и замедление
программы видны ТРЕНДОМ между версиями, а не одним числом на глаз.

Как ведётся журнал (одна строка на версию программы):

- в конце каждого этапа (шаг разработки по docs/METHODOLOGY.md,
  раздел 4): «python tools/perftrend.py log» — замеряет запуск
  (как measure.py, лучший из 5 прогонов) и дописывает запись
  {версия, дата, запуск_с} в tools/perf_log.json;
- «python tools/perftrend.py» — показывает тренд: таблицу последних
  записей и честный приговор текущего запуска против лучшей
  истории (в норме / РЕГРЕСС — щедрый потолок x2: машины разные,
  шум замера честно прощается, настоящий провал — не прощается).

CI печатает тренд, но не ломает сборку (как и measure.py): журнал
пишут живые сессии разработки, а не разные машины CI.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Dict, List, Tuple

import measure  # кирпичики замера уже есть: measure_once, RUNS
from checklib import ROOT  # noqa: F401 — импорт ставит корень в путь (пакет agi)

# Журнал замеров лежит рядом с инструментом.
LOG_PATH = Path(__file__).resolve().parent / "perf_log.json"

# Сколько записей помнить (гигиена: журнал не растёт вечно).
LOG_LIMIT = 200

# Щедрый потолок «текущий против лучшей истории»: обычный шум
# (машина, нагрузка) не выше пары десятков процентов; x2 — это
# настоящий провал, а не дрожание замера.
SLOW_LIMIT = 2.0


def _read(path: Path) -> List[Dict]:
    """Читает журнал (битого файла нет — журнал пуст, честно)."""
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return []
    if not isinstance(data, list):
        return []
    return [item for item in data
            if isinstance(item, dict)
            and isinstance(item.get("версия"), str)
            and isinstance(item.get("запуск_с"), (int, float))]


def _write(entries: List[Dict], path: Path) -> None:
    """Сохраняет журнал (без превышения LOG_LIMIT, новые сверху нет —
    порядок записи: хронология)."""
    kept = entries[-LOG_LIMIT:]
    path.write_text(
        json.dumps(kept, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")


def startup_seconds() -> float:
    """Лучший запуск из RUNS прогонов (как печатает measure.py).

    Переиспользует кирпичики measure.measure_once — один способ
    замера на все инструменты (прецедент — checklib для проверок).
    """
    folder = tempfile.mkdtemp(prefix="agi_trend_")
    try:
        times = [measure.measure_once(folder) for _ in range(measure.RUNS)]
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    return min(times)


def log() -> Dict:
    """Замеряет запуск сейчас и дописывает запись журнала.

    Версию берёт у самой программы (agi.core.identity.VERSION) — тренд
    ведётся МЕЖДУ ВЕРСИЯМИ: каждая строка журнала отвечает своей
    ступени роста. Возвращает дописанную запись.
    """
    from agi.core import identity

    entry = {
        "версия": identity.VERSION,
        "дата": date.today().isoformat(),
        "запуск_с": round(startup_seconds(), 3),
    }
    entries = _read(LOG_PATH)
    entries.append(entry)
    _write(entries, LOG_PATH)
    print("Журнал: версия {}, запуск {:.3f} с (записей: {}).".format(
        entry["версия"], entry["запуск_с"], len(entries)))
    return entry


def trend() -> Tuple[List[Dict], str]:
    """Журнал и честный приговор: текущая запись против лучшей истории.

    Приговор сравнивает ПОСЛЕДНЮЮ запись с лучшей из всех прочих:
    «в норме» — не медленнее щедрого потолка SLOW_LIMIT, «РЕГРЕСС» —
    программа замедлилась вдвое против своего лучшего дня (сценарий
    R19 смотрит сюда: самоправка обязана оставаться «в норме»,
    а «замер показывает улучшение» — новая лучшая запись).
    Журнал пуст или запись одна — честное «нечего сравнивать».
    """
    entries = _read(LOG_PATH)
    if len(entries) < 2:
        return entries, "записей мало — тренд начнётся со второй версии"
    current = entries[-1]["запуск_с"]
    best = min(item["запуск_с"] for item in entries[:-1])
    if current <= best * SLOW_LIMIT:
        return entries, "в норме (лучшая {:.3f} с, сейчас {:.3f} с)".format(
            best, current)
    return entries, ("РЕГРЕСС: лучшая {:.3f} с, сейчас {:.3f} с "
                     "(больше x{})".format(best, current, SLOW_LIMIT))


def show() -> None:
    """Печатает тренд таблицей (для человека и CI)."""
    entries, verdict = trend()
    print("Тренд запуска по версиям ({} записей):".format(len(entries)))
    for item in entries[-10:]:
        print("  {} от {}: {:.3f} с".format(
            item["версия"], item.get("дата", "?"), item["запуск_с"]))
    print("Приговор: " + verdict + ".")


def main(argv=None) -> int:
    """Точка входа: «log» — дописать замер, иначе — показать тренд."""
    mode = argv[0] if argv else None
    if mode == "log":
        log()
        return 0
    if mode is not None:
        print("Неизвестный режим: {}. Режимы: (тренд), log.".format(mode))
        return 2
    show()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
