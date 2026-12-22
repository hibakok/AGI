# -*- coding: utf-8 -*-
r"""Проверки этапа 375 — «ТИХАЯ ЗЕЛЁНАЯ ЛОЖЬ СЧЁТЧИКА» (0.365.0).

Инфраструктура мастерской (хвост «тихой зелёной лжи» этапа 365:
sys.exit в run_all был лишь ПЕРВОЙ дырой). Живая проба ДО кода —
tools/probe375_before.py (сцены А–Г): «checklib» и «tools.checklib»
жили ДВУМЯ экземплярами одного файла — PASS/FAIL проверок этапов
(импорт «tools.checklib»: 17 модулей, 357–374) жил в своём
экземпляре, итог tiers.main() читал только свой: упавшие проверки
этапов не роняли ни локальный итог, ни CI. Замер на чистом дереве
HEAD: окно 366–373 печатало «Итог: 317/317» при ШЕСТИ живых [FAIL]
(протухшие проверки 366/368/371 — невидимые с этапов 372–373).

ЛЕЧЕНИЕ (одна валюта — один экземпляр):

- АЛИАС в checklib: первый импорт под любым именем регистрирует
  второе имя собой в sys.modules — экземпляр всегда один;
- СТРАХОВКА в машине итога (tiers._counter_whole): два экземпляра —
  громкий ОТКАЗ (код 2), тихая ложь не возвращается;
- ПРОТУХШИЕ ПРОВЕРКИ починены до текущей истины (366: пачка пар —
  форма с 373; 368: запросы — пары 372, род языка исцелён 374;
  371: запросы — пары 372).

Проверки:

1. ОДИН ЭКЗЕМПЛЯР: оба имени — один объект модуля, счётчики те же.
2. СЧЁТЧИК ВИДИТ ВСЁ: expect через «tools.checklib» растит
   счётчик «checklib» (именно этого не было до этапа).
3. СТРАХОВКА ЖИВА: tiers._counter_whole на живом дереве тиха
   (отказ — только при разрыве).
4. ФОРМАТЫ ПРОВЕРОК НЕ РАЗОРВАНЫ: старые (from checklib import)
   и новые (from tools.checklib import) импорты — один экземпляр.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import checklib  # noqa: E402
from tools.checklib import expect  # noqa: E402


def _packed():
    """Экземпляр «tools.checklib» (алиас этапа 375 — один объект).

    importlib честно возвращает sys.modules-алиас: прямой импорт
    атрибутом (import tools.checklib; tools.checklib.X) алиас не
    вешает на родителя — здесь один вход для всех сцен.
    """
    import importlib

    return importlib.import_module("tools.checklib")


def one_instance() -> None:
    """1: оба имени — один экземпляр, счётчики общие."""
    packed = _packed()
    expect("375-экземпляр: checklib — это tools.checklib",
           checklib is packed)
    expect("375-экземпляр: счётчик PASS — один на оба имени",
           checklib.PASS is packed.PASS)
    expect("375-экземпляр: счётчик FAIL — один на оба имени",
           checklib.FAIL is packed.FAIL)


def counter_sees_all() -> None:
    """2: проверка через «tools.checklib» видна счётчику итога."""
    before = len(checklib.PASS)
    _packed().expect("375-счётчик: зонд виден итогу", True)
    expect("375-счётчик: итог видит проверки этапов (зонд)",
           len(checklib.PASS) == before + 1,
           "рост: {}".format(len(checklib.PASS) - before))


def guard_alive() -> None:
    """3: страховка машины итога жива и тиха на целом дереве."""
    import tiers  # машина ярусов

    quiet = True
    try:
        tiers._counter_whole()
    except SystemExit:
        quiet = False
    expect("375-страховка: _counter_whole тиха на целом счётчике",
           quiet)


def import_styles() -> None:
    """4: оба стиля импорта проверок — один экземпляр."""
    import importlib

    fresh = importlib.import_module("checklib")
    packed = importlib.import_module("tools.checklib")
    expect("375-импорты: повторный import обоих имён — тот же",
           fresh is checklib and packed is _packed()
           and fresh is packed)


def run_all() -> None:
    """Все проверки этапа 375 (порядок сцен пробы)."""
    one_instance()
    counter_sees_all()
    guard_alive()
    import_styles()


if __name__ == "__main__":
    run_all()
