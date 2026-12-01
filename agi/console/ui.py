"""Вывод в консоль: баннер, ответы, цвет.

Модуль только печатает и ничего не читает. Если терминал не поддерживает
ANSI-цвета, всё печатается обычным текстом — программа от этого не ломается.
"""
from __future__ import annotations

import os
import sys

from ..core import identity

_BOLD = "\033[1m"
_CYAN = "\033[36m"
_DIM = "\033[2m"
_RESET = "\033[0m"

_color_state = None  # None = ещё не проверяли; иначе True/False


def _colors_enabled() -> bool:
    """Определяет (ровно один раз) поддержку ANSI-цветов в этом терминале."""
    global _color_state
    if _color_state is None:
        _color_state = sys.stdout.isatty()
        if _color_state and sys.platform == "win32":
            os.system("")  # включает обработку ANSI-кодов в консоли Windows 10+
    return _color_state


def _paint(text: str, *codes: str) -> str:
    """Окрашивает текст, если цвета поддерживаются (иначе — как есть)."""
    if not _colors_enabled():
        return text
    return "".join(codes) + text + _RESET


def print_line(text: str = "") -> None:
    """Печатает строку как есть."""
    print(text)


def print_reply(text: str) -> None:
    """Печатает ответ программы: каждая строка с префиксом «Агни> »."""
    prefix = _paint("{}> ".format(identity.NAME), _BOLD, _CYAN)
    for line in text.splitlines() or [""]:
        print(prefix + line)


def print_banner(text: str) -> None:
    """Печатает приветственный баннер в рамке из «=»."""
    lines = text.splitlines()
    width = max(len(line) for line in lines) + 4
    print_line(_paint("=" * width, _DIM))
    for line in lines:
        print_line("  " + _paint(line, _BOLD))
    print_line(_paint("=" * width, _DIM))


def print_goodbye() -> None:
    """Прощание при завершении программы."""
    print_line("До встречи!")
