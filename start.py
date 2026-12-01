# -*- coding: utf-8 -*-
"""Точка входа: двойной клик или «python start.py».

Логики здесь нет — только запуск agi.main.run() и пауза перед закрытием
окна (для запуска двойным кликом на Windows). Чтобы отключить паузу,
установите переменную окружения AGI_NOPAUSE=1.
"""
import os
import sys

from agi.main import run


def _pause_on_windows() -> None:
    """Windows: не даёт окну закрыться сразу (после двойного клика).

    Отключается переменной окружения AGI_NOPAUSE=1.
    """
    if sys.platform == "win32" and os.environ.get("AGI_NOPAUSE") != "1":
        try:
            input("\nНажмите Enter, чтобы закрыть окно...")
        except EOFError:
            pass


def main() -> None:
    """Запуск программы с аккуратной обработкой прерывания (Ctrl+C)."""
    try:
        run()
    except KeyboardInterrupt:
        print("\nПрервано пользователем.")
    finally:
        _pause_on_windows()


if __name__ == "__main__":
    main()
