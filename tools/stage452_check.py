#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 452 (вопросы порядка: начало и конец истории).

КОРНЕВАЯ ЛОГИКА ЭТАПА (АКТ5 сессии 245 — Наработки/СЕССИЯ_245/
РАЗМЫШЛЕНИЯ_АКТ5.md): хронология (этап 451) взяла субстрат — номера
встреч у записей памяти, но вопрос о порядке был недоступен
пользователю: «с чего началась история мару» получал МЕТА-РАЗБОР
своих знаний (карта снята сценой В пробы 451, живой замер ДО кода —
tools/probe452_before.py: сцены А/Б КРАСНЫЕ — начало/конец не
называются). Лечение — та же ветвь «рассказ» (монтаж 450 не
тронут): чистый предикат order_request (обороты «с чего началась
история X» / «чем закончилась история X») + ответ ПРЯМОЙ ЦИТАТОЙ
первого/последнего события героя (storylisten.episodes уже
хронологичен — этап 451). Гейты те же: 2+ события (одно — не
история), незнакомец — молчание (без выдуманного «начального
факта» из определения).

Проверяется (окно этапа — ВКЛАД ЭТАПА по правилу 449):

1. ГЛАВНОЕ: вопросы порядка живым оборотом — начало и конец
   названы первыми/последними событиями, БЕЗ мета-разбора.
2. ГЕЙТЫ: незнакомец — молчание (без выдумки); герой с одним
   событием/определением — история не началась (молчание,
   «начальный факт» из тройки НЕ выдумывается).
3. РАЗБОР: order_request знает оба края и обороты с «её»;
   чужие фразы («что началось», «расскажи историю про X») — None.
4. ИЗОЛЯЦИЯ + ДЕТЕРМИНИРОВАННОСТЬ: своё ОЗУ-состояние, временная
   папка AGI_DATA (снимается), два прогона — один итог.
5. МАРКЕРЫ: слова окна не в чужих проверках/коде ума.
6. ПОТОЛКИ: модули этапа <= 500 строк методики.

Запускается:  python tools/selfcheck.py --stages 452
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Слова-маркеры окна (не из экзамена и не из чужих проверок).
MARKERS = ("с чего началась история", "чем закончилась история")

# История пробы (тот же материал, что probe452_before.py —
# прецедент замороженных батарей: один материал с пробой этапа).
STORY = [
    "мару это девочка",
    "мару устала",
    "мару засмеялась",
]

META_WORDS = ("я знаю", "не знаю", "нейро-модель", "догадка",
              "встречаемость", "вывод, не факт")


def _fresh_state():
    """Своё ОЗУ-состояние (изоляция проверок, прецедент 450)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach_story(state) -> None:
    """Выучить историю живым оборотом (те же реплики пробы)."""
    for phrase in STORY:
        repl_turn(phrase, state)


def _flat(reply) -> str:
    return " ".join(str(reply).split())


def _is_meta(reply: str) -> bool:
    low = reply.lower()
    return any(word in low for word in META_WORDS)


def check_markers_new() -> None:
    """Сцена 0: маркеры окна живут в своей зоне батарей (правило 449)."""
    from tools import exam_facts

    # probe452_before.py — проба этапа (утечкой не является,
    # прецедент probe444); stage451_check — сиблинг материала
    # (история пробы общая, гейтами окон 451/452 не пересекается).
    hits = exam_facts.marker_leaks(MARKERS, skip=("stage452_check.py",))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))


def check_order_request() -> None:
    """Сцена 1: разбор вопросов порядка — один источник правды."""
    from agi.core import storytell

    expect("разбор: начало истории",
           storytell.order_request("с чего началась история мару")
           == ("мару", "начало"))
    expect("разбор: конец истории",
           storytell.order_request("чем закончилась история мару")
           == ("мару", "конец"))
    expect("разбор: оборот с «её»",
           storytell.order_request("чем закончилась её история")
           is None)  # герой пуст — не вопрос о герое
    expect("разбор: просьба истории — НЕ вопрос порядка",
           storytell.order_request("расскажи историю про мару") is None)
    expect("разбор: чужая фраза — None",
           storytell.order_request("что началось утром") is None)


def check_live_edges() -> None:
    """Сцена 2: вопросы порядка живым оборотом + гейты + рестарт."""
    saved = os.environ.get("AGI_DATA")
    folder = None
    try:
        folder = os.path.join(os.environ.get("AGI_DATA", "/tmp"),
                              "_stage452_live")
        os.environ["AGI_DATA"] = folder

        def _run(ask: str) -> str:
            state = _fresh_state()
            _teach_story(state)
            return _flat(repl_turn(ask, state))

        begin = _run("с чего началась история мару")
        end = _run("чем закончилась история мару")
        expect("начало: первое событие названо",
               "устала" in begin.lower()
               and "засмеялась" not in begin.lower()
               and not _is_meta(begin), begin[:160])
        expect("конец: последнее событие названо",
               "засмеялась" in end.lower()
               and "устала" not in end.lower()
               and not _is_meta(end), end[:160])
        # Детерминированность: два прогона — один итог.
        expect("детерминированность: два прогона — один итог",
               begin == _run("с чего началась история мару"))
        # Гейт незнакомца: выдумки нет.
        stranger = _run("с чего началась история зинбуля")
        expect("гейт честности: незнакомец — без выдумки",
               "устала" not in stranger.lower()
               and "засмеялась" not in stranger.lower(),
               stranger[:160])
        # Гейт полноты: герой с одним событием/определением —
        # история не началась, «начальный факт» не выдумывается.
        single = _fresh_state()
        repl_turn("зуля это птица", single)
        one = _flat(repl_turn("с чего началась история зуля", single))
        expect("гейт полноты: определение — не начало истории",
               "началась с" not in one.lower(), one[:160])
        # Рестарт: порядок жив субстратом (номера в файле, этап 451).
        from agi.core.state import AppState

        boot = AppState(ram=False)
        _teach_story(boot)
        del boot
        again = AppState(ram=False)
        reply = _flat(repl_turn("с чего началась история мару", again))
        expect("рестарт: начало истории живо после рестарта",
               "устала" in reply.lower()
               and "засмеялась" not in reply.lower(),
               reply[:160])
    finally:
        if folder is not None:
            shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved


def check_line_caps() -> None:
    """Сцена 3: потолки строк методики (модули не перерастают)."""
    core = Path(__file__).resolve().parent.parent / "agi" / "core"
    for name, cap in (("storylisten.py", 500), ("storytell.py", 500)):
        path = core / name
        lines = path.read_text(encoding="utf-8").splitlines()
        expect("потолок: {} <= {} строк".format(name, cap),
               len(lines) <= cap, "сейчас {}".format(len(lines)))
    own = Path(__file__).resolve().read_text(encoding="utf-8")
    expect("потолок: окно этапа <= 500 строк",
           len(own.splitlines()) <= 500,
           "сейчас {}".format(len(own.splitlines())))


def run_all() -> None:
    """Окно этапа 452: все сцены одним прогоном."""
    check_markers_new()
    check_order_request()
    check_live_edges()
    check_line_caps()
    print("Окно этапа 452: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
