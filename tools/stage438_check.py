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

1. ГЛАВНОЕ: контур жив — база читается, несёт версию программы
   и ЯРУС 1 (8 предметов, 11 задач — вклад этапа; итоги выше
   растут новыми ярусами и окно не роняют — правило 449);
   правила живут в docs/Экзамен ума.md и называют ту же версию базы;
2. сверка с базой ЗЕЛЁНАЯ (живой прогон python tools/exam.py
   --check: ни один предмет не упал ниже базы), время яруса
   меньше 30 с (требование 12 — средний ПК);
3. стены честности: НОВЫЙ МАТЕРИАЛ (слова-маркеры задач экзамена
   не встречаются в батареях этапов и в коде программы — экзамен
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

# Вклад этапа 438 — ЯРУС 1: 8 предметов, 11 задач (заморожен
# навсегда). Правило этапа 449 (tools/exam_facts.py): окно меряет
# вклад этапа, а НЕ глобальный снимок базы — зашитое «18 задач»
# сломал ярус 3, следующие ярусы ломали бы снова (замер сессии 243:
# семь красных окон).
TIER = "ярус 1"
SUBJECTS = 8
TASKS = 11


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
    import exam_facts

    tier_subjects = exam_facts.tier_subjects(TIER)
    expect("438-сцена1: ярус 1 в базе — все {} предметов "
           "(вклад этапа, рост новыми ярусами окно не роняет)".format(
               SUBJECTS),
           len(tier_subjects) == SUBJECTS,
           "ярус 1: {}/{}; в базе всего: {}".format(
               len(tier_subjects), SUBJECTS, len(results)))
    whole = run.get("whole", [0, 0])
    tier = exam_facts.tier_totals(TIER)
    expect("438-сцена1: ярус 1 несёт {} задач — вклад этапа, "
           "не глобальный снимок".format(TASKS),
           tier[1] == TASKS, "ярус 1: {}".format(tier))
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
    """3: стены честности — материал, изоляция, чистота кода ума."""
    import exam_facts

    # Правило этапа 449: зона стены — БАТАРЕИ этапов и код программы
    # (документированная цель стены), а не вся мастерская: пробы,
    # разведки и диагностики меряют программу своими словами, проба
    # фронта экзамена — преднамеренное взятие яруса (прецедент —
    # probe444 этапа 444, он мерил красную «форму» по замеру ДО кода).
    leaks = exam_facts.marker_leaks(MARKERS,
                                    skip=("stage438_check.py",))
    expect("438-сцена3: НОВЫЙ МАТЕРИАЛ — маркеры задач экзамена "
           "не встречаются в батареях этапов", not leaks,
           "утечки: {}".format(leaks[:4]))
    agi_leaks = exam_facts.agi_marker_leaks(MARKERS)
    expect("438-сцена3: КОД УМА ЧИСТ — маркеры экзамена не "
           "встречаются в исходниках программы (главный путь утечки)",
           not agi_leaks, "утечки: {}".format(agi_leaks[:4]))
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
