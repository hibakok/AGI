"""Общая библиотека мастерской: регистрация проверок и запуск программы.

Маленькие кирпичики, которыми пользуются все проверки (tools/selfcheck.py,
tools/e2e.py): счётчики пройденного/упавшего, печать строки [ OK ] / [FAIL],
запуск «python -m agi» с текстом на входе и изолированная папка данных.
Папка tools/ — мастерская ИИ, не часть программы: код из agi/ её не читает.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

# Корень репозитория — папка над tools/ (нужен для импорта пакета agi).
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PASS = []
FAIL = []


def expect(name: str, condition: bool, detail: str = "") -> None:
    """Регистрирует одну проверку и печатает строку [ OK ] / [FAIL]."""
    mark = "[ OK ]" if condition else "[FAIL]"
    line = mark + " " + name
    if detail:
        line += " — " + detail
    print(line)
    (PASS if condition else FAIL).append(name)


def run_program(stdin_text: str):
    """Запускает «python -m agi», подаёт текст на вход, ждёт окончания.

    Возвращает CompletedProcess (stdout/stderr уже прочитаны). Используют
    сквозные проверки (tools/e2e.py) и проверка интерфейса: программа
    запускается по-настоящему, как это делает пользователь.
    """
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "agi"],
        input=stdin_text,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(ROOT),
        env=env,
        timeout=30,
    )


def mind_reply(state, phrase: str) -> str:
    """Ответ мышления на фразу (уроки + рефлексы), минуя реестр команд."""
    from agi.core import mind

    return mind.think(phrase, state)


def isolated_data_dir() -> str:
    """Временная папка данных, чтобы проверка не трогала данные пользователя.

    Переменная AGI_DATA направляет туда и программу, и её проверки
    (см. agi/system/paths.py). Вызывающий сам убирает папку после работы.
    """
    folder = tempfile.mkdtemp(prefix="agi_selfcheck_")
    os.environ["AGI_DATA"] = folder
    return folder
