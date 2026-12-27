# -*- coding: utf-8 -*-
"""Проверки этапа 442 (ярус 2 экзамена ума — восприятие, миры, рассуждение).

КОРНЕВАЯ ЛОГИКА ЭТАПА (акт критического анализа, сессия 239 —
Наработки/СЕССИЯ_239/РАЗМЫШЛЕНИЯ_АКТ1.md): внешний контур меры
насыщен — ярус 1 взят целиком (11/11, база 0.428.0), красных
предметов нет, и петля разработки СНОВА осталась без внешней
обратной связи — та же корневая рана этапа 438 («тихая зелёная
ложь»), только на новом уровне: развитие без внешней меры = выбор
фронта по инерции. Лечение — ЯРУС 2: новые предметы (восприятие,
миры, рассуждение), состав выбран ЖИВЫМИ ЗАМЕРАМИ ДО кода (акт 4:
расположение света различимо честно, форма слепа — круг против
ромба 0.15 «одна форма», файл опыта учит, цепочка из 3 звеньев
жива, обратный вопрос называет встречный факт). Задача «форма»
ЧЕСТНО КРАСНАЯ — это карта слепоты, а не рана экзамена: Forever-
зелёных задач экзамен не содержит (урок 441 — задача обязана
быть проходимой будущими механизмами, круг против ромба проходим
формой — признаки растут этапами).

Проверяется:

1. ГЛАВНОЕ: ярус 2 жив — 7 задач, 3 предмета; база несёт оба
   яруса (11 + 7 задач), правила контура дописаны ярусом 2;
2. сверка с базой ЗЕЛЁНАЯ (живой прогон exam.py --check, время
   обоих ярусов меньше 30 с);
3. стены честности яруса 2: НОВЫЙ МАТЕРИАЛ (маркеры яруса 2
   не встречаются в проверках этапов), ИЗОЛЯЦИЯ (каждая задача —
   своя временная папка опыта, после прогона убирается, AGI_DATA
   возвращается; сцены картинок живут в ОЗУ-альбоме),
   ДЕТЕРМИНИРОВАННОСТЬ (два прогона яруса 2 дают один итог);
4. регистрация и потолки: stages.py знает stage442_check,
   exam.py и stage442_check.py <= 650 строк (гигиена).

Запускается:  python tools/selfcheck.py --stages 442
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

EXAM = Path(__file__).resolve().parent / "exam.py"
BASELINE = Path(__file__).resolve().parent / "exam_baseline.json"
RULES = Path(__file__).resolve().parent.parent / "docs" / "Экзамен ума.md"

# Слова-маркеры задач яруса 2 (grep по tools/*.py кроме exam.py и
# этого окна — ноль вхождений; сцена 3 проверяет кодом).
MARKERS_T2 = ("пендела", "lenta_novaya", "pyatno_novoe", "krug_novyi",
              "снули", "вельд", "дарв", "шарада")

# Вклад этапа 442 — ЯРУС 2: 3 предмета, 7 задач (заморожен навсегда).
# Правило этапа 449 (tools/exam_facts.py): итог базы растёт новыми
# ярусами — окно проверяет свой ярус и порог «не ниже», а НЕ
# глобальный снимок (зашитое «18 задач» сломал ярус 3).
SUBJECTS_T2 = 3
TASKS_T2 = 7
FLOOR_WHOLE = 18


def check_tier2_alive() -> None:
    """1: ГЛАВНОЕ — ярус 2 в базе и правилах, состав замерен."""
    base = json.loads(BASELINE.read_text(encoding="utf-8"))
    version = base.get("version", "")
    run = base.get("run", {})
    results = run.get("results", {})
    expect("442-сцена1: база читается и несёт версию программы",
           bool(version) and version[0].isdigit(),
           "версия: {!r}".format(version))
    tier2 = [name for name in results if name in
             ("восприятие", "миры", "рассуждение")]
    expect("442-сцена1: в базе все 3 предмета яруса 2 "
           "(восприятие/миры/рассуждение)",
           len(tier2) == SUBJECTS_T2,
           "найдено: {}".format(tier2))
    tier2_tasks = sum(results[name][1] for name in tier2)
    expect("442-сцена1: у предметов яруса 2 ровно {} задач".format(TASKS_T2),
           tier2_tasks == TASKS_T2,
           "задач: {}".format(tier2_tasks))
    whole = run.get("whole", [0, 0])
    expect("442-сцена1: итог базы — не меньше {} задач (оба яруса "
           "на месте; рост новыми ярусами окно не роняет)".format(
               FLOOR_WHOLE),
           len(whole) == 2 and whole[1] >= FLOOR_WHOLE,
           "итог: {}".format(whole))
    rules = RULES.read_text(encoding="utf-8")
    expect("442-сцена1: правила контура описывают ярус 2 "
           "(docs/Экзамен ума.md)", "ярус 2" in rules.lower(),
           "секция яруса 2 не найдена")


def check_run_against_base() -> None:
    """2: живой прогон обоих ярусов — сверка ЗЕЛЁНАЯ, секунды."""
    started = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, str(EXAM), "--check"],
        capture_output=True, text=True, timeout=120)
    spent = time.perf_counter() - started
    out = proc.stdout or ""
    expect("442-сцена2: экзамен проходит (код возврата 0)",
           proc.returncode == 0,
           "код {}, хвост: {}".format(proc.returncode, out[-120:]))
    expect("442-сцена2: сверка с базой ЗЕЛЁНАЯ "
           "(ни один предмет не упал)", "ЗЕЛЁНЫЙ" in out,
           out[-200:])
    expect("442-сцена2: оба яруса быстрее 30 с (средний ПК)",
           spent < 30.0, "{:.1f} с".format(spent))
    # Правило этапа 449: «6/7 с красной формой» — факт эпохи 442
    # (форму взял следующий этап 444). Постоянный факт: ни один
    # предмет не упал (сверка зелёная — упавших предметов нет).
    expect("442-сцена2: ни один предмет не упал (упавших в выводе нет)",
           "[FAIL]" not in out, "хвост: {}".format(out[-300:]))


def check_honesty_walls() -> None:
    """3: стены честности яруса 2 — материал, изоляция, повторимость."""
    import exam_facts

    # Правило этапа 449: зона стены — БАТАРЕИ этапов и код программы
    # (документированная цель стены), а не вся мастерская: пробы,
    # разведки и диагностики мерят программу своими словами (проба
    # фронта экзамена — преднамеренное взятие яруса, прецедент 444).
    leaks = exam_facts.marker_leaks(MARKERS_T2,
                                    skip=("stage442_check.py",))
    expect("442-сцена3: НОВЫЙ МАТЕРИАЛ — маркеры яруса 2 не "
           "встречаются в батареях этапов", not leaks,
           "утечки: {}".format(leaks[:4]))
    agi_leaks = exam_facts.agi_marker_leaks(MARKERS_T2)
    expect("442-сцена3: КОД УМА ЧИСТ — маркеры яруса 2 не встречаются "
           "в исходниках программы", not agi_leaks,
           "утечки: {}".format(agi_leaks[:4]))
    import os

    saved = os.environ.get("AGI_DATA")
    try:
        import exam

        exam.run_tier2()
        left = [p for p in Path(tempfile_dir()).glob("exam_tier2_*")]
        expect("442-сцена3: ИЗОЛЯЦИЯ — временные папки опыта убраны "
               "после каждой задачи", not left,
               "остались: {}".format([p.name for p in left[:3]]))
        first = exam.run_tier2()["whole"]
        second = exam.run_tier2()["whole"]
        expect("442-сцена3: ДЕТЕРМИНИРОВАННОСТЬ — два прогона яруса 2 "
               "дают один итог", first == second,
               "{} против {}".format(first, second))
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved


def tempfile_dir() -> str:
    """Папка временных файлов ОС (ищем остатки exam_tier2_*)."""
    import tempfile

    return tempfile.gettempdir()


def check_registration_limits() -> None:
    """4: регистрация в stages.py и потолки строк."""
    tools = Path(__file__).resolve().parent
    stages = (tools / "stages.py").read_text(encoding="utf-8")
    expect("442-сцена4: stages.py знает stage442_check",
           "stage442_check" in stages, "строки в stages.py нет")
    for name in ("exam.py", "exam_tier2.py", "stage442_check.py"):
        lines = len((tools / name).read_text(encoding="utf-8").splitlines())
        expect("442-сцена4: {} <= 500 строк".format(name),
               lines <= 500, "{} строк".format(lines))


def run_all() -> None:
    """Все сцены этапа (формат stage438_check)."""
    check_tier2_alive()
    check_run_against_base()
    check_honesty_walls()
    check_registration_limits()
    import checklib

    print("Итог этапа 442: {}/{} пройдено".format(
        len(checklib.PASS), len(checklib.PASS) + len(checklib.FAIL)))


if __name__ == "__main__":
    run_all()
