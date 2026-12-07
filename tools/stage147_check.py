# -*- coding: utf-8 -*-
"""Проверки этапа 147 (петля R20 — шаг 5: петля из живого роста).

Шестой шаг ступени R20 «Рекурсивное самоулучшение» (этаж 7
«Сингулярность», docs/Лестница AGI.md): обороты и тренд петли,
накопленные настоящим диалогом БЕЗ мастерской, сами становятся
указателем следующего улучшения — спрос о петле («как быстро ты
самоулучшаешься», «что у тебя медленно») направляет выбор узкого
места; петля указывает сама на себя.

Критическая находка этапа (почему шаг не сводился к одной строке
в ответе): прежний указатель узкого места (slowmap.slowest) мерил
СУММУ за всю жизнь карты. Правка ветви меняет её скорость, но
старые медленные замеры остаются в карте навсегда — указатель
вечно называл бы уже починенную ветвь (маскировка починенного),
а не следующее живое узкое место. Поэтому карте дано СВЕЖЕЕ ОКНО
замеров на ветвь (последние RECENT_NOTES штук): новые быстрые
замеры вытесняют старые медленные, и указатель уходит с починенной
ветви сам — петля из живого роста, а не из прошлой жизни.

Правка:

1. slowmap.note — замер дописывается и в свежее окно ветви;
2. slowmap.pointer / recent_total — узкое место по свежим замерам
   (сумма окна, не один замер; равенство — алфавит, детерминизм);
   карты старого формата (без окна) честно без указателя;
3. slowmap.reply («что у тебя медленно») — называет свежее узкое
   место (живой срез); старый формат — честная вся жизнь замеров;
4. looptrend.pointer_lines + reply («как быстро ты самоулучшаешься»)
   — указатель следующего оборота дописывается обеими формами:
   и при пустом журнале (петля уже знает, куда расти), и после
   журнала с трендом.

Что проверяется (быстро, без долгих прогонов — потолок сессии):

1. ОКНО ЧЕСТНО: заполняется и держит потолок, переживает файл,
   старый формат без окна — указателя нет, выдумки нет;
2. УКАЗАТЕЛЬ ЖИВОЙ: правка ветви (новые быстрые замеры) уводит
   указатель на следующую медленную, а сумма за всю жизнь — нет
   (главное доказательство шага), детерминизм при равенстве;
3. ОТВЕТ ПЕТЛИ: указатель в обеих формах ответа — пустой журнал
   и журнал с оборотами; ветвь названа поимённо, доля — числом;
4. ЧТО МЕДЛЕННО: свежее узкое место названо живым срезом; карта
   старого формата — честная «вся жизнь замеров», не выдумка;
5. ЖИВАЯ ПРОГРАММА: указатель в ответе «как быстро ты
   самоулучшаешься» живым запуском, окно в файле data/slowmap.json.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile

from checklib import expect, isolated_data_dir, mind_reply, repl_turn, run_program


def check_window() -> None:
    """Окно честно: потолок, файл, старый формат без окна."""
    from agi.core.slowmap import RECENT_NOTES, SlowMap

    card = SlowMap()
    ok = card.pointer() is None and card.recent_total() == 0.0
    for _ in range(RECENT_NOTES + 5):  # больше потолка — старые уходят
        card.note("ветвь", 0.10)
    window = card._items["ветвь"]["последние"]
    ok = ok and len(window) == RECENT_NOTES  # потолок держится
    ok = ok and card.pointer() == ("ветвь", RECENT_NOTES * 0.10,
                                   RECENT_NOTES)
    # Окно переживает файл: flush пишет, чтение возвращает срез.
    folder = Path(tempfile.mkdtemp(prefix="r147_window_"))
    try:
        path = folder / "slowmap.json"
        saved = SlowMap(path=path)
        saved.note("живая", 0.20)
        saved.note("живая", 0.30)
        saved.flush()
        loaded = SlowMap(path=path)
        ok = ok and loaded.pointer() == ("живая", 0.50, 2)
        ok = ok and abs(loaded.recent_total() - 0.50) < 1e-9
        # Старый формат (карта до этапа 147): счётчики есть, окна нет —
        # указателя нет, узкое место всей жизни работает, выдумки нет.
        path.write_text(json.dumps(
            {"старая": {"всего_с": 5.0, "оборотов": 10, "худший_с": 1.0}},
            ensure_ascii=False), encoding="utf-8")
        legacy = SlowMap(path=path)
        ok = ok and legacy.pointer() is None
        ok = ok and legacy.slowest() == ("старая", 5.0, 10)
        # Чужое окно (строки, нули, bool) отбрасывается, не роняет.
        path.write_text(json.dumps(
            {"живая": {"всего_с": 1.0, "оборотов": 2,
                       "последние": ["х", 0, True, 0.10]}},
            ensure_ascii=False), encoding="utf-8")
        guard = SlowMap(path=path)
        ok = ok and guard.pointer() == ("живая", 0.10, 1)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    expect("окно свежести: потолок, файл, старый формат честен", ok,
           "{} замеров в окне".format(RECENT_NOTES))


def check_pointer_moves() -> None:
    """Указатель живой: правка ветви уводит указатель, сумма — нет."""
    from agi.core.slowmap import SlowMap

    card = SlowMap()
    for _ in range(30):  # старая медленная жизнь ветви
        card.note("ветвь", 0.50)
    ok = card.pointer()[0] == "ветвь"
    # Правка ветви (правки этапов 136–146 делали именно это): новые
    # замеры быстры, окно обновляется — указатель уходит с ветви.
    for _ in range(30):
        card.note("ветвь", 0.001)
    card.note("другая", 0.05)
    found = card.pointer()
    ok = ok and found[0] == "другая" and found[2] == 1
    ok = ok and abs(found[1] - 0.05) < 1e-9
    # Сумма за всю жизнь всё ещё называет починенную ветвь — вот
    # почему указателю нужно свежее окно, а не вся жизнь карты.
    ok = ok and card.slowest()[0] == "ветвь"
    # Детерминизм: равные свежие суммы — первая по алфавиту.
    tie = SlowMap()
    tie.note("альфа", 0.10)
    tie.note("бета", 0.10)
    ok = ok and tie.pointer()[0] == "альфа"
    # Частичная свежесть: старые медленные замеры уходят из окна
    # не сразу — окно 30, замеров 40: в окне только последние.
    part = SlowMap()
    for _ in range(40):
        part.note("одна", 0.10)
    ok = ok and part.pointer()[2] == 30 and abs(
        part.pointer()[1] - 3.0) < 1e-9
    expect("указатель петли: правку видно, починенное отпускает", ok,
           str(found))


def check_loop_answer() -> None:
    """Ответ петли несёт указатель обеими формами."""
    from agi.core.state import AppState

    # Пустой журнал: петля ещё не замкнулась, но уже знает, куда
    # расти — указатель из свежих часов рядом с честной строкой.
    state = AppState(ram=True)
    repl_turn("привет", state)
    answer = mind_reply(state, "как быстро ты самоулучшаешься")
    ok = "ещё не замкнулась" in answer and "указала сама" in answer
    # Журнал с оборотами (знание закрыло зону живой беседой):
    # журнал, честная строка тренда и указатель — одной семьёй.
    repl_turn("что такое марево", state)
    repl_turn("марево это туман у воды", state)
    answer = mind_reply(state, "а как быстро ты самоулучшаешься сейчас")
    ok = ok and "1 оборот" in answer and "не с чем" in answer
    ok = ok and "Мой следующий оборот" in answer
    # Ветвь названа поимённо, доля — числом (живой срез часов).
    ok = ok and "ветвь «" in answer and "%" in answer
    # Часы пусты совсем (ни одной реплики) — честная строка, не
    # выдумка: указателя нет, путь его рождения назван.
    bare = AppState(ram=True)
    answer = mind_reply(bare, "как быстро ты самоулучшаешься")
    ok = ok and "Указателя следующего оборота пока нет" in answer
    expect("петля из живого роста: ответ несёт указатель", ok,
           answer.splitlines()[-1][:80])


def check_slow_answer() -> None:
    """«Что у тебя медленно»: живой срез; старый формат — вся жизнь."""
    from agi.core.state import AppState
    from agi.core.slowmap import SlowMap

    state = AppState(ram=True)
    repl_turn("привет", state)
    answer = mind_reply(state, "что у тебя медленно")
    ok = "свежих" in answer and "живой срез" in answer
    ok = ok and "узкое место" in answer and "петли самоправки" in answer
    # Карта старого формата (без окна): честный откат к сумме за всю
    # жизнь — замер есть, свежести у него нет, выдумывать нечестно.
    legacy = AppState(ram=True)
    legacy.slowmap = SlowMap()
    legacy.slowmap._items["старая"] = {
        "всего_с": 5.0, "оборотов": 10, "худший_с": 1.0}
    answer = mind_reply(legacy, "а что у тебя медленно сейчас")
    ok = ok and "«старая»" in answer and "за всю жизнь замеров" in answer
    expect("что медленно: живой срез, старый формат — вся жизнь", ok,
           answer[:80])


def check_program() -> None:
    """Живая программа: указатель в ответе, окно в файле данных."""
    from agi.core.slowmap import SlowMap

    data = isolated_data_dir()
    try:
        done = run_program("привет\n"
                           "что такое марево\n"
                           "марево это туман у воды\n"
                           "как быстро ты самоулучшаешься\n"
                           "что у тебя медленно\n"
                           "выход\n")
        ok = done.returncode == 0
        ok = ok and "Мой следующий оборот петля указала сама" in done.stdout
        ok = ok and "живой беседой" in done.stdout
        ok = ok and "живой срез" in done.stdout  # что медленно — свежее
        # Окно — настоящий файл данных: свежие замеры переживают
        # перезапуск, указатель читается из файла.
        path = Path(data) / "slowmap.json"
        ok = ok and path.exists()
        card = SlowMap(path=path)
        found = card.pointer()
        ok = ok and found is not None and found[2] >= 1
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("живая программа: петля указывает на себя из живой беседы",
           ok, str(found))


def run_all() -> None:
    """Открывает проверки этапа 147 одной функцией (прецедент — этапы)."""
    check_window()
    check_pointer_moves()
    check_loop_answer()
    check_slow_answer()
    check_program()
