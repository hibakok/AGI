"""Единое состояние приложения: долговременная память и момент запуска."""
from __future__ import annotations

import time

from ..system import paths
from .memory import Memory


class AppState:
    """Все данные, которые живут, пока программа работает."""

    def __init__(self):
        # Долговременная память: факты загружаются из data/memory.json
        # и сохраняются при каждом изменении.
        self.memory = Memory(path=paths.memory_path())
        self.born_monotonic = time.monotonic()  # момент старта (для «статус»)
