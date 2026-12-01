"""Цикл диалога: прочитать строку → команда или мышление → напечатать ответ.

Каждая реплика по пути записывается в журнал сессии (core/journal.py)
и считается счётчиками (core/counters.py) — это «самонаблюдение»
(этап 4 docs/ROADMAP.md).
"""
from __future__ import annotations

from ..core import mind
from ..core.state import AppState
from . import commands, reader, ui


def run(state: AppState) -> None:
    """Крутит диалог до команды «выход» или конца ввода (Ctrl+D)."""
    reader.enable_history()  # стрелки вверх/вниз повторяют прежние реплики
    state.journal.start_session()
    while True:
        line = reader.read_line()
        if line is None:
            return
        text = line.strip()
        if not text:
            continue
        state.journal.write_user(text)
        reply = commands.try_handle(text, state)
        if reply is commands.EXIT_REPLY:
            state.journal.write_agent("выход")
            return
        if reply is None:
            state.counters.bump("фразы")
            reply, reason, confidence = mind.think_with_source(text, state)
            # Самонаблюдение (этап 11): фраза без источника — «слепая зона»,
            # её считают отдельно: из таких фраз вырастают будущие уроки.
            if reason.startswith("ничего не подошло"):
                state.counters.bump("без ответа")
        else:
            state.counters.bump("команды")
            reason = "команда «{}»".format(text.split()[0].lower())
            confidence = "уверен"
        # Запоминаем, откуда последний ответ: это покажет «почему».
        state.last_reason = reason
        state.last_confidence = confidence
        # Журнал — данные, а не оформление: пометки статуса не пишем.
        state.journal.write_agent(ui.plain(reply))
        ui.print_reply(reply)
