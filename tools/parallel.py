# -*- coding: utf-8 -*-
"""Параллельный прогон модулей этапов (сессия 218, лечение долгих тестов).

Это инструмент мастерской ИИ (папка tools/), не часть программы.

ПРИЧИНА РОЖДЕНИЯ (история болезни): полный ярус рос с каждым этапом —
370+ модулей проверок шли ОДНИМ процессом ПО ОДНОМУ (замер сессии:
~10 минут последовательного прогона, и каждый новый этап делал его
длиннее). Экспресс лечили этапом 352 (его набор не растёт), полный
оставался последовательным — растущая боль каждого CI-запуска.

ЛЕКАРСТВО — КОРНЕВОЕ, НЕ СИМПТОМ: модули этапов НЕЗАВИСИМЫ по своей
природе (страховка этапа 235: порядок модулей не влияет на исход —
перед каждым AGI_DATA восстанавливается на общую папку), значит их
можно гонять ПАРАЛЛЕЛЬНО — по процессу на ядро. Изоляция при этом
становится СТРОЖЕ прежней: каждый модуль получает свою СВЕЖУЮ
временную папку данных (общей папки между модулями больше нет вовсе
— чужие хвосты невозможны по построению).

Честность сохранена побитово:

- каждый модуль открывается своей run_all() — те же проверки, тот
  же путь, что у последовательного прогона (окно контроля --stages
  и --jobs 1 гоняют прежним последовательным кодом stages.py);
- счётчики PASS/FAIL воркер честно возвращает родителю — итог
  «N/M пройдено» видит ВСЕ проверки ВСЕХ модулей (урок этапа 375
  о разорванном счётчике: воркеры отчитываются, родитель сводит);
- вывод УПАВШЕГО модуля печатается целиком — красные строки видны
  в логе CI так же, как при последовательном прогоне; зелёные
  модули печатаются одной строкой «время + счёт» — время каждого
  модуля видно сразу (рост больше не бывает тихим);
- упавший модуль не глушит остальных: остальные модули отрабатывают,
  падение печатается и роняет итог (последовательный прогон терял
  остальные модули при первом же падении — меньше информации);
- ПОТОЛОК ВРЕМЕНИ FULL_DEADLINE: зависший модуль не вешает CI
  навечно — по истечении потолка пул останавливается, итог честно
  называет незавершившиеся модули и падает (страховка R19:
  самомодификация структуры не имеет права тихо зависать).

Кирпичики (по методике: вход, выход, функция):

- run_parallel(names, jobs) -> bool: правда ли всё зелёное; прогон
  модулей пулом процессов, свод счётчиков, итог с самыми медленными
  (сессия 282: имя вида «модуль:функция» гоняет ОДНУ проверку — так
  экспресс гоняет свои сквозные проверки параллельно);
- _worker(name) -> dict: один модуль в СВОЁМ процессе — свежая
  папка AGI_DATA, захват вывода, время, счётчики, падение;
- auto_jobs() -> int: сколько процессов по умолчанию (число ядер,
  потолок 8 — больше процессов, чем ядер, лишь делит память).
"""
from __future__ import annotations

import contextlib
import io
import multiprocessing
import os
import tempfile
import time
import traceback
from typing import Dict, List

# Потолок полного яруса (секунды): честная страховка от зависаний.
# Последовательный базлайн сессии 218 — ~10 минут; параллельный на
# 4 ядрах CI — ~3 минуты. 20 минут — запас вчетверо: если потолок
# пробит, это не «медленный денёк», а зависший модуль (имена будут
# названы). Потолок честно виден в итоговой строке.
FULL_DEADLINE = 1200.0

# Сколько медленнее прочих печатать в итоге (самые тяжёлые модули —
# первые кандидаты на лечение; рост времени перестаёт быть тихим).
TOP_SLOWEST = 5


def auto_jobs() -> int:
    """Сколько процессов по умолчанию: ядра, но не больше 8."""
    try:
        cores = multiprocessing.cpu_count() or 1
    except NotImplementedError:  # редкие платформы без счётчика ядер
        cores = 1
    return max(1, min(cores, 8))


def _worker(name: str) -> Dict:
    """Прогоняет один модуль этапа в СВОЁМ процессе и отчитывается.

    Возвращает словарь: name (имя модуля), passed (сколько зелёных),
    failed (список имён упавших проверок), output (захваченный вывод),
    seconds (время), error (текст падения модуля или None). Свежая
    временная папка AGI_DATA создаётся на модуль и убирается после —
    общих папок между модулями нет (изоляция строже прежней).
    """
    import shutil

    from checklib import FAIL, PASS  # счётчик ЭТОГО процесса

    saved_data = os.environ.get("AGI_DATA")
    saved_parallel = os.environ.get("AGI_PARALLEL_JOBS")
    folder = tempfile.mkdtemp(prefix="agi_parallel_")
    started = time.monotonic()
    # ЧЕСТНОСТЬ ТАЙМИНГОВ (сессия 222): реплика «поиграй» стоит
    # ~480 мс на холостом ядре и ~1280 мс, когда четыре воркера
    # делят процессор; тайминговые проверки модуля читают
    # AGI_PARALLEL_JOBS и расширяют лимит на свою долю ядра —
    # абсолютный лимит держит одиночный прогон (--jobs 1 / CI
    # без параллельности не ставит переменную вовсе).
    os.environ["AGI_PARALLEL_JOBS"] = str(
        getattr(_worker, "jobs_hint", 0) or 0)
    passed_before = len(PASS)
    failed_before = len(FAIL)
    output = io.StringIO()
    error = None
    try:
        os.environ["AGI_DATA"] = folder
        with contextlib.redirect_stdout(output), \
                contextlib.redirect_stderr(output):
            import importlib

            module, _, attr = name.partition(":")   # «модуль» — run_all(); «модуль:функция» — одна проверка
            loaded = importlib.import_module(module)
            (getattr(loaded, attr) if attr else loaded.run_all)()
    except BaseException:  # падение модуля — тоже результат (отчёт)
        error = traceback.format_exc(limit=8)
    finally:
        if saved_data is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved_data
        if saved_parallel is None:
            os.environ.pop("AGI_PARALLEL_JOBS", None)
        else:
            os.environ["AGI_PARALLEL_JOBS"] = saved_parallel
        shutil.rmtree(folder, ignore_errors=True)
    return {
        "name": name,
        "passed": len(PASS) - passed_before,
        "failed": list(FAIL[failed_before:]),
        "output": output.getvalue(),
        "seconds": time.monotonic() - started,
        "error": error,
    }


def _print_result(one: Dict) -> None:
    """Печатает строку итога модуля; упавшему — весь его вывод.

    Зелёный модуль — одна строка «время + счёт» (логи CI не тонут в
    тысячах [ OK ]); упавший — весь захваченный вывод, чтобы красные
    строки были видны ровно как при последовательном прогоне.
    """
    if one["error"] is None and not one["failed"]:
        print("[{:6.1f} с] {}: {} проверок — зелёные".format(
            one["seconds"], one["name"], one["passed"]))
        return
    print("[{:6.1f} с] {}: КРАСНЫЙ ({})".format(
        one["seconds"], one["name"],
        "модуль упал" if one["error"] else
        "{} проверок упало".format(len(one["failed"]))))
    if one["error"]:
        print(one["error"].rstrip())
    if one["output"].strip():
        print(one["output"].rstrip())
    if one["failed"]:
        print("[FAIL] " + "; [FAIL] ".join(one["failed"]))


def _stuck_stub(name: str) -> Dict:
    """Итог-заглушка для модуля, не завершившегося за потолок."""
    return {
        "name": name,
        "passed": 0,
        "failed": ["модуль {} не завершился за потолок {} с "
                   "(завис?)".format(name, int(FULL_DEADLINE))],
        "output": "",
        "seconds": FULL_DEADLINE,
        "error": None,
    }


def _aggregate(checklib, results: List[Dict]) -> None:
    """Сводит счётчики воркеров в счёт мастера (урок этапа 375).

    Имена зелёных проверок воркера известны только его процессу;
    для сводного итога честно достаточно счёта — итоговая строка
    «N/M пройдено» и список упавших имён остаются правдой, а
    каждая упавшая проверка и каждое падение модуля попадают
    в общий FAIL поимённо.
    """
    for one in results:
        checklib.PASS.extend(
            "{}: зелёная #{}".format(one["name"], index)
            for index in range(one["passed"]))
        checklib.FAIL.extend(one["failed"])
        if one["error"] is not None:
            checklib.FAIL.append("модуль {} упал".format(one["name"]))


def run_parallel(names: List[str], jobs: int) -> bool:
    """Прогоняет модули пулом процессов; True — всё зелёное.

    Печатает строку на модуль по мере готовности и самых медленных
    в конце. Потолок FULL_DEADLINE честен к ожиданию: и приём
    результата ждёт не дольше остатка потолка — зависший модуль
    не блокирует цикл навечно.
    """
    import checklib

    if not names:
        return True
    started = time.monotonic()
    results: List[Dict] = []
    # spawn-контекст честен на всех платформах (Windows в том числе):
    # воркер — обычная функция модуля, данные результата — словарь.
    ctx = multiprocessing.get_context("spawn")
    _worker.jobs_hint = max(1, min(jobs, len(names)))
    with ctx.Pool(processes=min(jobs, len(names))) as pool:
        incoming = pool.imap_unordered(_worker, names)
        pending = set(names)
        stuck = False
        while pending and not stuck:
            left = FULL_DEADLINE - (time.monotonic() - started)
            if left <= 0:
                stuck = True
                break
            try:
                one = incoming.next(timeout=left)
            except StopIteration:
                break
            except multiprocessing.TimeoutError:
                stuck = True
                break
            pending.discard(one["name"])
            results.append(one)
            _print_result(one)
        if stuck:
            # Имена незавершившихся — честный итог, пул останавливаем.
            pool.terminate()
            for name in sorted(pending):
                stub = _stuck_stub(name)
                results.append(stub)
                _print_result(stub)
    # СЕССИЯ 304 (план, уровень 5): модули, создающие ПУЛЫ процессов (attnpool, towerpool), не
    # могут работать внутри демонов Pool — «daemonic processes are not allowed to have
    # children»: в окне контроля и полном ярусе они «падали», хотя напрямую зелёные. Такой
    # модуль повторяется в ГЛАВНОМ процессе (тайминговых обещаний у повтора нет).
    for index, one in enumerate(results):
        if one.get("error") and "daemonic processes" in one["error"]:
            again = _worker(one["name"])
            again["seconds"] += one.get("seconds", 0.0)
            print("[повтор в главном процессе: модуль рождает работников] " + one["name"])
            results[index] = again
            _print_result(again)
    _aggregate(checklib, results)
    spent = time.monotonic() - started
    slowest = sorted(results, key=lambda one: one["seconds"],
                     reverse=True)[:TOP_SLOWEST]
    print("Параллельно: {} модулей на {} процессах за {:.1f} с "
          "(потолок {} с). Самые медленные: {}.".format(
              len(names), jobs, spent, int(FULL_DEADLINE),
              "; ".join("{} — {:.1f} с".format(one["name"], one["seconds"])
                        for one in slowest)))
    return all(one["error"] is None and not one["failed"]
               for one in results)


if __name__ == "__main__":
    import sys

    from stages import STAGE_MODULES

    sys.exit(0 if run_parallel(list(STAGE_MODULES), auto_jobs()) else 1)
