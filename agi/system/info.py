"""Сведения о времени и окружении.

Нижний слой: используется ядром и консолью, сам ничего не импортирует
из проекта.
"""
from __future__ import annotations

import platform
import sys
import time


def now_string() -> str:
    """Текущие дата и время, например «01.12.2026 12:30:05»."""
    return time.strftime("%d.%m.%Y %H:%M:%S")


def meet_stamp() -> str:
    """Дата и время без секунд, например «01.12.2026 12:30» (встреча).

    Кирпичик этапа 28 docs/ROADMAP.md (динамика развития во времени):
    отметка встречи в истории (core/meets.py) — секунды там только шумят.
    """
    return time.strftime("%d.%m.%Y %H:%M")


def clock_string() -> str:
    """Только текущее время, например «12:30:05» (для строк журнала)."""
    return time.strftime("%H:%M:%S")


def python_string() -> str:
    """Версия Python, например «Python 3.11.2»."""
    return "Python " + platform.python_version()


def platform_string() -> str:
    """Краткое имя операционной системы, например «Windows»."""
    return platform.system() or sys.platform


def format_seconds(seconds: float) -> str:
    """Переводит секунды в строку «ЧЧ:ММ:СС» (доли секунды отбрасываются)."""
    total = int(seconds)
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    return "{:02d}:{:02d}:{:02d}".format(hours, minutes, secs)


def uptime_string(start_monotonic: float) -> str:
    """Время, прошедшее с момента start_monotonic (см. time.monotonic())."""
    return format_seconds(time.monotonic() - start_monotonic)
