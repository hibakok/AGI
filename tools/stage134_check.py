# -*- coding: utf-8 -*-
"""Проверки этапа 134 (страховка R19 — шаг 3: тренды замеров).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage132_check.py и tools/stage133_check.py. Третий, последний
шаг страховки ступени R19 «Самомодификация структуры»: журнал
замеров запуска (tools/perftrend.py + tools/perf_log.json) —
«замер показывает улучшение» сценария R19 становится доказуемым
трендом между версиями, а не числом на глаз. Что проверяется:

1. ЖУРНАЛ ЧЕСТЕН: запись читается как записана (цикл запись →
   чтение), потолок записей держится, битый файл — пустой журнал
   (не падение);
2. ПРИГОВОР ЛОВИТ: синтетический журнал с замедлением вдвое —
   «РЕГРЕСС», нормальный шум — «в норме», пустой и одна запись —
   честное «нечего сравнивать»;
3. ЖИВАЯ ЗАПИСЬ: log() замеряет настоящий запуск и дописывает
   запись с версией программы (на подменённом пути журнала —
   реальный журнал трогается только сессией разработки);
4. СЕМЯ ЖУРНАЛА: настоящий perf_log.json существует и несёт
   запись — тренд начинается с сегодняшнего дня.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import perftrend
from checklib import expect


def check_journal() -> None:
    """Журнал честен: цикл записи, потолок, битый файл."""
    saved = perftrend.LOG_PATH
    folder = Path(tempfile.mkdtemp(prefix="r134_journal_"))
    path = folder / "perf_log.json"
    perftrend.LOG_PATH = path
    try:
        # Цикл: запись читается как записана.
        perftrend._write([
            {"версия": "0.1.0", "дата": "2026-01-01", "запуск_с": 0.1},
            {"версия": "0.2.0", "дата": "2026-01-02", "запуск_с": 0.2},
        ], path)
        expect("тренд: журнал читается как записан",
               [item["версия"] for item in perftrend._read(path)]
               == ["0.1.0", "0.2.0"])
        # Потолок: старейшие записи честно уходят, журнал конечен.
        many = [{"версия": "0.{}.0".format(number), "дата": "2026-01-01",
                 "запуск_с": 0.1}
                for number in range(perftrend.LOG_LIMIT + 30)]
        perftrend._write(many, path)
        expect("тренд: потолок записей держится",
               len(perftrend._read(path)) == perftrend.LOG_LIMIT
               and perftrend._read(path)[0]["версия"] == "0.30.0")
        # Битый файл — пустой журнал, не падение.
        path.write_text("{битый json", encoding="utf-8")
        expect("тренд: битый журнал — пуст, не падение",
               perftrend._read(path) == [])
    finally:
        perftrend.LOG_PATH = saved
        path.unlink(missing_ok=True)
        folder.rmdir()


def check_verdict() -> None:
    """Приговор ловит: регресс, норма, честное «нечего сравнивать»."""
    saved = perftrend.LOG_PATH
    folder = Path(tempfile.mkdtemp(prefix="r134_verdict_"))
    path = folder / "perf_log.json"
    perftrend.LOG_PATH = path
    try:
        # Норма: обычный шум (на десятки процентов) прощается.
        perftrend._write([
            {"версия": "0.1.0", "дата": "2026-01-01", "запуск_с": 0.05},
            {"версия": "0.2.0", "дата": "2026-01-02", "запуск_с": 0.06},
        ], path)
        _, verdict = perftrend.trend()
        expect("тренд: обычный шум — «в норме»", "в норме" in verdict,
               verdict)
        # Регресс: вдвое медленнее лучшего дня — не прощается.
        perftrend._write([
            {"версия": "0.1.0", "дата": "2026-01-01", "запуск_с": 0.05},
            {"версия": "0.3.0", "дата": "2026-01-03", "запуск_с": 0.11},
        ], path)
        _, verdict = perftrend.trend()
        expect("тренд: замедление вдвое — «РЕГРЕСС»",
               "РЕГРЕСС" in verdict, verdict)
        # Улучшение: новая лучшая запись — тренд растёт.
        perftrend._write([
            {"версия": "0.1.0", "дата": "2026-01-01", "запуск_с": 0.05},
            {"версия": "0.4.0", "дата": "2026-01-04", "запуск_с": 0.02},
        ], path)
        _, verdict = perftrend.trend()
        expect("тренд: новая лучшая — «в норме»", "в норме" in verdict,
               verdict)
        # Мало записей — честное «нечего сравнивать».
        perftrend._write([], path)
        _, verdict = perftrend.trend()
        expect("тренд: пустой журнал — честно мало записей",
               "мало" in verdict, verdict)
        perftrend._write(
            [{"версия": "0.1.0", "дата": "2026-01-01", "запуск_с": 0.05}],
            path)
        _, verdict = perftrend.trend()
        expect("тренд: одна запись — честно мало записей",
               "мало" in verdict, verdict)
    finally:
        perftrend.LOG_PATH = saved
        path.unlink(missing_ok=True)
        folder.rmdir()


def check_live_log() -> None:
    """Живая запись: log() замеряет настоящий запуск и дописывает журнал."""
    from agi.core import identity

    saved = perftrend.LOG_PATH
    folder = Path(tempfile.mkdtemp(prefix="r134_live_"))
    path = folder / "perf_log.json"
    perftrend.LOG_PATH = path
    try:
        entry = perftrend.log()
        expect("тренд: log() замерил настоящий запуск",
               0.0 < entry["запуск_с"] < perftrend.SLOW_LIMIT,
               "{:.3f} с".format(entry["запуск_с"]))
        expect("тренд: запись несёт версию программы",
               entry["версия"] == identity.VERSION, entry["версия"])
        expect("тренд: журнал на диске читается",
               perftrend._read(path) == [entry])
    finally:
        perftrend.LOG_PATH = saved
        path.unlink(missing_ok=True)
        folder.rmdir()


def check_seed() -> None:
    """Семя журнала: настоящий perf_log.json несёт запись — тренд начался."""
    entries = perftrend._read(perftrend.LOG_PATH)
    expect("тренд: журнал в репозитории не пуст", len(entries) >= 1,
           "{} записей".format(len(entries)))
    expect("тренд: у записи есть версия и время",
           all(item["версия"] and item["запуск_с"] > 0 for item in entries))


def run_all() -> None:
    """Все проверки этапа 134 (страховка R19 — тренды замеров)."""
    check_journal()
    check_verdict()
    check_live_log()
    check_seed()
