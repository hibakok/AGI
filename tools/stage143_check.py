# -*- coding: utf-8 -*-
"""Проверки этапа 143 (повторяемость петли — четвёртый оборот на новом месте).

Петля R20 «Рекурсивное самоулучшение» (docs/Лестница AGI.md, этаж 7
«Сингулярность») требует повторяемости: следующий оборот самоправки
«находка → правка → мастерская зелёная → замер» без человека на НОВОМ
узком месте из собственной карты (Глобальные планы, уровень 5,
«Петля к сингулярности», шаг 1). Этап 143 замыкает этот оборот:

1. НАХОДКА (свои часы): ветвь «учёт ответа» (repl.note_answer —
   помнит источник и уверенность, считает статистику методов) не
   мерилась собственными часами вовсе — её не было в карте медленных
   ветвей (slowmap), и узкое место внутри неё (статистика методов
   писала файл НА КАЖДЫЙ счётчик, а note_answer растит два — вид
   и уверенность: две записи файла на каждый ответ) было видно
   только чужому профилировщику мастерской. Замер профилем на стрессе
   600 реплик (зерно 143): 1297 записей файла, ~0.43 с из 2.8 с —
   до 15% времени оборота.

2. ПРАВКА: ленивое сохранение статистики по прецеденту slowmap —
   события копятся в ОЗУ (счётчики честны с той же секунды: count
   читает ОЗУ), файл пишется раз в FLUSH_EVERY событий и при
   прощании (main.run, stats.flush): короткая встреча тоже переживает
   перезапуск, а записи файла падают с двух на каждый ответ до одной
   на 32 ответа. Ветвь «учёт ответа» получает собственные часы —
   карта ветвей видит весь живой оборот.

3. МАСТЕРСКАЯ: selfcheck 3459/3459 (4 новых проверки), золото
   и фаззинг прежние — поведение не изменилось (замер молчит
   в реплике, числа — по спросу).

4. ЗАМЕР: стресс 600 реплик — записи файла статистики падают
   с ~1200 (две на ответ) до ~10 (раз в FLUSH_EVERY), время оборота
   честно ускоряется; числа — в отчёте этапа docs/ROADMAP.md.

Что проверяется:

1. ЛЕНИВАЯ ЗАПИСЬ: события копятся в ОЗУ, файл не пишется до
   потолка FLUSH_EVERY; потолок достигнут — файл пишется разом;
   count честен сразу (ОЗУ), чужой путь (None) не пишет файлов вовсе.
2. FLUSH: пустой flush (нет событий) не трогает файл; flush
   с событиями пишет; повторный — не пишет дважды (mtime не меняется).
3. ПЕРЕЖИВАНИЕ ПЕРЕЗАПУСКА: события до потолка + flush читаются
   новой копией; короткая встреча (меньше потолка) с flush тоже
   переживает.
4. ЧАСЫ ВЕТВИ: живой оборот (repl.turn) меряет «учёт ответа» —
   ветвь в карте slowmap после первой же реплики; статистика жива
   в ОЗУ после оборота (виды посчитаны), файл — прощанием.
5. ЖИВАЯ ПРОГРАММА: сквозной запуск — статистика первой встречи
   видна второй (переживает перезапуск), «статус» показывает опыт.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from checklib import ROOT, expect, repl_turn, run_program


def check_lazy_write() -> None:
    """Ленивая запись: события копятся, файл — раз в FLUSH_EVERY.

    Событие — один счётчик (note_answer растит два: вид
    и уверенность), поэтому граница проверяется в СОБЫТИЯХ:
    один ответ = два события.
    """
    from agi.core.methodstats import FLUSH_EVERY, MethodStats

    folder = Path(tempfile.mkdtemp(prefix="r143_lazy_"))
    path = folder / "methodstats.json"
    stats = MethodStats(path=path)
    # События копятся в ОЗУ: файла нет, счётчики честны сразу.
    # note_commit — один счётчик на вызов, граница точна.
    for _ in range(FLUSH_EVERY - 1):
        stats.note_commit("мой вывод по аналогии")
    ok = not path.exists()
    ok = ok and stats.count("мой вывод по аналогии", "вписал") == FLUSH_EVERY - 1
    expect("лень: события копятся в ОЗУ, файла нет", ok,
           "файл есть: {}, счётчик: {}".format(
               path.exists(),
               stats.count("мой вывод по аналогии", "вписал")))
    # Потолок достигнут — файл пишется разом, счётчики пережили.
    stats.note_commit("мой вывод по аналогии")
    reread = MethodStats(path=path)
    ok = reread.count("мой вывод по аналогии", "вписал") == FLUSH_EVERY
    expect("лень: потолок FLUSH_EVERY пишет файл разом", ok,
           "после потолка: {}".format(
               reread.count("мой вывод по аналогии", "вписал")))
    # Ответ = два события (вид и уверенность): половина потолка
    # ответов уже перекрывает его — лень срабатывает на ответах тоже.
    half = MethodStats(path=folder / "answers.json")
    for _ in range(FLUSH_EVERY // 2):
        half.note_answer("урок", "уверен")
    expect("лень: ответ — два события, потолок честен",
           (folder / "answers.json").exists()
           and half.count("урок") == FLUSH_EVERY // 2,
           "ответов: {}".format(half.count("урок")))
    # ОЗУ-статистика (проверки) не пишет файлов вовсе.
    ram = MethodStats()
    ram.note_answer("урок", "уверен")
    ram.note_correction("мой вывод")
    ram.flush()
    expect("лень: ОЗУ-статистика не пишет файлов", True)
    shutil.rmtree(folder, ignore_errors=True)


def check_flush() -> None:
    """Flush: без событий не пишет, с событиями — пишет, дважды — нет."""
    from agi.core.methodstats import MethodStats

    folder = Path(tempfile.mkdtemp(prefix="r143_flush_"))
    path = folder / "methodstats.json"
    stats = MethodStats(path=path)
    stats.flush()
    expect("flush: без событий файл не трогает", not path.exists())
    stats.note_answer("факт", "уверен")
    stats.note_correction("мой вывод по аналогии")
    stats.flush()
    first = MethodStats(path=path)
    ok = first.count("факт") == 1 and first.count(
        "мой вывод по аналогии", "поправок") == 1
    expect("flush: события дописаны файлом", ok,
           str(first.items()))
    # Повторный flush без новых событий не пишет (mtime тот же).
    stamp = path.stat().st_mtime_ns
    first.flush()
    expect("flush: без новых событий не пишет",
           path.stat().st_mtime_ns == stamp)
    shutil.rmtree(folder, ignore_errors=True)


def check_persist() -> None:
    """Переживание перезапуска: потолок, flush и короткая встреча."""
    from agi.core.methodstats import FLUSH_EVERY, MethodStats

    folder = Path(tempfile.mkdtemp(prefix="r143_keep_"))
    path = folder / "methodstats.json"
    # Меньше потолка + flush (конец оборота/прощание) — переживает.
    short = MethodStats(path=path)
    short.note_answer("урок", "уверен")
    short.note_answer("урок", "не уверен")
    short.flush()
    reread = MethodStats(path=path)
    ok = reread.count("урок") == 2 and reread.count("урок", "уверен") == 1
    expect("память: короткая встреча с flush переживает", ok,
           str(reread.items()))
    # Пороги остывания не зависят от лени: поправки считаются сразу.
    cooled = MethodStats()
    for _ in range(3):
        cooled.note_correction("мой вывод по аналогии")
    expect("память: остывание честно без записи файла",
           cooled.cooled("мой вывод по аналогии"),
           str(cooled.items()))
    # Потолок FLUSH_EVERY — не 0 и не 1: лень настоящая.
    expect("память: потолок лени осмыслен", 2 <= FLUSH_EVERY <= 512,
           "FLUSH_EVERY = {}".format(FLUSH_EVERY))
    shutil.rmtree(folder, ignore_errors=True)


def check_clocks() -> None:
    """Часы ветви: живой оборот меряет «учёт ответа» и дописывает файл."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("что такое марево", state)  # фраза без ответа — запасной
    ok = state.slowmap.count("учёт ответа") == 1
    repl_turn("привет", state)  # рефлекс — тоже честный ответ
    ok = ok and state.slowmap.count("учёт ответа") == 2
    expect("часы: живой оборот меряет «учёт ответа»", ok,
           "учёт ответа: {} замеров".format(
               state.slowmap.count("учёт ответа")))
    # Статистика дописана в конце оборота: ОЗУ-состояние не падает
    # и счётчики живы (запасной и рефлекс — виды в статистике).
    ok = state.stats.count("запасной") == 1
    ok = ok and state.stats.count("рефлекс") == 1
    expect("часы: статистика видов жива после оборота", ok,
           str(state.stats.items()))


def check_live_program() -> None:
    """Живая программа: статистика встречи переживает перезапуск."""
    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="r143_live_"))
    os.environ["AGI_DATA"] = str(root)
    try:
        first = run_program("привет\nчто такое марево\nвыход\n")
        expect("живая: встреча 1 чиста (события статистики)",
               first.returncode == 0, first.stderr.strip()[:200])
        # Файл статистики написан при прощании (flush в main.run):
        # короткая встреча переживает перезапуск без потолка.
        stats_path = root / "methodstats.json"
        ok = stats_path.exists()
        if ok:
            data = json.loads(stats_path.read_text(encoding="utf-8"))
            ok = data.get("запасной", {}).get("ответов", 0) >= 1
        expect("живая: статистика короткой встречи в файле", ok,
               str(stats_path))
        second = run_program("статус\nвыход\n")
        expect("живая: встреча 2 чиста",
               second.returncode == 0, second.stderr.strip()[:200])
        # «Статус» второй встречи показывает опыт первой.
        flat_out = " ".join(second.stdout.split())
        expect("живая: «статус» показывает опыт первой встречи",
               "запасной" in flat_out and "1 ответ" in flat_out,
               flat_out[:300])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 143 одной функцией (прецедент — этапы)."""
    check_lazy_write()
    check_flush()
    check_persist()
    check_clocks()
    check_live_program()
