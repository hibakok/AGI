# -*- coding: utf-8 -*-
"""Проверки этапа 133 (страховка R19 — шаг 2: золотые диалоги).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage132_check.py. Ступень R19 «Самомодификация структуры»
(docs/Лестница AGI.md, этаж 6 — столп миссии): прежде чем система
получит право править свой код, её сегодняшнее поведение фиксируется
золотом — записанными репликами живого диалога (tools/golden.py +
tools/golden.json). Что проверяется:

1. ЗОЛОТО ЖИВО: все сценарии отвечают дословно записанному
   (путь реплики — настоящий оборот repl.turn этапа 132);
2. ДЕТЕРМИНИЗМ: два прогона сценария совпадают (записано золотом
   с двойным прогоном и проверено здесь же — сверкой);
3. ИММУНИТЕТ ЛОВИТ: подмена ОДНОЙ буквы в записи золота обязана
   быть замечена сверкой (иммунная система, которая не падает
   на подмене, — не иммунная система);
4. ФАЙЛ ЧЕСТЕН: реплики сценариев в golden.json те же, что
   в SCENARIOS модуля (изменение сценария без перезаписи — ошибка).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import golden
from checklib import expect


def check_golden() -> None:
    """Золото живо: все сценарии отвечают дословно записанному."""
    for ok, name, detail in golden.verify():
        expect("золото: «{}» — дословно".format(name), ok, detail)


def check_immune() -> None:
    """Иммунитет ловит: подмена буквы в записи замечается сверкой."""
    # Честная подмена: копия золота с одной изменённой буквой лежит
    # в золоте МЕЛЬКОВАННО — только на время проверки, в своей папке
    # (golden.GOLDEN_PATH подменяется и возвращается назад).
    original = golden.GOLDEN_PATH
    folder = Path(tempfile.mkdtemp(prefix="golden_tamper_"))
    fake = folder / "golden.json"
    data = json.loads(original.read_text(encoding="utf-8"))
    data["сценарии"][0]["ответы"][0] += " (подмена)"
    fake.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                     encoding="utf-8")
    golden.GOLDEN_PATH = fake
    try:
        results = golden.verify()
        first = results[0]
        expect("золото: подмена замечена ({} не прошла)".format(
            first[1]), not first[0], first[2])
        # Подмена только в первом сценарии: остальные остаются верны —
        # сверка называет вину точечно, а не «всё плохо».
        expect("золото: точечная вина — соседние сценарии верны",
               all(ok for ok, _, _ in results[1:]))
    finally:
        golden.GOLDEN_PATH = original
        fake.unlink()
        folder.rmdir()


def check_file_honest() -> None:
    """Файл честен: реплики записи — те же, что в SCENARIOS модуля."""
    data = json.loads(golden.GOLDEN_PATH.read_text(encoding="utf-8"))
    recorded = {item["имя"]: item["реплики"]
                for item in data["сценарии"]}
    for name, phrases in golden.SCENARIOS:
        expect("золото: реплики «{}» — как в модуле".format(name),
               name in recorded and recorded[name] == phrases)
    expect("золото: лишних сценариев в записи нет",
           set(recorded) == {name for name, _ in golden.SCENARIOS})
    expect("золото: у каждой записи есть ответы",
           all(item["ответы"] for item in data["сценарии"]))


def run_all() -> None:
    """Все проверки этапа 133 (страховка R19 — золотые диалоги)."""
    check_golden()
    check_immune()
    check_file_honest()
