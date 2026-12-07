# -*- coding: utf-8 -*-
"""Проверки этапа 145 (ступень R20 — шаг 3: рост тренда живьём).

Третий шаг ступени R20 «Рекурсивное самоулучшение» (docs/Лестница
AGI.md, этаж 7 «Сингулярность»). Мера петли (этап 139) и тренд меры
(этап 140) живут на журнале, куда петля ЗНАНИЯ писалась без возраста:
время рождения зоны память не хранила — «находка → правка» самой
частой петли не измерялась вовсе. Этап 145 даёт возраст и этой петле:
gaps.note ставит новой зоне календарный час рождения (ОЗУ, формат
файла зон не меняется), закрытие доносит возраст до журнала — и тренд
живьём: вопрос «как быстро ты самоулучшаешься» показывает рост
оборотов и путь на материале настоящего диалога (экзамен по правилу
свежей темы R12 — темы, которыми систему не учили).

Что проверяется (быстро, без долгих прогонов — потолок сессии):

1. ЧАС РОЖДЕНИЯ: новая зона несёт час, знакомая не перезаписывает
   его (возраст считается от рождения, не от повтора вопроса);
2. ВОЗРАСТ ЗАМЫКАНИЯ: close_if несёт возраст закрытой зоны; зона
   из файла (перезапуск) честно без возраста; средний возраст
   считается только по известным;
3. ОБОРОТ ЗНАНИЯ С ВОЗРАСТОМ: живой оборот реплики (repl_turn) —
   зона рождена и закрыта знанием из разговора, журнал пишет
   оборот «знание» с возрастом «от находки до правки»;
4. ПОРОГ ЧЕСТНОСТИ ТРЕНДА: разница путей меньше секунды — «пока
   прежний» (миллисекунды не выдаются за ускорение), разница
   настоящая — «пока быстрее»;
5. ЖИВАЯ ВСТРЕЧА: две встречи живыми запусками на свежих темах —
   журнал переживает перезапуск, вторая встреча замыкает петли
   с возрастами, тренд отвечает ростом оборотов («уже больше»).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
from pathlib import Path

from checklib import expect, repl_turn, ROOT


def check_born_hour() -> None:
    """Час рождения: новая зона несёт час, повторы его не меняют."""
    from agi.core.gaps import Gaps

    gaps = Gaps()
    gaps.note("что такое зунда")
    born = list(gaps._born)
    ok = born == ["что такое зунда"] and gaps._born["что такое зунда"] > 0
    # Повтор вопроса не перезаписывает час: возраст — от рождения.
    mark = gaps._born["что такое зунда"]
    time.sleep(0.02)
    gaps.note("что такое зунда")
    ok = ok and gaps._born["что такое зунда"] == mark
    # Зона из файла (перезапуск) часа не имеет: возраст не выдумывается.
    folder = tempfile.mkdtemp()
    path = Path(folder) / "gaps.json"
    try:
        path.write_text(json.dumps([["что такое зунда", 1]]),
                        encoding="utf-8")
        loaded = Gaps(path=path)
        ok = ok and loaded._born == {}
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    expect("возраст зон: час рождения у новой зоны", ok,
           "новая — час, повторы не трогают, из файла — честно нет")


def check_close_age() -> None:
    """Закрытие несёт возраст: знание закрывает зону с возрастом."""
    from agi.core.gaps import Gaps

    gaps = Gaps()
    gaps.note("что такое зунда")
    time.sleep(0.05)
    closed = gaps.close_if(lambda phrase: True)
    ok = (len(closed) == 1
          and closed[0][0] == "что такое зунда"
          and 0 < closed[0][2] < 60)
    # Зона без часа (пережила перезапуск) — возраст честно 0.
    gaps.note("что такое бора")
    gaps._born.clear()
    closed2 = gaps.close_if(lambda phrase: True)
    ok = ok and closed2[0][2] == 0.0
    expect("возраст зон: закрытие доносит возраст", ok, str(closed2))


def check_zone_turn_age() -> None:
    """Живой оборот: зона и знание в одном диалоге — оборот с возрастом."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("что такое зунда", state)   # зона рождена (петля не замкнута)
    ok = state.loopmeter.count() == 0
    time.sleep(0.05)
    reply = repl_turn("зунда это порыв ветра", state)
    ok = ok and "закрыло 1" in reply
    turns = [one for one in state.loopmeter.turns()
             if one[1] == "знание"]
    ok = ok and len(turns) == 1
    ok = ok and turns[0][3] > 0  # возраст «от находки до правки» есть
    # Зона из файла не лжёт: перезапуск теряет час — оборот без возраста.
    folder = tempfile.mkdtemp()
    path = Path(folder) / "loopmeter.json"
    try:
        from agi.core.loopmeter import LoopMeter

        meter = LoopMeter(path=path)
        meter.zones_closed([0.0])   # зона без часа — возраст 0
        meter.zones_closed([2.0])   # зона с часом — возраст 2 с
        data = json.loads(path.read_text(encoding="utf-8"))
        ok = ok and len(data["обороты"]) == 2
        ok = ok and len(data["обороты"][0]) == 3   # без возраста короче
        ok = ok and data["обороты"][1][3] == 2.0
        # Средний возраст — только по известным.
        again = LoopMeter(path=path)
        ok = ok and again.average_age() == 2.0
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    expect("возраст зон: оборот знания с возрастом", ok,
           "живой оборот, файл честен, средний — по известным")


def check_trend_honesty() -> None:
    """Порог честности тренда: меньше секунды — «пока прежний»."""
    from agi.core import looptrend
    from agi.core.loopmeter import LoopMeter

    tie = LoopMeter()
    tie._meet = "06.12.2026 10:00:00"
    tie.zones_closed([0.5])
    tie._meet = "07.12.2026 11:00:00"
    tie.zones_closed([0.9])
    lines = looptrend.trend(tie)
    ok = lines and "пока прежний" in lines[-1]
    faster = LoopMeter()
    faster._meet = "06.12.2026 10:00:00"
    faster.zones_closed([30.0])
    faster._meet = "07.12.2026 11:00:00"
    faster.zones_closed([2.0])
    lines2 = looptrend.trend(faster)
    ok = ok and "пока быстрее" in lines2[-1]
    expect("тренд живьём: порог честности пути", ok,
           "меньше секунды — прежний, настоящий — быстрее")


def check_live_exam() -> None:
    """Экзамен живым запуском: две встречи на свежих темах — тренд.

    Правило свежей темы (R12): «зунда» и «бора» — слова, которыми
    систему не учили (зунда — местный ветер, бора — холодный ветер;
    не темы тестов мастерской). Встреча 1 замыкает петлю с возрастом
    и пишет её файлом; встреча 2 (другой запуск программы) замыкает
    вторую — тренд отвечает ростом оборотов по журналу, пережившему
    перезапуск.
    """
    import subprocess
    import sys

    folder = tempfile.mkdtemp(prefix="agi_stage145_")
    env = dict(os.environ, AGI_DATA=folder,
               PYTHONIOENCODING="utf-8")
    try:
        def run(text: str) -> str:
            done = subprocess.run(
                [sys.executable, "-m", "agi"],
                input=text, capture_output=True, encoding="utf-8",
                errors="replace", cwd=str(ROOT), env=env, timeout=60)
            return done.stdout

        first = run("что такое зунда\nзунда это порыв ветра\n"
                    "как быстро ты самоулучшаешься\nвыход\n")
        ok = "Услышал и запомнил" in first and "замкнулась 1 оборот" in first
        ok = ok and "от находки до правки" in first  # возраст живой петли
        time.sleep(1.2)  # встречам — разные метки (секунды журнала)
        second = run("что такое бора\nбора это холодный ветер\n"
                     "что такое трамонтана\nтрамонтана это северный ветер\n"
                     "как быстро ты самоулучшаешься\nвыход\n")
        ok = ok and "за 2 встречи" in second
        ok = ok and "уже больше" in second  # рост оборотов — живой тренд
        ok = ok and "пока" in second  # живая встреча честно не итог
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    expect("тренд живьём: экзамен двумя встречами", ok,
           "свежие темы, рост оборотов, честная пометка")


def run_all() -> None:
    """Открывает проверки этапа 145 одной функцией (прецедент — этапы)."""
    check_born_hour()
    check_close_age()
    check_zone_turn_age()
    check_trend_honesty()
    check_live_exam()
