#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Три яруса проверок — машина запуска (этап 352, трёхъярусная система).

Это инструмент мастерской ИИ (папка tools/), не часть программы.
Вынесено из tools/selfcheck.py гигиеной потолка 500 строк (прецедент —
stages.py): ярусы прогона и точка входа main() живут здесь, кирпичики
модульных проверок — в selfcheck.py, сквозные — в e2e.py, проверки
этапов — в stage<N>_check.py (список STAGE_MODULES — stages.py).

ПРАВИЛО ЭТАПА 352 (лекарство от роста прогонов): локальный прогон
НЕ растёт с числом этапов — экспресс всегда один и тот же набор;
полный прогон — только CI. История болезни: методика обещала
«~5 секунд», полный прогон тихо дорос до ~10 минут на 325 модулях
проверок этапов (каждый новый этап приносил свой live-запуск) —
сессии тонули в ожидании. Сетью честности служит ИММУНИТЕТ
в экспрессе: фаззинг (случайный мусор не роняет) и золото
(поведение не меняется молча) — глобальные проверки, оправдывающие
отказ от локального прогона всех этапов.

ЯРУСЫ:

- ЭКСПРЕСС (без аргументов) — секунды, гонять в каждой сессии
  и после каждого шага: статическая страховка (структура, потолки
  строк), ядро/консоль/мышление/обучение/хранение, базовые сквозные
  запуски живой программы, иммунитет (фаззинг + золото).
- ОКНО КОНТРОЛЯ (--stage 351 / --stages 345-351) — экспресс + модули
  проверок ЗАТРОНУТЫХ этапов: называй контроли тех же этапов, что
  правишь (язык отчётов этапов: «контроли 345–348 побитово прежние»).
- ПОЛНЫЙ (--full) — экспресс + ВСЕ модули этапов из STAGE_MODULES;
  гоняет только CI (GitHub Actions, .github/workflows/ci.yml).
"""
from __future__ import annotations

import argparse
import shutil
import time

from checklib import FAIL, PASS, ROOT, expect, isolated_data_dir
from stages import STAGE_MODULES, pick_stages, run_stage_checks, stage_module
import doclimit  # гигиена этапа 141: потолок 500 строк для документации
import e2e
import limitcheck  # гигиена этапа 268: потолок 500 строк для кода
import parallel  # параллельный прогон модулей (сессия 218: лечение долгих тестов)
import selfcheck  # кирпичики модульных проверок (без них цикла импорта нет)
import stage14_check
import stage_check
import structure  # гигиена этапа 112: структурная проверка — в своём модуле

# Честный потолок яруса «экспресс» (секунды): экспресс обязан оставаться
# секундами — дорос до потолка, значит база обросла и её пора резать
# (страховка этапа 352 против повторения истории роста полного прогона).
EXPRESS_BUDGET = 60.0

# С какого размера окно контроля гоняется параллельно (сессия 218):
# меньше — накладные расходы процесса дороже выигрыша; больше —
# модули независимы (страховка этапа 235), гонять их параллельно
# честно. --jobs 1 запирает параллельность в любой ярус.
PARALLEL_WINDOW = 4


def check_quick_fuzz() -> None:
    """Иммунитет (этап 132): быстрый фаззинг — случайный мусор не роняет.

    FUZZ_QUICK случайных реплик через настоящий оборот диалога.
    Жил в stage132_check, переведён в ярус «экспресс» этапом 352:
    иммунитет обязан быть в каждом локальном прогоне — именно он
    оправдывает отказ от прогона всех этапов в сессии (в полном
    ярусе гоняется честно дважды — плата за скорость экспресса).
    """
    import fuzz

    result = fuzz.run()
    expect("иммунитет: быстрый фаззинг {} реплик жив (зерно {})".format(
        fuzz.FUZZ_QUICK, fuzz.DEFAULT_SEED),
        result.ok and result.phrases == fuzz.FUZZ_QUICK,
        "; ".join(one[0] for one in result.failures[:3]) or str(result.phrases))


def check_golden() -> None:
    """Иммунитет (этап 133): золотые диалоги — поведение не меняется молча.

    Ответы живых прогонов совпадают с записанным золотом
    (tools/golden.json). Жил в stage133_check, переведён в ярус
    «экспресс» этапом 352 — вместе с фаззингом (та же причина).
    """
    import golden

    results = golden.verify()
    broken = [name for ok, name, _ in results if not ok]
    expect("иммунитет: золото совпало (сценариев: {})".format(len(results)),
           not broken, "; ".join(broken))


def run_express() -> None:
    """Ярус «экспресс»: статика + ядро + база + иммунитет.

    Набор НЕ зависит от числа этапов (правило этапа 352) — секунды
    при любом числе этапов; всё остальное — окно контроля (--stages)
    и CI (--full). Новый БАЗОВЫЙ кирпичик добавляется сюда ОДНОЙ
    строкой (прецедент — реестр команд); новый ЭТАП сюда не добавляется
    вовсе — его держат stage<N>_check.py и CI.
    """
    selfcheck.check_core()
    structure.check()  # этап 111: переопределения имён ловятся целиком
    doclimit.check()  # этап 141: потолок строк документации
    limitcheck.check()  # этап 268: потолок строк кода
    selfcheck.check_console()
    selfcheck.check_interface()
    selfcheck.check_mind()
    selfcheck.check_learning()
    selfcheck.check_storage()
    selfcheck.check_entry()
    e2e.check_e2e()
    e2e.check_persist_e2e()
    e2e.check_learning_persist_e2e()
    selfcheck.check_synonyms_commands()
    e2e.check_synonyms_e2e()
    selfcheck.check_transitive_commands()
    e2e.check_transitive_e2e()
    selfcheck.check_reverse_commands()
    e2e.check_reverse_e2e()
    selfcheck.check_conflicts_commands()
    e2e.check_conflicts_e2e()
    selfcheck.check_journal_commands()
    e2e.check_journal_e2e()
    selfcheck.check_goals_commands()
    e2e.check_goals_e2e()
    selfcheck.check_scripts_commands()
    e2e.check_scripts_e2e()
    e2e.check_recall_e2e()
    e2e.check_why_e2e()
    selfcheck.check_chains_unit()
    e2e.check_chains_e2e()
    stage_check.check_paths_unit()
    e2e.check_paths_e2e()
    stage_check.check_noanswer_counter()
    stage_check.check_gaps_commands()
    e2e.check_gaps_e2e()
    e2e.check_hint_e2e()
    stage_check.check_gap_groups()
    e2e.check_similar_e2e()
    e2e.check_composite_e2e()
    stage_check.check_fuzzy_lessons()
    e2e.check_fuzzy_e2e()
    stage_check.check_known_words_commands()
    e2e.check_known_words_e2e()
    stage_check.check_knowledge_closes_zones()
    e2e.check_zone_close_e2e()
    stage_check.check_zone_details()
    e2e.check_hygiene_e2e()
    stage14_check.check_zones_filter()
    e2e.check_filter_e2e()
    stage14_check.check_zone_rule_hint()
    stage14_check.check_zones_progress()
    # Иммунитет — всегда локально (этап 352): глобальная сеть экспресса.
    check_quick_fuzz()
    check_golden()


def parse_args(argv=None) -> argparse.Namespace:
    """Аргументы запуска: ярус прогона (экспресс / окно контроля / полный)."""
    parser = argparse.ArgumentParser(
        description="Проверка репозитория «Агни»: экспресс (без аргументов), "
                    "окно контроля (--stage/--stages) или полный (--full).")
    parser.add_argument("--full", action="store_true",
                        help="полный ярус: экспресс + ВСЕ модули этапов — только CI")
    parser.add_argument("--stage", type=int, action="append", default=[],
                        metavar="N",
                        help="добавить модуль проверок этапа N "
                             "(повторяемо: --stage 345 --stage 351)")
    parser.add_argument("--stages", metavar="СПЕЦ",
                        help="окно контроля: «351» / «345,350» / «345-351» "
                             "(язык отчётов этапов: «контроли 345-348»)")
    parser.add_argument("--jobs", type=int, metavar="N", default=None,
                        help="сколько процессов на модули этапов (по умолчанию "
                             "— число ядер, потолок 8; 1 — прежний "
                             "последовательный прогон)")
    parser.add_argument("--list", action="store_true",
                        help="показать модули этапов (сколько и какие) и выйти")
    return parser.parse_args(argv)


def chosen_modules(args: argparse.Namespace) -> list:
    """Аргументы -> имена модулей окна контроля (порядок как задан)."""
    modules = [stage_module(number) for number in args.stage]
    if args.stages:
        modules.extend(pick_stages(args.stages))
    return modules


def jobs_of(args: argparse.Namespace) -> int:
    """Число процессов прогона модулей: аргумент --jobs или авто (ядра)."""
    if args.jobs is not None:
        return max(1, args.jobs)
    return parallel.auto_jobs()


def run_stage_tier(modules: list, jobs: int) -> str:
    """Прогоняет модули этапов выбранным способом; вердикт для отчёта.

    Сессия 218 (лечение долгих тестов): полный ярус и большие окна
    контроля идут ПАРАЛЛЕЛЬНО (tools/parallel.py — по процессу на
    ядро, свежая папка данных на модуль, потолок времени от
    зависаний); --jobs 1 и малые окна — прежний последовательный
    прогон в этом же процессе (окна «контроли NNN побитово прежние»
    гоняются той же машиной, что до сессии 218).
    """
    if jobs > 1 and len(modules) >= PARALLEL_WINDOW:
        parallel.run_parallel(modules, jobs)
        return "параллельно ({} процессов)".format(jobs)
    run_stage_checks(modules)
    return "последовательно (один процесс)"


def report_tier(args: argparse.Namespace, modules: list,
                express_spent: float, total_spent: float,
                verdict: str) -> str:
    """Честный отчёт о ярусе: что гонялось, что осталось CI (этап 352).

    express_spent — время самой базы (без окна контроля): потолок
    EXPRESS_BUDGET касается только её — большое окно этапов законно
    долгое, предупреждалась бы только обросшая база.
    """
    if args.full:
        return ("Ярус: ПОЛНЫЙ — экспресс + все {} модулей этапов, {} "
                "(экспресс {:.1f} с, всего {:.1f} с) — CI.".format(
                    len(STAGE_MODULES), verdict, express_spent, total_spent))
    names = ", ".join(modules) if modules else "ни одного"
    left = len(STAGE_MODULES) - len(modules)
    tier = ("ЭКСПРЕСС + ОКНО КОНТРОЛЯ ({})".format(names)
            if modules else "ЭКСПРЕСС")
    lines = [
        "Ярус: {} (экспресс {:.1f} с, всего {:.1f} с).".format(
            tier, express_spent, total_spent),
        "Модули этапов в прогоне: {}. Остальные {} НЕ гонялись — их держит "
        "CI: python tools/selfcheck.py --full (окно контроля: --stages 345-351).".format(
            names, left),
    ]
    if express_spent > EXPRESS_BUDGET:
        lines.append(
            "ВНИМАНИЕ: экспресс {} с — дорос до потолка {} с: база обросла, "
            "режь её (методика, раздел 10).".format(
                int(express_spent), int(EXPRESS_BUDGET)))
    return "\n".join(lines)


def _counter_whole() -> None:
    """Страховка счётчика: checklib — ОДИН экземпляр (этап 375).

    Тихая зелёная ложь счётчика (живая проба — tools/probe375_before.py):
    «checklib» и «tools.checklib» жили ДВУМЯ экземплярами, итог
    «N/N пройдено» не видел проверок вторых (17 модулей этапов —
    их FAIL не ронял ни локальный итог, ни CI). Лечение — алиас
    в самом checklib; страховка здесь: машина итога ОТКАЗЫВАЕТСЯ
    работать с разорванным счётчиком (громкий отказ, код 2 —
    тихая ложь не имеет права возвращаться).
    """
    import importlib
    import sys

    import checklib
    packed = importlib.import_module("tools.checklib")
    if checklib is not packed:
        print("ОТКАЗ: счётчик разорван — два экземпляра checklib "
              "(checklib и tools.checklib); итог не видит проверок "
              "этапов (этап 375, проба 375).")
        sys.exit(2)


def main(argv=None) -> int:
    """Запускает ярус проверок и печатает честный итог."""
    args = parse_args(argv)
    if args.list:
        print("Модулей этапов в STAGE_MODULES: {}".format(len(STAGE_MODULES)))
        print("Первый: {}, последний: {}".format(
            STAGE_MODULES[0], STAGE_MODULES[-1]))
        print(" ".join(STAGE_MODULES))
        return 0
    if args.full:
        modules = []
    else:
        try:
            modules = chosen_modules(args)
        except (KeyError, ValueError) as miss:
            print("ОТКАЗ: " + str(miss))
            return 2
    _counter_whole()
    started = time.monotonic()
    print("Проверка репозитория: " + str(ROOT) + "\n")
    data_folder = isolated_data_dir()
    verdict = "последовательно (один процесс)"
    try:
        run_express()
        express_spent = time.monotonic() - started
        if args.full:
            # Все модули этапов из STAGE_MODULES (tools/stages.py):
            # каждый открывается своей run_all() (гигиена этапа 67+ —
            # список в своём модуле). Ярус CI (этап 352). Сессия 218:
            # по умолчанию — ПАРАЛЛЕЛЬНО (по процессу на ядро, свежая
            # папка данных на модуль, потолок времени от зависаний;
            # --jobs 1 — прежний последовательный прогон).
            verdict = run_stage_tier(list(STAGE_MODULES), jobs_of(args))
        elif modules:
            verdict = run_stage_tier(modules, jobs_of(args))
    finally:
        shutil.rmtree(data_folder, ignore_errors=True)
    spent = time.monotonic() - started
    total = len(PASS) + len(FAIL)
    print("\nИтог: {}/{} проверок пройдено.".format(len(PASS), total))
    if FAIL:
        print("Проблемы: " + ", ".join(FAIL))
    print(report_tier(args, modules, express_spent, spent, verdict))
    return 1 if FAIL else 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
