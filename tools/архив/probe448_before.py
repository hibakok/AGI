#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАМЕР 448 (ДО кода) — есть ли у Агни мера близости СМЫСЛА слов.

Гипотеза фронта: у зрения и слуха есть «класс по похожести» (одна мера
близости признаков), а у СЛОВ — аналога нет: смысл «кит» и «дельфин»
ближе, чем «кит» и «трактор», но ни одна ветвь этого не меряет. Аналогия
живёт только точным графом «X это Y», перенос — только одинаковыми
классами. Векторной меры смысла нет.

Замер живым оборотом (repl_turn, AppState(ram=True), изоляция AGI_DATA):

СЦЕНА А (учим два «семейства» из 8 фактов):
  звери: кит, дельфин, кот, собака («это зверь», «живёт в воде»…)
  техника: трактор, самосвал, автобус, мотоцикл («это техника»…)
ВОПРОС 1: «близки ли кит и дельфин» — ждём честную близость/вывод.
ВОПРОС 2: «близки ли кит и трактор» — противоположное семейство.
ВОПРОС 3: «близки ли кот и собака» — третье семейство внутри класса.
ВОПРОС 4 (гейт честности): «близки ли кит и мотоцикл» — дальняя пара.
ВОПРОС 5 (гейт незнакомца): «близки ли кит и буксир» — слова нет
  в опыте — честное молчание, НЕ выдумка близости.

Медицина ДО лекарства: сколько вопросов сегодня падают в запасной ответ
(«не понял»/таблица умений) — та же валюта, что у пробы 447 (слух).
Красные = карта слепоты: у слов нет меры смысла.
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))


def _fresh_state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _teach(state, lessons):
    from checklib import repl_turn

    for phrase in lessons:
        repl_turn(phrase, state)


LESSONS = [
    "кит это зверь",
    "дельфин это зверь",
    "кот это зверь",
    "собака это зверь",
    "кит живёт в воде",
    "дельфин живёт в воде",
    "кот любит рыбу",
    "собака любит рыбу",
    "кот живёт в доме",
    "собака живёт в доме",
    "трактор это техника",
    "самосвал это техника",
    "автобус это техника",
    "мотоцикл это техника",
    "трактор ездит по дороге",
    "автобус ездит по дороге",
    "мотоцикл ездит по дороге",
]

QUESTIONS = [
    ("близки ли кит и дельфин", "near"),
    ("близки ли кит и трактор", "far"),
    ("близки ли кот и собака", "near"),
    ("близки ли кит и мотоцикл", "far"),
    ("близки ли кит и буксир", "unknown"),
]


def main() -> None:
    saved = os.environ.get("AGI_DATA")
    folder = os.environ.pop("AGI_DATA", None)
    if folder is not None:
        shutil.rmtree(folder, ignore_errors=True)
    os.environ["AGI_DATA"] = str(ROOT / "tools" / "_probe448_data")
    try:
        state = _fresh_state()
        _teach(state, LESSONS)
        print("— уроки даны ({} реплик)".format(len(LESSONS)))
        near_hit = far_hit = silence_hit = 0
        for question, kind in QUESTIONS:
            from checklib import repl_turn

            reply = repl_turn(question, state)
            has_near = ("близки" in reply or "близос" in reply or "похож" in reply)
            has_far = ("далек" in reply or "не вижу близкими" in reply
                       or "разные" in reply or "различ" in reply
                       or "не вижу, чем" in reply or "общего только" in reply)
            silent = ("не понял" in reply or "не знаю" in reply
                      or "не понял" in reply or "умени" in reply
                      or "Не знаю" in reply or "не могу" in reply)
            verdict = ""
            if kind == "near" and has_near:
                near_hit += 1
                verdict = "есть близость"
            elif kind == "far" and (has_far or silent):
                far_hit += 1
                verdict = "дальность/молчание"
            elif kind == "unknown" and silent:
                silence_hit += 1
                verdict = "честное молчание"
            print("[{}] {:38} -> {}".format(
                "OK" if verdict else "RED", question, reply[:90].replace("\n", " | ")))
            if not verdict:
                print("      ({}) — карта слепоты".format(kind))
    finally:
        current = os.environ.get("AGI_DATA")
        if current and current.endswith("_probe448_data"):
            shutil.rmtree(current, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
    print()
    print("ИТОГ: близость внутри семейства {}/2, дальность {},".format(
        near_hit, far_hit))
    print("      незнакомец {}/1 (честное молчание).".format(silence_hit))


if __name__ == "__main__":
    main()
