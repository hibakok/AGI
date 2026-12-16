# -*- coding: utf-8 -*-
"""Проверки этапа 96 (статистика методов — ступень R10, шаг 1: система учится учиться).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage94_check.py. Способность этапа (ступень R10 «Самоулучшение
методов», docs/Лестница AGI.md, этаж 3 «Автономия»): система
накапливает статистику своих источников («статус»: какой источник
отвечал уверенно, где пользователь поправлял) — и из статистики сама
меняет свои приоритеты: вид ответа с систематическими поправками
остывает, Агни сам перестаёт вписывать такие выводы (кандидат — да,
вписывание — нет) и честно рассказывает об этом. Без правки кода
человеком — только из собственного опыта.

Проверяется: хранилище (счётчики по видам и уверенности, потолок,
битый файл молчит, переживает перезапуск), классификатор видов
(answerkind.kind — все семейства причин, незнакомое — честное
«прочее»), запись в едином месте цикла диалога (repl.note_answer),
поправки («неправда» и «запомни» поверх вывода — те же места,
что пишут контрпримеры этапа 50), остывание вида (пороги: не меньше
трёх поправок И не меньше трети вписанных; кандидат вместо
вписывания — review.reconsider), показ в «статусе» с честными
числами, живой запуск (статистика переживает перезапуск — «статус»
второй встречи показывает опыт первой).
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from checklib import ROOT, expect, flat, repl_learn, run_program


def check_store() -> None:
    """Хранилище: счётчики видов, уверенность, потолок, битый файл."""
    from agi.core.methodstats import MethodStats

    stats = MethodStats()
    stats.note_answer("урок", "уверен")
    stats.note_answer("урок", "уверен")
    stats.note_answer("урок", "не уверен")
    stats.note_answer("факт", "скорее уверен")
    stats.note_commit("мой вывод по аналогии")
    stats.note_correction("мой вывод по аналогии")
    expect("хранилище: ответы считаются по виду и уверенности",
           stats.count("урок") == 3 and stats.count("урок", "уверен") == 2
           and stats.count("факт", "скорее уверен") == 1,
           str(stats.items()))
    expect("хранилище: порядок видов — от частых к редким",
           stats.items()[:2] == ["урок", "факт"], str(stats.items()))
    # Пустой вид и чужая уверенность — не события: мусор не считается.
    stats.note_answer("", "уверен")
    stats.note_answer("прочее", "абракадабра")
    expect("хранилище: пустой вид и чужая уверенность не считаются",
           stats.count("прочее") == 0
           and stats.count("урок") == 3, str(stats.items()))
    # Переживает перезапуск: новая копия читает тот же файл.
    # Этап 143 (петля R20 — ленивая запись): событие копится в ОЗУ,
    # конец оборота/прощание дописывает файл (flush) — проверка
    # переживания зовёт его сама, как живой оборот (repl.turn).
    path = Path(tempfile.mkdtemp(prefix="agi_stage96_")) / "stats.json"
    long = MethodStats(path=path)
    long.note_answer("урок", "уверен")
    long.flush()
    reread = MethodStats(path=path)
    expect("хранилище: переживает перезапуск",
           reread.count("урок") == 1 and reread.count("урок", "уверен") == 1,
           str(reread.items()))
    # Битый файл — не катастрофа: статистика пуста, программа работает.
    path.write_text("{битый json", encoding="utf-8")
    expect("хранилище: битый файл — статистика пуста",
           MethodStats(path=path).items() == [], "")
    # Чужой формат (списки, отрицательные числа) отбрасывается.
    path.write_text('{"урок": {"ответов": -1, "мусор": "x"}, 5: {}}',
                    encoding="utf-8")
    expect("хранилище: чужой формат отбрасывается",
           MethodStats(path=path).items() == [], "")
    shutil.rmtree(path.parent, ignore_errors=True)


def check_classifier() -> None:
    """Классификатор видов: все семейства причин, незнакомое — «прочее»."""
    from agi.core import answerkind

    cases = {
        "ваш урок «проба»": "урок",
        "ваше правило «когда погода»": "правило",
        "факт из памяти «москва»": "факт",
        "из разговора «москва»": "из разговора",
        "из вашего текста «москва»": "из текста",
        "из файла «опыт.txt» «москва»": "из файла",
        "врождённый рефлекс «приветствие»": "рефлекс",
        "сводка о слове «море»": "сводка",
        "карта незнания (зоны)": "карта незнания",
        "журнал разговора (№1)": "журнал",
        "знакомые слова фразы: планета": "знакомые слова",
        "класс картинки из памяти: «закат» = «море»": "класс картинки",
        "вывод по аналогии: берлин": "вывод по аналогии",
        "мой вывод по аналогии: берлин = столица": "мой вывод по аналогии",
        "наследование по структуре: «кит»": "наследование по структуре",
        "вывод из 2 фактов: а + б": "вывод из 2 фактов",
        "вывод по похожести: близость 0.9": "вывод по похожести",
        "из видео: сцены по видеотеке": "из видео",
        "из звука: отрезки громкости": "из звука",
        "вычислено: 2 + 2 = 4": "вычислено",
        "ничего не подошло, вот что я умею": "запасной",
        # ЭТАП 291 (вид по команде): причины команд разбираются
        # гранулярно — «команда «статус»» (раньше — общий «команда»)
        "команда «статус»": "команда «статус»",
    }
    for reason, kind in cases.items():
        expect("виды: «{}» -> «{}»".format(reason[:24], kind),
               answerkind.kind(reason) == kind, answerkind.kind(reason))
    expect("виды: незнакомое начало — честное «прочее»",
           answerkind.kind("телепатия из ниоткуда") == "прочее",
           answerkind.kind("телепатия из ниоткуда"))


def check_recording() -> None:
    """Запись в едином месте цикла диалога: ответ — событие статистики."""
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.lessons.teach("приветствие", "по-урочному")
    repl_learn("приветствие", state)
    state.memory.set_fact("москва", "столица россии")
    repl_learn("что такое москва", state)
    repl_learn("абракадабра незнакомая", state)
    expect("запись: урок и факт посчитаны с уверенностью",
           state.stats.count("урок", "уверен") == 1
           and state.stats.count("факт", "уверен") == 1
           and state.stats.count("запасной") == 1,
           str(state.stats.items()))
    # Ответ команды считается тем же местом (repl.run зовёт note_answer
    # и для команд: причина «команда «…»», уверенность «уверен»).
    # ЭТАП 291 (намеренное обновление контракта, прецедент 263->264;
    # ВИД ПО КОМАНДЕ): вид команды ГРАНУЛЯРЕН — «команда «статус»»
    # (раньше — общий «команда»: все команды одной строкой).
    repl.note_answer("команда «статус»", "уверен", state)
    expect("запись: ответ команды — тоже событие статистики",
           state.stats.count("команда «статус»") == 1,
           str(state.stats.items()))


def check_corrections() -> None:
    """Поправки: «неправда» и «запомни» поверх вывода — события вида."""
    from agi.console import commands
    from agi.console.repl import note_answer
    from agi.core import factkind
    from agi.core.state import AppState

    # «неправда»: последний ответ — мой вывод, пользователь отверг его.
    state = AppState(ram=True)
    note_answer("мой вывод по аналогии: берлин = столица", "не уверен",
                state)
    state.memory.set_fact("берлин", "столица", kind=factkind.INFERENCE)
    commands.try_handle("неправда", state)
    expect("поправки: «неправда» считает поправку вида",
           state.stats.count("мой вывод по аналогии", "поправок") == 1,
           str(state.stats.items()))
    # «запомни» поверх вывода другим значением — тоже опровержение.
    state.memory.set_fact("прага", "столица", kind=factkind.INFERENCE)
    commands.try_handle("запомни прага = город на влтаве", state)
    expect("поправки: «запомни» поверх вывода — поправка вида",
           state.stats.count("мой вывод по аналогии", "поправок") == 2,
           str(state.stats.items()))


def check_cooling() -> None:
    """Остывание вида: пороги, кандидат вместо вписывания, показ."""
    from agi.console import commands
    from agi.core import answerkind, review
    from agi.core.state import AppState

    def _state():
        """Свежая копия: три соседа одного признака + слово без факта."""
        state = AppState(ram=True)
        state.memory.set_fact("города", "москва париж берлин прага")
        state.memory.set_fact("москва", "столица")
        state.memory.set_fact("париж", "столица")
        state.memory.set_fact("берлин", "столица")
        return state

    # Пороги остывания: две поправки — мало; три из одного — остыл;
    # три из двенадцати вписанных — систематическими не считаются.
    from agi.core.methodstats import MethodStats

    few = MethodStats()
    few.note_correction(answerkind.SELF_DERIVED)
    few.note_correction(answerkind.SELF_DERIVED)
    expect("остывание: двух поправок мало",
           not few.cooled(answerkind.SELF_DERIVED), "")
    many = MethodStats()
    for _ in range(3):
        many.note_correction(answerkind.SELF_DERIVED)
    expect("остывание: три поправки при одном вписанном — остыл",
           many.cooled(answerkind.SELF_DERIVED), "")
    rare = MethodStats()
    for _ in range(12):
        rare.note_commit(answerkind.SELF_DERIVED)
    for _ in range(3):
        rare.note_correction(answerkind.SELF_DERIVED)
    expect("остывание: три из двенадцати — не систематические",
           not rare.cooled(answerkind.SELF_DERIVED), "")
    # Поведение: свежий вид вписывает вывод (порог доказательности
    # достигнут — три соседа); остывший — только кандидат.
    fresh = _state()
    line = review.reconsider(fresh)
    expect("остывание: свежий вид вписывает вывод сам",
           line.startswith("Я сделал собственный вывод: «прага = столица»")
           and fresh.stats.count(answerkind.SELF_DERIVED, "вписал") == 1,
           line[:80])
    cooled = _state()
    for _ in range(3):
        cooled.stats.note_correction(answerkind.SELF_DERIVED)
    line = review.reconsider(cooled)
    expect("остывание: остывший вид — кандидат, не вписывание",
           line.startswith("Я заметил закономерность")
           and cooled.stats.count(answerkind.SELF_DERIVED, "вписал") == 0
           and "прага" in line, line[:80])
    # Показ в «статусе»: статистика с судьбой и честная строка об остывании.
    cooled.journal.start_session()
    status = commands.try_handle("статус", cooled)
    expect("остывание: «статус» называет числа и остывший вид",
           "мой вывод по аналогии" in status
           and "поправили 3" in status
           and "остыл" in status and "сам не вписываю" in status,
           flat(status)[:300])
    # Пустая статистика молчит: ответов не было — строк нет.
    empty = AppState(ram=True)
    expect("остывание: пустая статистика молчит",
           empty.stats.lines() == [], str(empty.stats.lines()))


def check_live() -> None:
    """Живой запуск: статистика переживает перезапуск между встречами."""
    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage96e_"))
    os.environ["AGI_DATA"] = str(root)
    try:
        first = run_program("что такое москва\nвыход\n")
        expect("живой: встреча 1 чиста (опыт накоплен)",
               first.returncode == 0, first.stderr.strip()[:200])
        second = run_program("статус\nвыход\n")
        expect("живой: встреча 2 чиста",
               second.returncode == 0, second.stderr.strip()[:200])
        flat_out = flat(second.stdout)
        expect("живой: «статус» показывает опыт первой встречи",
               "— запасной: 1 ответ." in flat_out, flat_out[:400])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 96 (см. докстринг модуля)."""
    check_store()
    check_classifier()
    check_recording()
    check_corrections()
    check_cooling()
    check_live()
