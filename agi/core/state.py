"""Единое состояние приложения: память и момент запуска."""
from __future__ import annotations

import time

from .memory import Memory


class AppState:
    """Все данные, которые живут, пока программа работает."""

    def __init__(self):
        self.memory = Memory()          # факты, которые помнит программа
        self.born_monotonic = time.monotonic()  # момент старта (для «статус»)
