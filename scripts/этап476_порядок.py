#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Наведение порядка этапа 476: архив разовых замеров и чистка «Наработок».

Запуск ИЗ КОРНЯ репозитория (один раз, после распаковки архива этапа):

    python scripts/этап476_порядок.py

Что делает (повторный запуск безопасен — уже сделанное пропускается):
1. разовые скрипты прошлых этапов tools/probe*.py, tools/explore*.py,
   tools/diag*.py переносит в tools/архив/ (в git-репозитории — через
   git mv, история сохраняется; живые окна stage*_check.py не трогает);
2. удаляет из «Наработок» материалы, уже внедрённые в проект:
   папку СЕССИЯ_265 и три файла ЗАДАЧА (их факты живут в CHANGELOG.md,
   планы — в «Глобальных планах», уроки — в docs/Уроки.md).

Вход — дерево репозитория; выход — список сделанного на экране.
Функция — одним действием владельца привести папки в порядок.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
ARCHIVE = TOOLS / "архив"
WORK = ROOT / "Наработки"
STALE = ["СЕССИЯ_265", "ЗАДАЧА_генеральный_синтез.md",
         "ЗАДАЧА_программы_из_программ.md", "ЗАДАЧА_единая_петля_роста.md"]


def in_git() -> bool:
    """Репозиторий ли это (для git mv вместо простого переноса)."""
    return (ROOT / ".git").exists()


def move(source: Path, target: Path) -> str:
    """Перенести файл: git mv в репозитории, иначе shutil.move."""
    target.parent.mkdir(parents=True, exist_ok=True)
    if in_git():
        done = subprocess.run(["git", "mv", str(source), str(target)],
                              cwd=str(ROOT), capture_output=True)
        if done.returncode == 0:
            return "git mv"
    shutil.move(str(source), str(target))
    return "перенос"


def archive_probes() -> int:
    """Разовые замеры прошлых этапов — в tools/архив/."""
    moved = 0
    for path in sorted(TOOLS.glob("*.py")):
        name = path.name
        if name.startswith(("probe", "explore", "diag")) and name.endswith(".py"):
            move(path, ARCHIVE / name)
            moved += 1
    return moved


def clean_work() -> int:
    """Удалить из «Наработок» уже внедрённые материалы."""
    removed = 0
    for name in STALE:
        path = WORK / name
        if path.is_dir():
            shutil.rmtree(path)
            removed += 1
        elif path.exists():
            path.unlink()
            removed += 1
    return removed


def main() -> None:
    moved = archive_probes()
    removed = clean_work()
    print("В архив tools/архив/ перенесено файлов: {}".format(moved))
    print("Из «Наработок» удалено внедрённого: {}".format(removed))
    print("Готово. Проверка: python tools/selfcheck.py")


if __name__ == "__main__":
    sys.exit(main())
