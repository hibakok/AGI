"""Сборка приложения: создаёт состояние и запускает диалог."""
from __future__ import annotations

from .console import repl, ui
from .core import identity
from .core.state import AppState


def run() -> None:
    """Единая точка запуска: баннер → диалог → прощание."""
    state = AppState()
    ui.print_banner(identity.intro(
        state.memory.count(),
        state.lessons.count(),
        state.goals.open_count(),
        state.scripts.count(),
        state.synonyms.count(),
    ))
    repl.run(state)
    ui.print_goodbye()
