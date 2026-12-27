# -*- coding: utf-8 -*-
"""Разведка этапа 458: карта «deep»-молчаний — каких семейств не хватает.

Фронт «сеятель многих семейств» (Наработки/СЕССИЯ_250/РАЗМЫШЛЕНИЯ_
АКТ1.md). Правило 405 живо: семейство сеется, только если его
нельзя собрать из имеющихся — значит, сначала ЗАМЕР: какие
естественные батареи живой оборот честно не находит даже ночным
бюджетом (глубина +1, луч ×16). Кандидаты разведки — естественные
просьбы разных СИГНАТУР (строка → число, строка → строка), не
выдуманные слова.

УРОК ПЕРВОЙ РЕДАКЦИИ (живой замер): батарея не ищется «счистую»,
если в том же процессе до неё смонтировались опоры/способности —
перебор поёт чужим материалом. Каждая батарея гоняется
в СВОЁМ дочернем процессе (изоляция языка и опор побитово),
итог — честная карта: НАШЛАСЬ / «не нашлось» (deep — материала
семейства в языке НЕТ).

Запуск:  python tools/explore458_gaps.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Кандидаты: (предмет, батарея пар) — естественные просьбы.
CANDIDATES = [
    # --- строка -> число: счёт РАЗ (подстроки) ---
    ("сколько раз кот",
     [("кот кот дом", "2"), ("кот", "1"), ("дом кот", "1"),
      ("кот кот кот", "3")]),
    ("сколько раз аб",
     [("абаб", "2"), ("бабаб", "2"), ("аб", "1"), ("абабаб", "3")]),
    # --- строка -> строка: края ---
    ("первая буква",
     [("дом", "д"), ("кот", "к"), ("море", "м"), ("лес", "л")]),
    ("последняя буква",
     [("дом", "м"), ("кот", "т"), ("море", "е"), ("лес", "с")]),
    # --- строка -> строка: переворот ---
    ("наоборот",
     [("дом", "мод"), ("кот", "ток"), ("море", "ером"), ("лес", "сел")]),
    # --- строка -> число: позиции ---
    ("какая позиция буквы о",
     [("дом", "2"), ("кот", "1"), ("море", "2"), ("осёл", "1")]),
    # --- контроль: правды ВНУТРИ языка (замер не слеп) ---
    ("сколько слов",
     [("дом кот", "2"), ("кот", "1"), ("а б в", "3"), ("кот дом", "2")]),
    ("сколько букв о",
     [("молоко", "3"), ("поле", "1"), ("кот", "1"), ("осёл", "1")]),
]

# Одно проверяемое слово на батарею (всё остальное — синтаксис).
MARKER_WORDS = ("кот", "аб", "дом", "море", "осёл", "лес")


def _child(subject: str, examples) -> None:
    """Дочерний процесс: ОДНА батарея, ночной бюджет, изолированная папка."""
    import json as _json
    import os as _os
    import shutil as _shutil
    import sys as _sys

    _sys.path.insert(0, "tools")
    from checklib import isolated_data_dir

    folder = isolated_data_dir()
    try:
        from agi.core.state import AppState
        from agi.core import forge, forge_night

        state = AppState(ram=False)
        answer = forge.try_subject(subject, list(examples), state, "",
                                  budget=forge_night.budget())
        print(_json.dumps({"subject": subject,
                           "found": answer is not None},
                          ensure_ascii=False))
    finally:
        _os.environ.pop("AGI_DATA", None)
        _shutil.rmtree(folder, ignore_errors=True)


def main() -> None:
    root = str(Path(__file__).resolve().parent)
    repo = str(Path(__file__).resolve().parent.parent)
    results = {}
    for subject, examples in CANDIDATES:
        proc = subprocess.run(
            [sys.executable, "-c", _child_source(),
             subject, json.dumps(examples, ensure_ascii=False)],
            cwd=repo, capture_output=True, text=True, timeout=240,
            env={**os.environ, "PYTHONPATH": repo,
                 "PYTHONDONTWRITEBYTECODE": "1"})
        out = proc.stdout.strip().splitlines()
        line = out[-1] if out else "{}"
        try:
            data = json.loads(line)
        except Exception:
            data = {"subject": subject, "found": None,
                    "err": proc.stderr[-200:]}
        results[subject] = data
        print("{:28s} -> {}".format(
            subject, "НАШЛАСЬ" if data.get("found")
            else "не нашлось (deep) {}".format(data.get("err", "")[:60])))
    deeps = [s for s, d in results.items() if not d.get("found")]
    print()
    print("DEEP-МОЛЧАНИЯ:", ", ".join(deeps) or "нет")


def _child_source() -> str:
    """Исходник ребёнка: определение + ВЫЗОВ с argv (getsource
    даёт только определение — без вызова ребёнок молчал бы)."""
    import inspect

    body = inspect.getsource(_child)
    call = ("import sys as _s, json as _j\n"
            "_child(_s.argv[1], _j.loads(_s.argv[2]))\n")
    return body + call


if __name__ == "__main__":
    main()
