#!/usr/bin/env python3
"""Быстрая проверка всего репозитория (пара секунд).

Это инструмент мастерской ИИ (папка tools/), не часть программы.
Запуск из корня репозитория:  python tools/selfcheck.py
Выходной код 0 — всё хорошо, 1 — есть проблемы. Эту же проверку
запускает CI на GitHub (вкладка Actions).
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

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


def check_core() -> None:
    """Ядро: встроенная самопроверка программы (та же, что в «статус»)."""
    from agi.core import selfcheck

    for one in selfcheck.run_checks():
        expect("ядро: " + one.name, one.ok, one.detail)


def check_console() -> None:
    """Консоль: реестр команд и работа с памятью через команды."""
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState()
    expect("консоль: реестр команд не пуст", len(commands.COMMANDS) > 0)
    expect("консоль: у каждой команды есть описание",
           all(command.description for command in commands.COMMANDS))
    expect("консоль: справка перечисляет все команды",
           all(command.names[0] in commands.help_text() for command in commands.COMMANDS))
    expect("консоль: неизвестное слово — не команда",
           commands.try_handle("абракадабра", state) is None)
    expect("консоль: «выход» даёт сигнал завершения",
           commands.try_handle("выход", state) is commands.EXIT_REPLY)
    commands.try_handle("запомни город = Москва", state)
    expect("консоль: «запомни» сохраняет факт",
           state.memory.get_fact("город") == "Москва")
    recall = commands.try_handle("вспомни город", state)
    expect("консоль: «вспомни» возвращает факт", recall == "город = Москва.", str(recall))
    forget = commands.try_handle("забудь город", state)
    expect("консоль: «забудь» удаляет факт",
           "удалён" in forget and state.memory.get_fact("город") is None, str(forget))


def check_mind() -> None:
    """Мышление: рефлексы и запасной ответ."""
    from agi.core import identity, mind
    from agi.core.state import AppState

    state = AppState()
    expect("мышление: узнаёт приветствие", identity.NAME in mind.think("Привет!!!", state))
    expect("мышление: отвечает на незнакомое", "помощь" in mind.think("ыыы 123", state))
    expect("мышление: пустой ввод не ломает", mind.think("", state) != "")


def check_entry() -> None:
    """Точка входа: start.py импортируется без ошибок."""
    import start  # noqa: F401 — достаточно, что импорт проходит

    expect("вход: start.py импортируется", True)


def _run_program(stdin_text: str):
    """Запускает «python -m agi», подаёт текст на вход, ждёт окончания."""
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


def check_e2e() -> None:
    """Сквозной запуск: программа стартует, отвечает и завершается без ошибок."""
    first = _run_program("выход\n")
    expect("сквозной: старт и чистое завершение", first.returncode == 0,
           first.stderr.strip()[:200])
    expect("сквозной: печатает прощание", "До встречи" in first.stdout)
    second = _run_program("привет\nкто\nвыход\n")
    expect("сквозной: баннер на месте", "Агни" in second.stdout and "универсальный" in second.stdout)
    expect("сквозной: рассказ о себе", "Что я уже умею" in second.stdout)


def main() -> int:
    """Запускает все группы проверок и печатает итог."""
    print("Проверка репозитория: " + str(ROOT) + "\n")
    check_core()
    check_console()
    check_mind()
    check_entry()
    check_e2e()
    total = len(PASS) + len(FAIL)
    print("\nИтог: {}/{} проверок пройдено.".format(len(PASS), total))
    if FAIL:
        print("Проблемы: " + ", ".join(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
