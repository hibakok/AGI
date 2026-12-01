"""Цикл диалога: прочитать строку → команда или мышление → напечатать ответ."""
from __future__ import annotations

from ..core import mind
from ..core.state import AppState
from . import commands, reader, ui


def run(state: AppState) -> None:
    """Крутит диалог до команды «выход» или конца ввода (Ctrl+D)."""
    while True:
        line = reader.read_line()
        if line is None:
            return
        text = line.strip()
        if not text:
            continue
        reply = commands.try_handle(text, state)
        if reply is commands.EXIT_REPLY:
            return
        if reply is None:
            reply = mind.think(text, state)
        ui.print_reply(reply)
