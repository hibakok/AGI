# -*- coding: utf-8 -*-
"""Проверки этапа 140 (ступень R20 — шаг 2: тренд меры петли).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage135_check.py — tools/stage139_check.py. Второй шаг ступени
R20 «Рекурсивное самоулучшение» (docs/Лестница AGI.md, этаж 7
«Сингулярность»): мера петли (этап 139 — журнал живых оборотов)
становится ТРЕНДОМ — обороты и путь «от находки до правки» сравниваются
между соседними встречами журнала. Что проверяется:

1. ТРЕНД ЧЕСТЕН: меньше двух встреч с оборотами — тишина (направление
   из одной точки не выводится), ответ при одной встрече — честная
   строка «сравнивать не с чем», не выдумка;
2. РОСТ ОБОРОТОВ: «стало больше / стало меньше / столько же» по двум
   последним встречам; живая встреча (метка текущего запуска) честно
   помечается «уже» / «пока», незаконченное не выдаётся за итог;
3. ПУТЬ ПЕТЛИ: «быстрее / медленнее / прежний» по среднему возрасту
   «от находки до правки»; возраст известен не везде — строка пути
   молчит, сравнение без выдумки; живая встреча — «пока быстрее»;
4. ВОПРОС ЖИВЫМ МЫШЛЕНИЕМ: «как быстро ты самоулучшаешься» после живого
   оборота несёт тренд (живая встреча против прошлой), в том числе
   путь с возрастом (петля цели, поставлена — закрыта);
5. ЖИВАЯ ПРОГРАММА: сквозные запуски «python -m agi» — журнал
   data/loopmeter.json с прошлыми встречами отвечает трендом:
   одна встреча — честная строка; живая против прошлой — «в эту …
   в прошлую»; обе прошедшие — «в последнюю … в предыдущую»
   (журнал подготовлен файлом, встречи разных дней — детерминизм
   без снов на границе секунд).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from checklib import expect, mind_reply, repl_turn


def check_trend_honest() -> None:
    """Тренд честен: меньше двух встреч — тишина, одна — честная строка."""
    from agi.core import looptrend
    from agi.core.loopmeter import LoopMeter
    from agi.core.state import AppState
    from checklib import mind_reply

    # Нет оборотов — нет тренда (и ответ прежний: «не замкнулась»).
    bare = LoopMeter()
    ok = looptrend.trend(bare) == []
    # Одна встреча с оборотами — направления из одной точки нет.
    one = LoopMeter()
    one._turns.append(["01.12.2026 10:00:00", "знание", "риф — 1 зона", 0.0])
    ok = ok and looptrend.trend(one) == []
    # Ответ при одной встрече — честная строка, не тишина и не выдумка.
    state = AppState(ram=True)
    state.loopmeter._turns.append(
        ["01.12.2026 10:00:00", "знание", "риф — 1 зона", 0.0])
    answer = mind_reply(state, "как быстро ты самоулучшаешься")
    ok = ok and "не с чем" in answer and "тренд родится со второй" in answer
    expect("тренд петли: честен", ok,
           "одна встреча — тишина тренда и честная строка в ответе")


def check_trend_growth() -> None:
    """Рост оборотов: вердикты по числу, живая встреча — «уже»/«пока»."""
    from agi.core import looptrend
    from agi.core.loopmeter import LoopMeter

    def meter_with(turns):
        """Журнал с готовыми оборотами (читается, не пишется)."""
        one = LoopMeter()
        one._turns = [list(item) for item in turns]
        return one

    # Две прошедшие встречи: рост и падение числа оборотов.
    grew = meter_with([["м1", "знание", "а", 0.0],
                       ["м2", "знание", "б", 0.0],
                       ["м2", "знание", "в", 0.0]])
    lines = " ".join(looptrend.trend(grew))
    ok = ("в последнюю встречу — 2 оборота" in lines
          and "в предыдущую — 1" in lines and "стало больше" in lines)
    fell = meter_with([["м1", "знание", "а", 0.0],
                       ["м1", "знание", "б", 0.0],
                       ["м2", "знание", "в", 0.0]])
    lines_fell = " ".join(looptrend.trend(fell))
    ok = ok and "стало меньше" in lines_fell and "столько же" not in lines_fell
    same = meter_with([["м1", "знание", "а", 0.0],
                       ["м2", "знание", "б", 0.0]])
    ok = ok and "столько же" in " ".join(looptrend.trend(same))
    # Живая встреча — метка текущего запуска: «уже» / «пока», не итог.
    live = LoopMeter()
    now = live.current_meet()
    ahead = meter_with([["м1", "знание", "а", 0.0],
                        [now, "знание", "б", 0.0],
                        [now, "знание", "в", 0.0]])
    ok = ok and "уже больше" in " ".join(looptrend.trend(ahead))
    behind = meter_with([["м1", "знание", "а", 0.0],
                         ["м1", "знание", "б", 0.0],
                         [now, "знание", "в", 0.0]])
    ok = ok and "пока меньше" in " ".join(looptrend.trend(behind))
    expect("тренд петли: рост оборотов", ok,
           "стало больше/меньше/столько же; живая — уже/пока")


def check_trend_age() -> None:
    """Путь петли: вердикты по возрасту, неизвестное не сравнивается."""
    from agi.core import looptrend
    from agi.core.loopmeter import LoopMeter

    def meter_with(turns):
        one = LoopMeter()
        one._turns = [list(item) for item in turns]
        return one

    # Возрасты известны обеими сторонами: быстрее, медленнее, прежний.
    faster = meter_with([["м1", "цель", "а", 80.0],
                         ["м2", "цель", "б", 40.0]])
    lines = " ".join(looptrend.trend(faster))
    ok = "быстрее" in lines and "медленнее" not in lines
    slower = meter_with([["м1", "цель", "а", 10.0],
                         ["м2", "цель", "б", 20.0]])
    ok = ok and "медленнее" in " ".join(looptrend.trend(slower))
    same = meter_with([["м1", "цель", "а", 30.0],
                       ["м2", "цель", "б", 30.0]])
    ok = ok and "прежний" in " ".join(looptrend.trend(same))
    # Возраст известен не везде — строка пути молчит, сравнение без выдумки.
    gap_late = meter_with([["м1", "цель", "а", 10.0],
                           ["м2", "знание", "б", 0.0]])
    ok = ok and "быстрее" not in " ".join(looptrend.trend(gap_late))
    gap_early = meter_with([["м1", "знание", "а", 0.0],
                            ["м2", "цель", "б", 10.0]])
    ok = ok and "медленнее" not in " ".join(looptrend.trend(gap_early))
    # Живая встреча с возрастом: «пока быстрее», встреча не закончена.
    live = LoopMeter()
    now = live.current_meet()
    ahead = meter_with([["м1", "цель", "а", 80.0],
                        [now, "цель", "б", 1.0]])
    ok = ok and "пока быстрее" in " ".join(looptrend.trend(ahead))
    expect("тренд петли: путь от находки до правки", ok,
           "быстрее/медленнее/прежний; неизвестное молчит; живая — пока")


def check_live_reply_trend() -> None:
    """Вопрос живым мышлением: тренд живой встречи против прошлой."""
    from agi.core.state import AppState
    from checklib import mind_reply, repl_turn

    past = "01.12.2026 10:00:00"
    # Живой оборот знания в этой встрече — против двух оборотов прошлой.
    state = AppState(ram=True)
    state.loopmeter._turns.append([past, "знание", "риф — 1 зона", 0.0])
    state.loopmeter._turns.append([past, "цель", "атолл", 80.0])
    repl_turn("что такое коралл", state)
    repl_turn("коралл это морской полип", state)
    answer = mind_reply(state, "а как быстро ты самоулучшаешься сейчас")
    ok = "в эту встречу" in answer and "в прошлую" in answer
    ok = ok and "пока меньше" in answer  # живая ещё коротка — честно «пока»
    # Этап 145 (R20 — шаг 3): оборот знания несёт возраст (зона рождена
    # и закрыта живой встречей) — путь живой встречи сравнивается
    # честно: <1 с против 80 с прошлой — «пока быстрее».
    ok = ok and "пока быстрее" in answer
    # Живая петля цели: поставлена и закрыта — возраст есть, путь честен.
    state2 = AppState(ram=True)
    state2.loopmeter._turns.append([past, "цель", "риф", 80.0])
    ok = ok and state2.owngoals.set_goal("коралл", 2)
    from agi.core import mind

    mind.think("коралл это морской полип", state2)
    closed = state2.owngoals.close_learned(state2.memory)
    ok = ok and closed == ["коралл"]
    answer2 = mind_reply(state2, "как быстро ты самоулучшаешься")
    ok = ok and "в эту встречу" in answer2 and "пока быстрее" in answer2
    expect("тренд петли: вопрос живым мышлением", ok,
           "живая встреча против прошлой, путь с возрастом — «пока»")


def check_live_program_trend() -> None:
    """Живая программа: тренд из файла журнала, три формы честности."""
    from checklib import isolated_data_dir, run_program

    # AGI_DATA направляет программу в изолированную папку (checklib).
    data = isolated_data_dir()
    try:
        # Одна встреча (оборот живой, файла журнала не было): честная строка.
        first = run_program(
            "что такое коралл\nкоралл это морской полип\nкак быстро ты "
            "самоулучшаешься\nвыход\n").stdout
        ok = "не с чем" in first and "тренд родится со второй" in first
        # Живая встреча против прошлой: журнал прошлого подготовлен файлом
        # (встречи разных дней — детерминизм без снов на границе секунд);
        # слово свежее («риф»): «коралл» уже выучен первой встречей —
        # повторное знание оборота не рождает, живая встреча обязана
        # замкнуть свою петлю по-настоящему.
        path = Path(data) / "loopmeter.json"
        path.write_text(json.dumps(
            {"цели": {}, "зоны": 1,
             "обороты": [["01.12.2026 10:00:00", "знание", "риф — 1 зона",
                          0.0]]}, ensure_ascii=False), encoding="utf-8")
        second = run_program(
            "что такое риф\nриф это скала в море\nкак быстро ты "
            "самоулучшаешься\nвыход\n").stdout
        ok = ok and "в эту встречу — 1 оборот" in second
        ok = ok and "в прошлую — 1" in second and "столько же" in second
        # Обе встречи прошедшие: сравнение соседних записей журнала.
        path.write_text(json.dumps(
            {"цели": {}, "зоны": 3,
             "обороты": [["01.12.2026 10:00:00", "знание", "риф — 2 зоны",
                          0.0],
                         ["02.12.2026 11:00:00", "цель", "атолл", 80.0],
                         ["02.12.2026 11:00:00", "знание", "1 зона", 0.0]]},
            ensure_ascii=False), encoding="utf-8")
        third = run_program(
            "как быстро ты самоулучшаешься\nвыход\n").stdout
        ok = ok and "в последнюю встречу — 2 оборота" in third
        ok = ok and "в предыдущую — 1" in third and "стало больше" in third
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("тренд петли: живая программа", ok,
           "одна встреча честна; живая и прошедшие — из файла журнала")


def run_all() -> None:
    """Открывает проверки этапа 140 одной функцией (прецедент — этапы)."""
    check_trend_honest()
    check_trend_growth()
    check_trend_age()
    check_live_reply_trend()
    check_live_program_trend()
