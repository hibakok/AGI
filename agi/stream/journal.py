# -*- coding: utf-8 -*-
"""Журнал диалога -> обороты Потока: строки встреч -> пары «фраза, ответ».

Кирпичик: turns_of (строки журнала, слова-команды skip -> обороты). Обороты,
чья реплика начинается словом из skip (команды), не берутся: вывод команд —
не речь, модель не учится говорить «статусом».
"""
from __future__ import annotations

from typing import List, Optional, Tuple


def turns_of(lines: List[str], skip=frozenset()) -> List[Tuple[str, str]]:
    """Обороты «фраза человека, ответ программы» из строк журнала."""
    turns: List[Tuple[str, str]] = []
    pending: Optional[str] = None
    for line in lines:
        marker = "] П: "
        if marker in line:
            text = line.split(marker, 1)[1]
            pending = None if text.split(" ")[0] in skip else text
            continue
        marker = "] А: "
        if marker in line and pending is not None:
            turns.append((pending, line.split(marker, 1)[1]))
            pending = None
    return turns
