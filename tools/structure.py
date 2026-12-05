# -*- coding: utf-8 -*-
"""Структурная проверка: переопределения имён на верхнем уровне модулей.

Страховка живого дефекта этапа 111: в agi/core/checks_self.py жили
ДВЕ функции run_self_checks — вторая молча перекрывала первую,
и проверки R15 не работали в «статусе», хотя этапы 108–110
заявляли их (Python не ругается на переопределение — просто берёт
последнее). Правило кирпичиков («одно имя — один кирпичик»)
охраняется здесь: ast обходит все модули программы и ищет повторные
def/class на верхнем уровне файла. Гигиена лимита строк (этап 112):
вынесено из tools/selfcheck.py отдельным модулем по прецеденту
stages.py — мастерская растёт кирпичиками, как и программа.
"""
from __future__ import annotations

import ast

from checklib import ROOT, expect


def duplicate_definitions() -> list:
    """Список переопределений: «путь: имя (строка)» по всем модулям agi."""
    duplicates = []
    for path in sorted((ROOT / "agi").rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"),
                         filename=str(path))
        seen = set()
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                                 ast.ClassDef)):
                if node.name in seen:
                    duplicates.append("{}: {} (строка {})".format(
                        path.relative_to(ROOT), node.name, node.lineno))
                seen.add(node.name)
    return duplicates


def check() -> None:
    """Регистрирует структурную проверку (правила мастерской)."""
    duplicates = duplicate_definitions()
    expect("структура: переопределений имён в agi нет", not duplicates,
           "; ".join(duplicates[:5]))
