# -*- coding: utf-8 -*-
"""Проверки этапа 144 (генерационная сверка — R20, шаг 2).

Ступень R20 «Рекурсивное самоулучшение» (docs/Лестница AGI.md, этаж 7
«Сингулярность»): измеримая прокси — «задачи, нерешаемые прошлой
версией, решаются текущей без участия человека». Прецедент сверки
«до/после» уже был (стресс-сверки этапов 136–138, 143), но приём
не был инструментом: каждый этап доказывал ускорение вручную. Этап 144
делает приём прямым — tools/gencmp.py: одна команда гоняет одно и то
же зерно стресса в двух копиях кода (текущая и прошлая из zip-архива
GitHub), каждая — ОТДЕЛЬНЫМ процессом (время не отравлено кэшем другой
стороны), реплики обязаны совпасть дословно.

Что проверяется (быстро, без полного стресса — потолок сессии):

1. ПОЛОВИННЫЙ РЕЖИМ: gencmp без --past замеряет текущий код
   и честно печатает половинный итог; выходной код 0.
2. РЕШЁННЫЕ ЗАДАЧИ: сверка двух итогов — старая падала на реплике,
   текущая отвечает: задача названа решённой; счёт честен.
3. РЕГРЕСС ЛОВИТСЯ: текущая потеряла ответ (пустой ответ там, где
   старая отвечала) — сверка честно красная, выходной код 1.
4. РЕПЛИКИ ОБЯЗАНЫ СОВПАДАТЬ: разные списки реплик — сверка
   недоверительна, честный отказ (код 1) до всяких выводов.
5. ЖИВОЙ ДОЧЕРНИЙ ПРОГОН: дочерний режим (отдельный процесс) гоняет
   то же зерно, что фаззер: реплики gencmp совпадают с fuzz.phrases
   тем же зерном — основа честности сверки.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import random
import subprocess
import sys
from pathlib import Path

from checklib import ROOT, expect

# Быстрый прогон сверки в проверках: секунды, не минуты (полный
# масштаб остаётся запуску руками или CI — прецедент fuzz --full).
CHECK_COUNT = 25
CHECK_SEED = 144


def _gencmp(argv: list) -> subprocess.CompletedProcess:
    """Запускает gencmp отдельным процессом (как CI) и ждёт итога."""
    return subprocess.run(
        [sys.executable, str(ROOT / "tools" / "gencmp.py")] + argv,
        cwd=str(ROOT), capture_output=True, timeout=120)


def check_half_mode() -> None:
    """Половинный режим: без --past текущий код замерен, код 0."""
    done = _gencmp(["--count", str(CHECK_COUNT), "--seed", str(CHECK_SEED)])
    out = done.stdout.decode("utf-8", "replace")
    ok = (done.returncode == 0
          and "Текущий код: {} реплик".format(CHECK_COUNT) in out
          and "половинный" in out)
    expect("gencmp: половинный режим замеряет текущий код", ok,
           out.strip()[:200])


def _compare(current: dict, past: dict) -> int:
    """Вызывает сверку gencmp на готовых итогах (импорт без запуска)."""
    # Импорт модуля напрямую, чтобы сверить логику на данных: полный
    # запуск проверками 2–4 не нужен — они проверяют саму сверку.
    sys.path.insert(0, str(ROOT / "tools"))
    import gencmp

    # Ловим печать сверки: честнее, чем возвращаемый код alone.
    import io
    from contextlib import redirect_stdout

    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = gencmp._compare(current, past)
    return code, buffer.getvalue()


def check_solved() -> None:
    """Решённая задача: старая упала, текущая отвечает — счёт честен."""
    current = {
        "реплики": ["сколько будет 2+2", "привет"],
        "ответы": ["4", "привет"],
        "реплик": 2, "сек": 1.0,
        "падения": [],
    }
    past = {
        "реплики": ["сколько будет 2+2", "привет"],
        "ответы": ["", "привет"],
        "реплик": 2, "сек": 3.0,
        # Падение старой на первой реплике: [семья, фраза, пояснение].
        "падения": [["крайность", "сколько будет 2+2", " ZeroDivision"]],
    }
    code, out = _compare(current, past)
    ok = (code == 0
          and "решена задача прошлой версии: «сколько будет 2+2»" in out
          and "решено текущей: 1" in out
          and "быстрее" in out)
    expect("gencmp: падение старой названо решённой задачей", ok, out[:200])


def check_regress() -> None:
    """Регресс ловится: текущая потеряла ответ — сверка красная."""
    current = {
        "реплики": ["привет"],
        "ответы": ["   "],
        "реплик": 1, "сек": 1.0,
        "падения": [],
    }
    past = {
        "реплики": ["привет"],
        "ответы": ["Привет!"],
        "реплик": 1, "сек": 1.0,
        "падения": [],
    }
    code, out = _compare(current, past)
    ok = code == 1 and "РЕГРЕСС: ответ потерян" in out
    expect("gencmp: потерянный ответ — сверка красная", ok, out[:200])


def check_phrases_must_match() -> None:
    """Разные реплики — сверка недоверительна (честный отказ)."""
    code, out = _compare(
        {"реплики": ["а"], "ответы": ["1"], "реплик": 1, "сек": 1.0,
         "падения": []},
        {"реплики": ["б"], "ответы": ["2"], "реплик": 1, "сек": 1.0,
         "падения": []})
    ok = code == 1 and "РЕПЛИКИ РАЗЛИЧАЮТСЯ" in out
    expect("gencmp: разные реплики — честный отказ сверки", ok, out[:200])


def check_child_same_seed() -> None:
    """Дочерний прогон рождает те же реплики, что фаззер тем же зерном."""
    sys.path.insert(0, str(ROOT / "tools"))
    from fuzz import phrases

    rng = random.Random(CHECK_SEED)
    expected = [phrase for _, phrase in phrases(rng, CHECK_COUNT)]
    # Дочерний режим пишет реплики в итог: сверяем дословно. Быстрый
    # счёт (меньше потолка) — секунды. Итог — во временной папке
    # проверки (data/ репозитория не существует в чистом клоне —
    # программа создаёт его сама при живом запуске).
    from gencmp import child_main

    import os
    import tempfile
    from pathlib import Path

    folder = Path(tempfile.mkdtemp(prefix="gencmp_chk_"))
    out = folder / "итог.json"
    saved = os.environ.get("AGI_DATA")
    try:
        os.environ["AGI_DATA"] = str(folder / "данные")
        child_main(out, CHECK_COUNT, CHECK_SEED)
        import json

        data = json.loads(out.read_text(encoding="utf-8"))
        ok = data["реплики"] == expected and data["реплик"] == CHECK_COUNT
        expect("gencmp: дочерний прогон — то же зерно, те же реплики",
               ok, "совпало {} из {}".format(
                   sum(1 for a, b in zip(data["реплики"], expected)
                       if a == b), len(expected)))
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 144 одной функцией (прецедент — этапы)."""
    check_half_mode()
    check_solved()
    check_regress()
    check_phrases_must_match()
    check_child_same_seed()
