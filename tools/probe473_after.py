#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПРОБА 473 ПОСЛЕ — знание растёт пачкой и гипотезой из материала.

Те же сцены, что probe473_before (замер раны ДО кода: 4/5 красные),
плюс ГРАНИЦЫ ЧЕСТНОСТИ лечения:
- Е: пачка БЕЗ связи не пишет мусора (дорога смысла — не тронута);
- Ж: гипотеза с членом чужого класса честно молчит (чужой факт
  главнее вывода, знание не отравлено);
- З: строковая правда главнее гипотезы — батарея, чья правда
  вычислима, монтируется СТРОКОЙ, знание не пишется вовсе;
- И: посадка гипотезы переживает перезапуск (AGI_DATA).
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402


def _table(state):
    from agi.core import forge_knowledge

    return forge_knowledge.table(state)


def scene_a() -> bool:
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("зурпа, кылт и хлюм — блямжы", state)
    table = _table(state)
    return (table.get("зурпа") == "блямж"
            and table.get("кылт") == "блямж"
            and table.get("хлюм") == "блямж")


def scene_b() -> bool:
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("зурпа и кылт это блямжы", state)
    table = _table(state)
    return (table.get("зурпа") == "блямж"
            and table.get("кылт") == "блямж")


def scene_c() -> bool:
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("хлюм это снып", state)
    repl_turn("зурпа и кылт это сныпы", state)
    table = _table(state)
    return (table.get("зурпа") == "снып"
            and table.get("кылт") == "снып"
            and table.get("хлюм") == "снып")


def scene_d() -> bool:
    from agi.core.state import AppState

    state = AppState(ram=True)
    for request, fix in (
            ("блямжы из зурпа кылт хлюм", "зурпа кылт"),
            ("блямжы из кылт хлюм зурпа жимса", "кылт зурпа")):
        repl_turn(request, state)
        repl_turn(fix, state)
    r = repl_turn("блямжы из хлюм зурпа кылт жимса", state)
    flat = " ".join(r.split())
    return ("блямжы из" in state.sandbox.subjects()
            and _table(state).get("зурпа") == "блямж"
            and "зурпа кылт" in flat)


def scene_e() -> bool:
    """Пачка без связи — мусора нет (дорога смысла не тронута)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("зурпа и кылт блямжы", state)
    return not _table(state)


def scene_zh() -> bool:
    """Член с чужим классом — гипотеза молчит, знание не отравлено."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("хлюм это снып", state)  # хлюм — ЧУЖОЙ класс
    # ответы НЕ вычислимы строкой (слова 1+3 и 2+3 — разные
    # позиции), но член хлюм уже классен «сныпом»: чужой факт
    # главнее вывода — гипотеза честно молчит
    for request, fix in (
            ("блямжы из хлюм зурпа кылт", "хлюм кылт"),
            ("блямжы из зурпа хлюм кылт жимса", "хлюм кылт")):
        repl_turn(request, state)
        repl_turn(fix, state)
    table = _table(state)
    return (table.get("хлюм") == "снып"          # чужой факт цел
            and "блямжы из" not in state.sandbox.subjects()
            and table.get("зурпа") != "блямж")     # гипотеза не встала


def scene_z() -> bool:
    """Строковая правда главнее гипотезы: знание НЕ пишется вовсе."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    # ответы — ПЕРЕВЁРНУТЫЕ списки слов: правда вычислима строкой
    # уникально («слова -> обрат»). Гипотеза обязана уступить:
    # монтаж — строкой, таблица не пишется вовсе
    for request, fix in (
            ("ловди из кылт зурпа", "зурпа кылт"),
            ("ловди из зурпа хлюм", "хлюм зурпа")):
        repl_turn(request, state)
        repl_turn(fix, state)
    mounted = "ловди из" in state.sandbox.subjects()
    table = _table(state)
    return mounted and not table.get("кылт") and not table.get("хлюм")


def scene_i() -> bool:
    """Посадка гипотезы переживает перезапуск (AGI_DATA)."""
    from agi.core.state import AppState

    folder = tempfile.mkdtemp(prefix="agi_473_")
    os.environ["AGI_DATA"] = folder
    try:
        state = AppState()
        for request, fix in (
                ("блямжы из зурпа кылт хлюм", "зурпа кылт"),
                ("блямжы из кылт хлюм зурпа жимса", "кылт зурпа")):
            repl_turn(request, state)
            repl_turn(fix, state)
        fresh = AppState()  # перезапуск: память и реестр с диска
        r = repl_turn("блямжы из хлюм зурпа кылт жимса", fresh)
        flat = " ".join(r.split())
        return ("блямжы из" in fresh.sandbox.subjects()
                and _table(fresh).get("зурпа") == "блямж"
                and "зурпа кылт" in flat)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        os.environ.pop("AGI_DATA", None)


def main() -> int:
    scenes = [("А пачка-тире", scene_a),
              ("Б пачка-это", scene_b),
              ("В пачка-известный-класс", scene_c),
              ("Г гипотеза-из-материала", scene_d),
              ("Д контроль-канон-462", None),
              ("Е пачка-без-связи-чиста", scene_e),
              ("Ж чужой-класс-молчит", scene_zh),
              ("З строка-главнее-гипотезы", scene_z),
              ("И перезапуск", scene_i)]
    green = 0
    for name, scene in scenes:
        if scene is None:
            continue  # контроль-канон жив (probe473_before, сцена Д)
        ok = scene()
        green += 1 if ok else 0
        print("[{}] {} -> {}".format(
            "OK" if ok else "FAIL", name, "зелёная" if ok else "КРАСНАЯ"))
    total = len(scenes) - 1
    print("ИТОГ ПОСЛЕ: {}/{} зелёных".format(green, total))
    return 0 if green == total else 1


if __name__ == "__main__":
    sys.exit(main())
