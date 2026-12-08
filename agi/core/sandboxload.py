# -*- coding: utf-8 -*-
"""Загрузка кирпичиков песочницы: исполнение, импорт, маркер (гигиена этапа 158).

Прецеденты деления — blueprint.py из blueprints.py (этап 130),
inheritance.py из triples.py (этап 149): sandbox.py упёрся в потолок
500 строк методики, а песочнице нужен публичный program_of (бутстрап
синтеза — найденные способности становятся кирпичами нового поиска).
Механизм загрузки кирпичиков переезжает сюда без изменения смысла:

- execute(source, name) — исполнить код в новый модуль (ОЗУ, без
  файла; так работают проверки мастерской и «статус»);
- import_from(path, name) — настоящий импорт модуля из файла
  (способности, пережившие перезапуск);
- marked(path) — правда ли, что файл СВОЙ (маркер первой строки
  blueprints.MARK): случайный .py в папке кирпичиков не исполняется.

Модуль знает только файлы и код кирпичиков; ни про состояние, ни
про мышление он не знает.
"""
from __future__ import annotations

import importlib.util
import types
from typing import Optional

from ..system import files
from ..system.files import PathLike
from . import blueprints


def execute(source: str, name: str) -> Optional[types.ModuleType]:
    """Исполняет код в новый модуль (ОЗУ, без файла)."""
    try:
        module = types.ModuleType("кирпичик_{}".format(name))
        exec(compile(source, "кирпичик {}".format(name), "exec"),
             module.__dict__)
        return module
    except Exception:  # битый код чертежа не роняет мышление
        return None


def import_from(path: PathLike, name: str) -> Optional[types.ModuleType]:
    """Импортирует модуль из файла (настоящий путь файла)."""
    try:
        spec = importlib.util.spec_from_file_location(
            "кирпичик_{}".format(name), str(path))
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    except Exception:  # битый файл не роняет песочницу
        return None


def marked(path: PathLike) -> bool:
    """Правда ли, что файл — СВОЙ кирпичик (маркер первой строки)."""
    head = files.read_text(path)
    if head is None:
        return False
    for line in head.splitlines()[:2]:
        if line.startswith(blueprints.MARK):
            return True
    return False
