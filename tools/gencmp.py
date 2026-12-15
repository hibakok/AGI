# -*- coding: utf-8 -*-
"""Генерационная сверка: прошлый или будущий код на одном зерне (этап 144, R20 — шаг 2).

Это инструмент мастерской ИИ (папка tools/), не часть программы.
Ступень R20 «Рекурсивное самоулучшение» (docs/Лестница AGI.md, этаж 7
«Сингулярность») требует измеримую прокси: «задачи, нерешаемые прошлой
версией, решаются текущей без участия человека». Прецедент такой сверки
уже есть — этапы 136–138 и 143 доказывали ускорение замерами «до/после»
на одном и том же стрессе (одно зерно, тот же счёт реплик). Этот модуль
делает приём ПРЯМЫМ: одна команда запускает одно и то же зерно стресса
в двух копиях кода — текущей (репозиторий, где стоит инструмент)
и прошлой (zip-архив GitHub — то, что было до правок) — и честно
сверяет результат.

Честные пределы (по методике, без выдумки):

- сверка меряет, ЧТО решается и СКОЛЬКО это стоит: список реплик,
  все ответы (поведение) и общее время каждой стороны;
- «прошлая версия» обязана быть настоящим кодом: архив распакован,
  код импортирован из распакованной папки (sys.path), никакой
  «симуляции старого кода»;
- генерационность по-настоящему требует, чтобы стороны работали
  в РАЗНЫХ процессах (замер не отравлен кэшем и импортами другой
  стороны): gencmp запускает каждую сторону отдельным Python-процессом
  (Popen) с общим зерном и общим числом реплик;
- детерминизм фаззера (одно зерно — одинаковые реплики) — основа
  честности: сверять можно только реплики, рождённые одинаковым
  зерном; реплики обеих сторон обязаны совпасть дословно (это
  проверяется, иначе сверка честно красная);
- если в сравнении нет прошвой стороны — инструмент честно
  работает в половинном режиме: текущий код всё равно замеряется
  и печатает свои реплики/время (числа попадают в отчёт этапа),
  а сверка поколений ждёт архив;
- никакого «сравнения скоростей в одном процессе»: время — только
  отдельными процессами, каждый на своём коде.

Протокол обмена между процессами — простые текстовые файлы JSON
во временной папке (реплики, ответы, время, падения): родительский
процесс читает их и сверяет. Формат файла стороны:

    {"зерно": 144, "реплик": N, "сек": 12.34,
     "реплики": [...], "ответы": [...],
     "падения": [["семья", "фраза", "пояснение"], ...]}

Запуск из корня репозитория:

  python tools/gencmp.py                       — только текущий код
  python tools/gencmp.py --past agi.zip        — сверка с прошлым
  python tools/gencmp.py --seed 144 --count 600

Выходной код 0 — сверка прошла (и сравнение, если было), 1 —
падение или расхождение реплик.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Optional, Tuple

# Корень репозитория (папка, где стоит tools/).
ROOT = Path(__file__).resolve().parent.parent

# Рабочий прогон по умолчанию: тот же масштаб, что доказательства
# этапов 136–143 (стресс 600 реплик — минуты, не десятки минут;
# полный порог CI остаётся у фаззинга --full).
DEFAULT_COUNT = 600

# Зерно по умолчанию — номер этапа (прецедент фаззера).
DEFAULT_SEED = 144

# Пояснение стороны для отчёта: текущий код — репозиторий.
CURRENT = "текущий код"


def child_main(out_path: Path, count: int, seed: int) -> int:
    """Дочерний режим (запускается родителем через Popen).

    Гоняет count реплик тем же живым путём, что и фаззинг
    (fuzz.phrases + checklib.repl_turn на AppState(ram=True)), пишет
    итог в out_path. Все реплики и ответы пишутся целиком — родитель
    сверит дословно. Падение не поднимает исключение наружу: честно
    пишется в итог, выходной код 1. Число реплик и зерно передаются
    переменными окружения GENCMP_COUNT/GENCMP_SEED. ЭТАП 283 (честность
    сверки, проба tools/probe283_before.py): agi импортируется из
    СВОЕЙ папки (cwd — корень прошлей версии или текущий репозиторий)
    ДО checklib — прежде checklib первым делом ставил корень ТЕКУЩЕГО
    репозитория в начало sys.path, и «прошлая версия» молча
    подменялась текущей; мастерская (checklib, fuzz) остаётся
    текущей: генератор реплик один на обе стороны.
    """
    import random

    # ЭТАП 283 (честность сверки; живая проба ДО кода — tools/
    # probe283_before.py, заморожена той же сессией): СВОЯ папка
    # кода — в пути ДО импорта agi. Прежде первым импортировался
    # checklib, а он вставляет корень ТЕКУЩЕГО репозитория в начало
    # sys.path (tools/checklib.py, гигиена этапа 9); cwd в путь
    # не входит вовсе (скрипт запускается из tools/) — и «прошлая
    # версия» НЕ импортировалась никогда: import agi всегда находил
    # текущий пакет, сверка молча сравнивала код сам с собой (маркер
    # импорта не появился, ответы сторон дословно равны — замер
    # пробы). Теперь agi импортируется ПЕРВЫМ из СВОЕЙ папки
    # (os.getcwd() — её назначил родитель: корень прошлей версии
    # или текущий репозиторий) и кэшируется в sys.modules — все
    # подмодули (agi.console.repl и далее) идут из того же пакета.
    # Вставка — НА ВТОРУЮ позицию: папка скрипта (tools/ текущего
    # кода) остаётся ПЕРВОЙ для checklib и fuzz — реплики рождает
    # один генератор на обе стороны, путь живой реплики один
    # (сверяются программы, а не мастерские).
    sys.path.insert(1, os.getcwd())
    from agi.core.state import AppState

    from checklib import isolated_data_dir, repl_turn

    # Реплики рождает тот же генератор, что живёт в фаззинге:
    # одно зерно — одинаковые реплики у обеих сторон.
    from fuzz import phrases

    result = {
        "зерно": seed, "реплик": 0, "сек": 0.0,
        "реплики": [], "ответы": [], "падения": [],
    }
    folder = isolated_data_dir()
    saved = os.environ.get("AGI_DATA")
    state = AppState(ram=True)
    rng = random.Random(seed)
    start = time.monotonic()
    try:
        for family, phrase in phrases(rng, count):
            try:
                reply = repl_turn(phrase, state)
            except Exception:  # noqa: BLE001 — как фаззинг, ловит всё
                import traceback

                result["падения"].append(
                    [family, phrase, traceback.format_exc(limit=6)])
                break
            if not isinstance(reply, str) or not reply.strip():
                result["падения"].append(
                    [family, phrase, "ответ не строка с текстом"])
                break
            result["реплики"].append(phrase)
            result["ответы"].append(reply)
            result["реплик"] += 1
        result["сек"] = round(time.monotonic() - start, 3)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)
    out_path.write_text(
        json.dumps(result, ensure_ascii=False), encoding="utf-8")
    return 0 if not result["падения"] else 1


def _run_side(label: str, code_dir: Optional[Path],
              count: int, seed: int) -> dict:
    """Прогоняет одну сторону отдельным процессом и возвращает итог.

    code_dir=None — текущий код (запуск из репозитория, sys.path
    уже указывает туда: родитель запускает из корня). Иначе — папка
    прошлой версии: процесс получает cwd=code_dir, и его sys.path
    начинается с той папки. Число реплик и зерно идут переменными
    окружения, итог пишется файлом JSON во временную папку.
    """
    folder = Path(tempfile.mkdtemp(prefix="gencmp_"))
    out = folder / "итог.json"
    script = Path(__file__).resolve()
    command = [sys.executable, str(script), "--child", str(out)]
    env = dict(os.environ)
    env["GENCMP_COUNT"] = str(count)
    env["GENCMP_SEED"] = str(seed)
    cwd = str(code_dir) if code_dir else str(ROOT)
    done = subprocess.run(
        command, cwd=cwd, env=env, capture_output=True, timeout=None)
    if done.returncode != 0 or not out.exists():
        detail = done.stderr.decode("utf-8", "replace").strip()
        print("[gencmp] {} — запуск не удался (код {}):\n{}".format(
            label, done.returncode, detail[:2000]))
        shutil.rmtree(folder, ignore_errors=True)
        return {"падения": [["запуск", label, detail[:500]]]}
    data = json.loads(out.read_text(encoding="utf-8"))
    shutil.rmtree(folder, ignore_errors=True)
    return data


def _unpack_past(archive: Path) -> Path:
    """Распаковывает zip-архив GitHub прошлой версии в свою папку.

    Архивы GitHub кладут код в корень, а GitHub-архивы — в папку
    «<имя>-<ветка>/»: обе формы честно поддержаны, берётся первая
    папка с agi/ внутри. Возвращает путь к корню распакованного кода
    (папка живёт до конца процесса — Popen работает из неё).
    """
    folder = Path(tempfile.mkdtemp(prefix="gencmp_past_"))
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(folder)
    # GitHub-архив: одна корневая папка <имя>-<ветка>/ с кодом внутри.
    for one in folder.iterdir():
        if one.is_dir() and (one / "agi").exists():
            return one
    if (folder / "agi").exists():
        return folder
    raise SystemExit(
        "gencmp: в архиве {} нет папки agi/ — это не архив репозитория".format(
            archive))


def _compare(current: dict, past: dict) -> int:
    """Сверяет две стороны: реплики, ответы, время. Возвращает код.

    Реплики обязаны совпасть дословно (иначе зёрна разные — сверка
    недоверительна). Затем честно считаются: задачи, на которые старая
    падала или молчала, а текущая отвечает (решённые — прямой тест
    прокси R20); ответы, потерянные текущей (регресс — красная);
    время обеих сторон. Ответ «поменял текст» — не событие сверки:
    текст ответа меняется с поведением, сверка зовётся ПОСЛЕ правки.
    """
    if past.get("реплики") != current.get("реплики"):
        print("[gencmp] РЕПЛИКИ РАЗЛИЧАЮТСЯ — зёрна не совпадают, "
              "сверка недоверительна ({} против {})".format(
                  len(past.get("реплики", [])),
                  len(current.get("реплики", []))))
        return 1
    fallen = {row[1] for row in past.get("падения", []) if len(row) > 1}
    solved = []
    regress = []
    for index, phrase in enumerate(past.get("реплики", [])):
        was = past["ответы"][index]
        now = current["ответы"][index]
        if phrase in fallen:
            solved.append(phrase)  # старая падала — текущая отвечает
        elif was.strip() and not now.strip():
            regress.append((phrase, "ответ потерян"))
    print("[gencmp] Реплики совпали: {} из {}".format(
        len(past.get("реплики", [])), past.get("реплик", 0)))
    for phrase in solved[:5]:
        print("  решена задача прошлой версии: «{}»".format(phrase[:80]))
    if solved:
        print("Задач, нерешаемых прошлой версией, решено текущей: {}".format(
            len(solved)))
    for phrase, why in regress[:5]:
        print("  РЕГРЕСС: {} — «{}»".format(why, phrase[:80]))
    if regress:
        print("Потерянных ответов: {} — сверка красная".format(len(regress)))
        return 1
    sec_past = past.get("сек", 0.0)
    sec_now = current.get("сек", 0.0)
    if sec_past and sec_now:
        verdict = "быстрее" if sec_now < sec_past else (
            "медленнее" if sec_now > sec_past else "то же время")
        print("Время: прошлая {:.2f} с, текущая {:.2f} с — {}".format(
            sec_past, sec_now, verdict))
        if sec_now > sec_past * 2:
            print("РЕГРЕСС времени (×2) — сверка красная")
            return 1
    return 0


def main(argv: Optional[list] = None) -> int:
    """Точка входа: текущий код всегда, прошлый — с --past."""
    # Дочерний режим разбирается ДО argparse: у него свои аргументы
    # (--child <путь итога>), родитель зовёт его Popen'ом.
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) >= 2 and argv[0] == "--child":
        return child_main(
            Path(argv[1]),
            int(os.environ.get("GENCMP_COUNT", str(DEFAULT_COUNT))),
            int(os.environ.get("GENCMP_SEED", str(DEFAULT_SEED))))
    parser = argparse.ArgumentParser(
        description="Генерационная сверка: прошлый код на том же зерне")
    parser.add_argument("--past", type=str, default="",
                        help="zip-архив прошлой версии (GitHub: Code → "
                             "Download ZIP)")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED,
                        help="зерно генератора (по умолчанию {})".format(
                            DEFAULT_SEED))
    parser.add_argument("--count", type=int, default=DEFAULT_COUNT,
                        help="число реплик (по умолчанию {})".format(
                            DEFAULT_COUNT))
    args = parser.parse_args(argv)
    print("[gencmp] Текущий код: {} реплик, зерно {}".format(
        args.count, args.seed))
    current = _run_side(CURRENT, None, args.count, args.seed)
    if current.get("падения"):
        print("[gencmp] Текущий код упал: {!r}".format(current["падения"][0]))
        return 1
    print("[gencmp] Текущий код: {} реплик, {:.2f} с".format(
        current.get("реплик", 0), current.get("сек", 0.0)))
    if not args.past:
        print("[gencmp] Прошлая версия не задана (--past agi.zip) — "
              "половинный режим: текущий код замерен и записан.")
        return 0
    past_dir = _unpack_past(Path(args.past))
    print("[gencmp] Прошлая версия: {}".format(past_dir))
    past = _run_side("прошлый код", past_dir, args.count, args.seed)
    if past.get("падения"):
        print("[gencmp] Прошлый код упал: {!r}".format(past["падения"][0]))
    return _compare(current, past)


if __name__ == "__main__":
    sys.exit(main())
