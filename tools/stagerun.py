# -*- coding: utf-8 -*-
"""Гонять ВЫБРАННЫЕ проверки этапов по списку — без экспресса и без полного яруса.

Зачем: `selfcheck --stages N` каждый раз прогоняет и экспресс (~80 с), а полный
ярус — полчаса; сравнить пару модулей на двух копиях репозитория (своя и
нетронутая) — минута. Модуль этапа — tools/stage<N>_check.py: вызывается его
run_all(); строки «[FAIL]» и «[ FAIL ]» считаются (сессия 303: прежде видел только без пробелов и называл красное зелёным), исключение внутри модуля — «упал».

Вход — корень репозитория и номера этапов; выход — по строке на модуль:
«ok», «красный n» или «упал: …». AGI_DATA — своя папка данных (общая папка
selfcheck — его правило, здесь — своя, чтобы прогоны не мешали друг другу).

Запуск (из корня репозитория):  python3 tools/stagerun.py 16 19 81
                                  python3 tools/stagerun.py --root /путь/к/копии 16 19 81
"""
from __future__ import annotations

import contextlib
import importlib
import io
import os
import sys


def main() -> None:
    root, numbers = os.path.dirname(os.path.dirname(os.path.abspath(__file__))), []
    argv = sys.argv[1:]
    if argv[:1] == ["--root"]:
        root, argv = argv[1], argv[2:]
    numbers = argv
    if not numbers:
        print(__doc__)
        return
    sys.path[:0] = [os.path.join(root, "tools"), root]
    os.environ["AGI_DATA"] = os.path.join("/tmp", "agi_stagerun_" + str(os.getpid()))
    os.makedirs(os.environ["AGI_DATA"], exist_ok=True)
    red = 0
    for number in numbers:
        name = "stage%s_check" % number
        buf, status = io.StringIO(), "ok"
        try:
            with contextlib.redirect_stdout(buf):
                importlib.import_module(name).run_all()
        except BaseException as error:  # noqa: BLE001 — любая авария модуля называется, цикл идёт дальше
            status = "упал: %s: %s" % (type(error).__name__, str(error)[:120])
        fails = [line for line in buf.getvalue().splitlines() if line.startswith("[FAIL]") or line.startswith("[ FAIL ]")]
        red += bool(fails) or status != "ok"
        print("%-16s %s%s" % (name, ("красный %d" % len(fails)) if fails else status,
                              "" if not fails or status == "ok" else " + " + status), flush=True)
    print("stagerun: модулей %d, красных %d" % (len(numbers), red))
    sys.exit(1 if red else 0)


if __name__ == "__main__":
    main()
