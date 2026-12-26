# -*- coding: utf-8 -*-
"""Проверки этапа 438 (экзамен ума — внешний контур меры развития).

СТРАТЕГИЧЕСКАЯ РАНА (акт критического анализа сессии 236 —
Наработки/AGI_сессия_236_изменённые_файлы/РАЗМЫШЛЕНИЯ.md): петля
разработки ЗАМКНУТА НА СЕБЯ. Успех этапа меряется ЕГО СОБСТВЕННЫМ
окном проверок («окно N — X/X» измеряет «сделано ли задуманное»,
а не «ум стал ли умнее»); «тихая зелёная ложь» этапа 375 (17
модулей падали невидимо) — свойство замкнутой петли, а не
случайность. Без внешней меры ложное направление развития не
может быть ОБНАРУЖЕНО: механизмы растут — разум, возможно, нет.

ЛЕЧЕНИЕ КОРНЯ — ЭКЗАМЕН (tools/exam.py): замороженный набор задач
на НОВОМ материале (не из батарей этапов), разложенный по ПРЕДМЕТАМ
ума, изолированный (каждая задача — новое ОЗУ-состояние) и
детерминированный (чистые сравнения). База tools/exam_baseline.json
записана на версии 0.424.0 (8/11: красные — аналогия, цепочка,
программирование — честная карта слепоты и материал фронтов).

Правила контура (docs/Экзамен ума.md): каждый этап обязан НЕ
РОНЯТЬ экзамен (сверка --check — красный предмет = красный этап),
рост предмета — повод перезаписать базу (--base) с записью
дельты в CHANGELOG; материал яруса заморожен (правка задач под
механизмы запрещена — наоборот, механизмы растят предметы).

Проверяется:

1. ГЛАВНОЕ: контур жив — база читается, несёт версию программы,
   8 предметов и 11 задач; правила живут в docs/Экзамен ума.md
   и называют ту же версию базы;
2. сверка с базой ЗЕЛЁНАЯ (живой прогон python tools/exam.py
   --check: ни один предмет не упал ниже базы), время яруса
   меньше 30 с (требование 12 — средний ПК);
3. стены честности: НОВЫЙ МАТЕРИАЛ (слова-маркеры задач экзамена
   не встречаются ни в одном модуле проверок этапов — экзамен
   нельзя «выучить» правкой под задачи) и ИЗОЛЯЦИЯ (задачи живут
   в ОЗУ-состояниях — AppState(ram=True) в _fresh_state, код
   экзамена не трогает папки данных);
4. регистрация и потолки: stages.py знает stage438_check,
   exam.py и stage438_check.py <= 500 строк (гигиена 268).

Запускается:  python tools/selfcheck.py --stages 438
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect  # noqa: E402

# Экзамен и его стены (мастерская, не часть программы).
EXAM = Path(__file__).resolve().parent / "exam.py"
BASELINE = Path(__file__).resolve().parent / "exam_baseline.json"
RULES = Path(__file__).resolve().parent.parent / "docs" / "Экзамен ума.md"

# Слова-маркеры задач яруса 1: не встречаются ни в одном модуле
# проверок этапов (замер: grep по tools/*.py чист) — экзамен нельзя
# выучить правкой под задачи.
MARKERS = ("глоф", "мыр", "фваякс")

# База экзамена: ярус 1 (8 предметов, 11 задач — этап 438) + ярус 2
# (3 предмета, 7 задач — этап 442): перегон за живым фактом (прецедент
# 424), смысл проверки жив — база несёт ОБА яруса и согласована.
SUBJECTS = 11
TASKS = 18


def check_contour_alive() -> None:
    """1: ГЛАВНОЕ — база и правила контура живы и согласованы."""
    raw = BASELINE.read_text(encoding="utf-8")
    base = json.loads(raw)
    version = base.get("version", "")
    run = base.get("run", {})
    results = run.get("results", {})
    expect("438-сцена1: база читается и несёт версию программы",
           bool(version) and version[0].isdigit(),
           "версия: {!r}".format(version))
    expect("438-сцена1: в базе {} предметов (оба яруса)".format(SUBJECTS),
           len(results) == SUBJECTS, "предметов: {}".format(len(results)))
    whole = run.get("whole", [0, 0])
    expect("438-сцена1: в базе {} задач (оба яруса)".format(TASKS),
           whole[1] == TASKS, "задач: {}".format(whole[1]))
    expect("438-сцена1: сумма предметов сходится с итогом базы",
           sum(one for one, _ in results.values()) == whole[0]
           and sum(two for _, two in results.values()) == whole[1],
           "итог: {}".format(whole))
    rules = RULES.read_text(encoding="utf-8")
    low = rules.lower()
    expect("438-сцена1: правила контура живут в docs/Экзамен ума.md",
           "экзамен ума" in low and "база" in low,
           "файл: {} байт".format(len(rules)))
    expect("438-сцена1: правила называют версию базы ({})".format(version),
           version in rules, "версия в правилах не найдена")


def check_run_against_base() -> None:
    """2: живой прогон экзамена — сверка с базой ЗЕЛЁНАЯ."""
    started = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, str(EXAM), "--check"],
        capture_output=True, text=True, timeout=120)
    spent = time.perf_counter() - started
    out = proc.stdout or ""
    expect("438-сцена2: экзамен проходит (код возврата 0)",
           proc.returncode == 0,
           "код {}, хвост: {}".format(proc.returncode, out[-120:]))
    expect("438-сцена2: сверка с базой ЗЕЛЁНАЯ "
           "(ни один предмет не упал)", "ЗЕЛЁНЫЙ" in out,
           out[-200:])
    expect("438-сцена2: время яруса меньше 30 с (средний ПК)",
           spent < 30.0, "{:.1f} с".format(spent))


def check_honesty_walls() -> None:
    """3: стены честности — новый материал и изоляция."""
    tools = Path(__file__).resolve().parent
    leaks = []
    for path in tools.glob("*.py"):
        if path.name in ("exam.py", "exam_tier2.py",
                         "stage438_check.py", "stage442_check.py"):
            continue
        text = path.read_text(encoding="utf-8")
        for marker in MARKERS:
            if marker in text:
                leaks.append("{}: {}".format(path.name, marker))
    expect("438-сцена3: НОВЫЙ МАТЕРИАЛ — маркеры задач экзамена "
           "не встречаются в проверках этапов", not leaks,
           "утечки: {}".format(leaks[:4]))
    import exam

    fresh = exam._fresh_state()
    expect("438-сцена3: ИЗОЛЯЦИЯ — сцены экзамена живут в ОЗУ "
           "(файлы данных не тронуты)",
           getattr(fresh.memory, "_path", "нет") is None,
           "memory._path: {}".format(getattr(fresh.memory, "_path", "?")))


def check_registration_limits() -> None:
    """4: регистрация в stages.py и потолки строк."""
    tools = Path(__file__).resolve().parent
    stages = (tools / "stages.py").read_text(encoding="utf-8")
    expect("438-сцена4: stages.py знает stage438_check",
           "stage438_check" in stages, "строки в stages.py нет")
    for name in ("exam.py", "stage438_check.py"):
        lines = len((tools / name).read_text(encoding="utf-8").splitlines())
        expect("438-сцена4: {} <= 500 строк".format(name),
               lines <= 500, "{} строк".format(lines))


def run_all() -> None:
    """Все сцены этапа (формат stage437_check)."""
    check_contour_alive()
    check_run_against_base()
    check_honesty_walls()
    check_registration_limits()
    import checklib

    print("Итог этапа 438: {}/{} пройдено".format(
        len(checklib.PASS), len(checklib.PASS) + len(checklib.FAIL)))


if __name__ == "__main__":
    run_all()
