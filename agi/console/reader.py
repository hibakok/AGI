"""Чтение ввода пользователя: единственное место, где вызывается input()."""
from __future__ import annotations

PROMPT = "Вы> "


def read_line():
    """Читает строку. Возвращает None при конце ввода (Ctrl+D).

    Нажатие Ctrl+C считается просьбой завершить диалог
    и превращается в команду «выход».
    """
    try:
        return input(PROMPT)
    except EOFError:
        return None
    except KeyboardInterrupt:
        return "выход"
