"""Вывод в консоль: баннер, ответы, цвет, приглашение ввода.

Модуль только печатает и ничего не читает. Если терминал не поддерживает
ANSI-цвета, всё печатается обычным текстом — программа от этого не ломается.

Пометки статуса: строка, начинающаяся с «! » (проблема) или «+ » (успех),
печатается цветом, а сама пометка при печати убирается. В журнал и файлы
текст попадает уже без пометок — его чистит кирпичик plain().
"""
from __future__ import annotations

import os
import sys
from typing import Optional

from ..core import identity

_BOLD = "\033[1m"
_CYAN = "\033[36m"
_DIM = "\033[2m"
_GREEN = "\033[32m"
_RED = "\033[31m"
_RESET = "\033[0m"

# Пометки статуса: начало строки -> цвет. «! » — проблема, «+ » — успех.
STATUS_MARKS = {"! ": _RED, "+ ": _GREEN}

# Потолок ширины баннера (знаков): длинные строки закономерностей
# и ценного пробела переносятся по словам — рамка не растягивается
# на весь экран (этап 94: строка меры с вопросом бывает длиннее
# экрана). 78 — классическая ширина читаемой строки.
BANNER_WIDTH = 78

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


def _mark_of(line: str) -> Optional[str]:
    """Пометка статуса в начале строки («! » / «+ ») или None."""
    for mark in STATUS_MARKS:
        if line.startswith(mark):
            return mark
    return None


def plain(text: str) -> str:
    """Убирает пометки статуса — чистый текст для журнала и файлов."""
    cleaned = []
    for line in text.splitlines():
        mark = _mark_of(line)
        cleaned.append(line[len(mark):] if mark else line)
    return "\n".join(cleaned)


def user_prompt() -> str:
    """Приглашение ввода «Вы> » (приглушённым цветом, если поддерживается)."""
    return _paint("Вы> ", _BOLD, _DIM)


def print_line(text: str = "") -> None:
    """Печатает строку как есть."""
    print(text)


def print_reply(text: str) -> None:
    """Печатает ответ программы: каждая строка с префиксом «Агни> ».

    Строка с пометкой статуса печатается цветом и без самой пометки;
    обычная строка — как есть.
    """
    prefix = _paint("{}> ".format(identity.NAME), _BOLD, _CYAN)
    for line in text.splitlines() or [""]:
        mark = _mark_of(line)
        if mark is None:
            print(prefix + line)
        else:
            print(prefix + _paint(line[len(mark):], _BOLD, STATUS_MARKS[mark]))


def print_banner(text: str) -> None:
    """Печатает приветственный баннер в рамке из «=».

    Ширина рамки — по самой длинной строке, но не шире BANNER_WIDTH:
    длинные строки баннера (закономерности, ценный пробел — этапы
    41/94) иначе растягивали рамку на весь экран, и баннер
    переставал читаться. Строки длиннее рамки не рвутся посреди
    слова — переносятся по словам (слова длиннее рамки остаются
    целиком: перенос внутри слова читается хуже обрезки).
    """
    lines: list = []
    for line in text.splitlines():
        if len(line) <= BANNER_WIDTH:
            lines.append(line)
            continue
        words = line.split(" ")
        current = ""
        for word in words:
            candidate = word if not current else current + " " + word
            if len(candidate) > BANNER_WIDTH and current:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
    width = max(len(line) for line in lines) + 4
    print_line(_paint("=" * width, _DIM))
    for line in lines:
        print_line("  " + _paint(line, _BOLD))
    print_line(_paint("=" * width, _DIM))


def print_goodbye() -> None:
    """Прощание при завершении программы."""
    print_line("До встречи!")
