# -*- coding: utf-8 -*-
r"""ЖИВАЯ ПРОБА 375 ДО КОДА — «ТИХАЯ ЗЕЛЁНАЯ ЛОЖЬ СЧЁТЧИКА»
(инфраструктура проверок; материал — хвост «тихой зелёной лжи»
этапа 365: sys.exit в run_all был лишь ПЕРВОЙ дырой).

РАЗРЫВ (замер руками сессии, окно контроля на чистом дереве HEAD):
`python tools/selfcheck.py --stages 366-373` печатает «Итог:
317/317 проверок пройдено» — а в том же логе ШЕСТЬ строк [FAIL]
(протухшие проверки 366/368/371, невидимые с этапов 372–373).
СЧЁТЧИК НЕ ВИДИТ этих проверок ВООБЩЕ: ни их падений, ни их зелени.

ПРИЧИНА ПО КОДУ: checklib живёт ДВУМЯ экземплярами. Импорт
«checklib» (машина ярусов tools/tiers.py, старые проверки) и
«tools.checklib» (проверки этапов, вставляющие корень репозитория
в sys.path и импортирующие пакетно) — ДВА РАЗНЫХ объекта модуля:
списки PASS/FAIL у каждого свои, итог tiers.main() читает только
свой экземпляр. Проверки этапов, импортированные как
«tools.checklib», не роняют ни локальный итог, ни CI --full —
падение этапа может висеть невидимым сколько угодно сессий.

МАТЕРИАЛ (сцены, ОЗУ):

- СЦЕНА А: два имени — два экземпляра (id модулей различаются);
- СЦЕНА Б: expect через «tools.checklib» не попадает в счётчик
  «checklib» (FAIL/PASS списки разные — проверка этапов
  невидима итогу);
- СЦЕНА В: подсчёт масштаба: сколько модулей этапов живут
  в невидимой половине (импорт «tools.checklib» по файлам);
- СЦЕНА Г: следствие — упавшая проверка этапа не меняет итог
  машины ярусов (мини-репетиция: лживое «N/N» при живом FAIL).

ВЫВОД ПРОБЫ (материал для решения этапа 375): счётчик обязан
видеть ВСЕ проверки — алиас одного экземпляра под обоими
именами (checklib), страховка в машине итога (отказ работать
с разорванным счётчиком), протухшие проверки 366/368/371 —
починить до текущей истины (их падения были невидимы). Выходной
код всегда 0 (проба — измерение, не экзамен).

Запуск: python tools/probe375_before.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

sys.path.insert(0, str(ROOT / "tools"))

import checklib  # noqa: E402 — экземпляр №1 («checklib»)
import tools.checklib  # noqa: E402 — экземпляр №2 («tools.checklib»)


def scene_a() -> None:
    """А: два имени — два экземпляра одного файла?"""
    same = checklib is tools.checklib
    print("[А] checklib — это tools.checklib: {}".format(
        "ДА — один экземпляр" if same
        else "НЕТ — ДВА экземпляра (счётчики разные)"))
    print("    id(checklib.PASS)      = {}".format(id(checklib.PASS)))
    print("    id(tools.checklib.PASS) = {}".format(id(tools.checklib.PASS)))


def scene_b() -> None:
    """Б: проверка этапа (через tools.checklib) видна итогу?"""
    before_pass = len(checklib.PASS)
    tools.checklib.expect("зонд пробы 375 (чужая половина)", True)
    grown = len(checklib.PASS) - before_pass
    print("[Б] expect через «tools.checklib» попал в счётчик "
          "«checklib»: {}".format(
              "ДА" if grown == 1 else
              "НЕТ — проверка этапов НЕВИДИМА итогу"))


def scene_c() -> None:
    """В: масштаб невидимой половины — модули этапов по импорту."""
    hidden = []
    counted = []
    for path in sorted((ROOT / "tools").glob("stage*_check.py")):
        text = path.read_text(encoding="utf-8")
        if re.search(r"^from tools\.checklib import", text, re.M):
            hidden.append(path.name)
        elif re.search(r"^from checklib import", text, re.M):
            counted.append(path.name)
    print("[В] модулей этапов: {} всего, {} видимых, {} НЕвидимых "
          "(итог их не считает)".format(
              len(hidden) + len(counted), len(counted), len(hidden)))
    print("    невидимые (первые 12): {}".format(
        ", ".join(hidden[:12])))


def scene_d() -> None:
    """Г: следствие — упавшая проверка этапа не меняет итог машины."""
    # Мини-репетиция лжи: FAIL в чужой половине не виден итогу.
    fails_visible = len(checklib.FAIL)
    tools.checklib.expect("зонд пробы 375 (FAIL чужой половины)", False)
    grown = len(checklib.FAIL) - fails_visible
    print("[Г] FAIL этапа попал в итог: {}".format(
        "ДА — итог упадёт" if grown == 1 else
        "НЕТ — «Итог: N/N пройдено» при живом FAIL (тихая ложь)"))
    # Зонд убираем за собой: проба не калечит счётчик.
    tools.checklib.PASS.clear()
    tools.checklib.FAIL.clear()


def main() -> None:
    print("= ЖИВАЯ ПРОБА 375 ДО КОДА: счётчик проверок =")
    scene_a()
    print()
    scene_b()
    print()
    scene_c()
    print()
    scene_d()
    print()
    print("= ПРОБА ИЗМЕРИЛА РАЗРЫВ СЧЁТЧИКА (выход 0) =")
    sys.exit(0)


if __name__ == "__main__":
    main()
