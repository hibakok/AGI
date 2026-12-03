#!/usr/bin/env python3
"""Замер потребления памяти программой (этап 7 docs/ROADMAP.md).

Это инструмент мастерской ИИ (папка tools/), не часть программы.
Запуск из корня репозитория:  python tools/memcheck.py

Замеряет память двумя способами:
- tracemalloc — сколько памяти выделила сама программа Python
  (модули + данные диалога); работает на любой ОС;
- ru_maxrss (только Unix) — реальный максимум процесса вместе
  с интерпретатором; на Windows строка просто пропускается.

Диалог имитируется в этом же процессе: подъём программы (импорт,
состояние, маленькая база как у живого пользователя) плюс EXCHANGES
обменов репликами. Сравнение памяти «до» и «после» показывает,
что память не растёт от длины диалога (см. раздел 11 METHODOLOGY.md).
Код выхода 1 — память выше предела (регрессия), 0 — всё в порядке.
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Пределы мягкие, с большим запасом: обычный домашний ПК располагает
# гигабайтами, программа обязана оставаться «лёгкой».
TRACED_LIMIT_MB = 32    # память, выделенная кодом Python
RSS_LIMIT_MB = 128      # весь процесс с интерпретатором (Unix)
GROWTH_LIMIT_MB = 1     # на сколько память может вырасти от диалога
EXCHANGES = 300         # сколько обменов репликами имитировать
WARMUP_EXCHANGES = 5    # прогрев до замера: ленивые импорты не рост

# Прогрев (гигиена этапов 63–64, находка сессии 0.60.0): первые реплики
# лениво грузят модули ветвей мышления (mind тянет roles, numbers…
# при первом ответе) — разовые ~1 МБ импортов не являются ростом
# диалога. Без прогрева замер честно падал (CI красный с этапов
# роста числа ветвей): профилирование tracemalloc показало, что рост
# — это importlib._bootstrap_external и compile(), а не данные.
# Прогрев врождённо ленивых модулей до точки замера — замер честно
# показывает накопление от самих реплик.


def _make_state():
    """Создаёт состояние с маленькой базой, как у живого пользователя."""
    from agi.core.state import AppState

    state = AppState()
    state.memory.set_fact("москва", "столица России")
    state.lessons.teach("доброе утро", "Доброе утро! Чаю?")
    state.scripts.add("погода", "не смотрю в окно")
    return state


def _exchange(state, number: int) -> None:
    """Один обмен репликами: команда, урок, правило, факт, незнакомое."""
    from agi.console import commands
    from agi.core import mind

    commands.try_handle("вспомни москва", state)
    mind.think("Доброе утро!", state)
    mind.think("какая сегодня погода", state)
    mind.think("что такое москва", state)
    mind.think("абракадабра {}".format(number), state)  # каждый раз новая


def _rss_mb() -> float:
    """Максимум памяти процесса в МБ или 0, если способ недоступен."""
    try:
        import resource  # только Unix

        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    except (ImportError, OSError):
        return 0.0


def main() -> int:
    """Поднимает программу, ведёт диалог, печатает память и вердикт."""
    print("Замер памяти: {} обменов репликами".format(EXCHANGES))
    folder = tempfile.mkdtemp(prefix="agi_memcheck_")
    os.environ["AGI_DATA"] = folder  # не трогаем данные пользователя
    problems = []
    try:
        tracemalloc.start()
        state = _make_state()
        for number in range(WARMUP_EXCHANGES):
            _exchange(state, number)
        after_start = tracemalloc.get_traced_memory()[0]
        for number in range(EXCHANGES):
            _exchange(state, number)
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        start_mb = after_start / 1024.0 / 1024.0
        peak_mb = peak / 1024.0 / 1024.0
        growth_mb = (current - after_start) / 1024.0 / 1024.0
        rss_mb = _rss_mb()

        print("  после подъёма: {:.2f} МБ".format(start_mb))
        print("  после диалога: {:.2f} МБ (рост {:.2f} МБ)".format(
            current / 1024.0 / 1024.0, growth_mb))
        print("  пик tracemalloc: {:.2f} МБ (предел {})".format(
            peak_mb, TRACED_LIMIT_MB))
        if rss_mb:
            print("  максимум процесса (Unix): {:.2f} МБ (предел {})".format(
                rss_mb, RSS_LIMIT_MB))

        if peak_mb > TRACED_LIMIT_MB:
            problems.append("пик tracemalloc выше предела")
        if growth_mb > GROWTH_LIMIT_MB:
            problems.append("память растёт от длины диалога")
        if rss_mb and rss_mb > RSS_LIMIT_MB:
            problems.append("память процесса выше предела")
    finally:
        shutil.rmtree(folder, ignore_errors=True)

    if problems:
        print("\nПроблемы: " + "; ".join(problems))
        return 1
    print("\nПамять в пределах цели: программа лёгкая, от диалога не растёт.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
