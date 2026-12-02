"""Сборка приложения: создаёт состояние и запускает диалог."""
from __future__ import annotations

from .console import history, learn, repl, ui
from .core import analogy, identity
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
    # Обучение в момент диалога (этап 16): горячая зона — фраза, которую
    # спрашивали больше одного раза, — Агни сам поднимает при старте.
    # Сначала гигиена, потом горячая зона: показывается живая зона,
    # а не та, что уже отвечает.
    # Этап 28 (динамика во времени): рядом — итог прошлой встречи,
    # чтобы рост был виден до первой реплики.
    # Этап 41 (рефлексия между встречами): Агни сам пересматривает
    # накопленные факты — слово без факта в списке с соседями одного
    # признака становится кандидатом-фактом в баннере, без вопроса
    # пользователя; закономерностей нет — строка пустая, баннер
    # не шумит. Идёт после горячей зоны: пробелы важнее гипотез.
    # Этап 43 (анти-повтор): слова, уже поднятые кандидатом в баннере,
    # пропускаются (Insights.words) — баннер не повторяет вчерашнюю
    # новость; показанное слово запоминается сразу (Insights.note),
    # чтобы и следующая встреча его не повторяла.
    candidate = analogy.candidate(state.memory, skip=state.insights.words())
    if candidate is not None:
        state.insights.note(candidate[0])
    ui.print_banner(identity.intro(
        facts=state.memory.count(),
        lessons=state.lessons.count(),
        open_goals=state.goals.open_count(),
        rules=state.scripts.count(),
        synonyms=state.synonyms.count(),
        closed_gaps=closed,
        hot_zone=learn.hot_zone_line(state),
        last_meet=history.last_line(state),
        insight=analogy.candidate_text(candidate),
    ))
    repl.run(state)
    # Этап 28 (динамика развития во времени): итог встречи — в историю
    # (data/meets.json), сравнение с прошлой — вслух перед прощанием;
    # пустая встреча честно не пишется и молчит.
    history.finish(state)
    ui.print_goodbye()
