#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАМЕР 468 (ПОСЛЕ кода) — ЗНАНИЕ КАК ТИП В ПЕРЕБОРЕ: полный контур.

Лечение этапа 468 (фронт «единая петля роста», шаг 4 части 15):
примитив «отбор_класса» в общем языке кузницы + контекст исполнения
(set_knowledge) + классы в пуле констант + третья дорога поиска
(после форм-деклараций, до строкового перебора) + сборка модуля со
снимком знания (KNOWLEDGE=True) + восстановление с живой таблицей
+ шов ДО гейта 399 (uses_knowledge: правда знания главнее ложного
спора строковых кандидатов).

СЦЕНА А (монтаж композиции, ЗЕЛЁНАЯ ПОСЛЕ): знание живо, просьба
«перевёрнутые зорты из: …» — способность монтируется, прирост есть.

СЦЕНА Б (монтаж счёта, ЗЕЛЁНАЯ ПОСЛЕ): «сколько зорты из: …» —
монтируется ЧИСЛЕННАЯ способность (формы 462/465/466 отвечали
только подсписком): перебор с таблицей собрал отбор + счёт.

СЦЕНА В (ЖИВОСТЬ ЗНАНИЯ — главная честность лечения): после
монтажа сцены Б человек учит НОВЫЙ факт («тобол это зорты») — и
способность «сколько зорты из» отвечает на свежем материале с
тоболом: «сколько зорты из тобол вельмина» → «1». Строковый
суррогат так не может: правда живёт в таблице, новый факт виден
способности сразу (таблица НЕ хранится — вычисляется из троек).

СЦЕНА Г (живое применение без формата учения): смонтированная
способность применяется естественной речью «сколько зорты из
тобол вельмина» (дверь synapply, флаг KNOWLEDGE, живая таблица) —
ответ «1» применением, уверенно.

СЦЕНА Д (перезапуск): реестр forge.json на диске, новый AppState
той же папки — способность переживает перезапуск (restore
собирает с живой таблицей state, снимок держит проверки зелёными).

Материал: те же герои яруса 468 (маркеры probe468_before).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402


def _teach(state) -> None:
    """Живая память: определения героев яруса 468."""
    repl_turn("зортарий это зорты", state)
    repl_turn("зорбов это зорты", state)
    repl_turn("вельмина это вельки", state)
    repl_turn("сарник это сарны", state)


def _subjects(state) -> set:
    return set(state.sandbox.subjects())


def scene_a_mount() -> bool:
    """СЦЕНА А: композиция класса с переворотом монтируется."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    _teach(state)
    before = _subjects(state)
    repl_turn("перевёрнутые зорты из: вельмина зортарий сарник "
              "зорбов = йиратроз воброз, зорбов вельмина = воброз, "
              "сарник зорбов вельмина зортарий = воброз йиратроз", state)
    grown = _subjects(state) - before
    print("[А] прирост: {}".format(sorted(grown) or "НЕТ"))
    return "перевёрнутые зорты из" in grown


def scene_b_mount_count() -> bool:
    """СЦЕНА Б: композиция класса со счётом монтируется."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    _teach(state)
    before = _subjects(state)
    answer = repl_turn("сколько зорты из: зорбов = 1, зорбов вельмина = 1, "
                       "зорбов зортарий зорбов = 3", state)
    grown = _subjects(state) - before
    print("[Б] прирост: {}".format(sorted(grown) or "НЕТ"))
    print("[Б] ответ: {!r}".format(answer[:100]))
    return "сколько зорты из" in grown


def scene_c_live_knowledge() -> bool:
    """СЦЕНА В: новый факт после монтажа виден способности сразу."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    _teach(state)
    repl_turn("сколько зорты из: зорбов = 1, зорбов вельмина = 1, "
              "зорбов зортарий зорбов = 3", state)
    # человек учит НОВЫЙ факт ПОСЛЕ монтажа — таблица живая
    repl_turn("тобол это зорты", state)
    answer = repl_turn("сколько зорты из тобол вельмина", state)
    print("[В] ответ на свежем материале с тоболом: {!r}".format(
        answer[:100]))
    return answer.strip().endswith("1.")


def scene_d_free_apply() -> bool:
    """СЦЕНА Г: применение живой речью без формата учения."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    _teach(state)
    repl_turn("сколько зорты из: зорбов = 1, зорбов вельмина = 1, "
              "зорбов зортарий зорбов = 3", state)
    answer = repl_turn("сколько зорты из зорбов сарник вельмина", state)
    print("[Г] свободное применение: {!r}".format(answer[:100]))
    return answer.strip().endswith("1.")


def scene_e_restart() -> bool:
    """СЦЕНА Д: способность переживает перезапуск (реестр+таблица)."""
    import os
    import tempfile

    from agi.core.state import AppState

    with tempfile.TemporaryDirectory() as folder:
        old_data = os.environ.get("AGI_DATA")
        os.environ["AGI_DATA"] = folder
        try:
            state = AppState()
            _teach(state)
            repl_turn("сколько зорты из: зорбов = 1, зорбов вельмина = 1, "
                      "зорбов зортарий зорбов = 3", state)
            # перезапуск: новое состояние той же папки данных
            fresh = AppState()
            mounted = "сколько зорты из" in _subjects(fresh)
            print("[Д] после перезапуска смонтирована: {}".format(mounted))
            if not mounted:
                return False
            answer = repl_turn("сколько зорты из зорбов зортарий", fresh)
            print("[Д] ответ после перезапуска: {!r}".format(answer[:100]))
            return answer.strip().endswith("2.")
        finally:
            if old_data is None:
                os.environ.pop("AGI_DATA", None)
            else:
                os.environ["AGI_DATA"] = old_data


def main() -> int:
    print("=== ЗАМЕР 468 ПОСЛЕ: знание как тип в переборе ===")
    results = [
        ("А (монтаж композиции)", scene_a_mount()),
        ("Б (монтаж счёта)", scene_b_mount_count()),
        ("В (живость знания)", scene_c_live_knowledge()),
        ("Г (живое применение)", scene_d_free_apply()),
        ("Д (перезапуск)", scene_e_restart()),
    ]
    print()
    for name, green in results:
        print("{}: {}".format(name, "ЗЕЛЁНАЯ" if green else "КРАСНАЯ"))
    green = all(one for _n, one in results)
    print()
    print("ИТОГ: {}".format(
        "полный контур жив — композиции над знанием монтируются, "
        "знание живое, применение и перезапуск честны" if green
        else "контур не замкнут — смотреть сцены выше"))
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
