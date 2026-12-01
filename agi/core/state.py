"""Единое состояние приложения: память, уроки и момент запуска."""
from __future__ import annotations

import time

from ..system import paths
from .lessons import Lessons
from .memory import Memory


class AppState:
    """Все данные, которые живут, пока программа работает."""

    def __init__(self):
        # Долговременная память: факты загружаются из data/memory.json
        # и сохраняются при каждом изменении.
        self.memory = Memory(path=paths.memory_path())
        # Уроки пользователя: «фраза -> ответ» из data/lessons.json
        # (этап 3 docs/ROADMAP.md — простое обучение).
        self.lessons = Lessons(path=paths.lessons_path())
        self.born_monotonic = time.monotonic()  # момент старта (для «статус»)
