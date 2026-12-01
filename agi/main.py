"""Сборка приложения: создаёт состояние и запускает диалог."""
from __future__ import annotations

from .console import learn, repl, ui
from .core import identity
from .core.state import AppState


def run() -> None:
    """Единая точка запуска: баннер → диалог → прощание."""
    state = AppState()
    # Гигиена слепых зон (этап 13): знания могли появиться вне диалога —
    # файлы данных правили вручную или принесли из старой версии. Зоны,
    # на которые теперь есть ответ, закрываются сами (тот же кирпичик,
    # что у «запомни» и «синоним» — learn.close_answered): «чему
    # научиться» не тащит решённое из прошлого, баннер честно сообщает
    # число вычищенных.
    closed = learn.close_answered(state)
    ui.print_banner(identity.intro(
        state.memory.count(),
        state.lessons.count(),
        state.goals.open_count(),
        state.scripts.count(),
        state.synonyms.count(),
        closed,
    ))
    repl.run(state)
    ui.print_goodbye()
