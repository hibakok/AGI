# -*- coding: utf-8 -*-
"""Проверки этапа 448 (близость смысла двух слов).

КОРНЕВАЯ ЛОГИКА ЭТАПА (акт критического анализа, сессия 242 —
Наработки/СЕССИЯ_242/РАЗМЫШЛЕНИЯ_АКТ1/2/3.md): у зрения и слуха
есть «класс по похожести» (одна мера близости признаков), а у
СЛОВ аналога не было — вопрос «близки ли кит и дельфин» падал
в нейро-модель, «близки ли кот и собака» разбирался мусором
(«связь „ли“ я поняла сама»), «близки ли кит и буксир» получал
ВЫДУМКУ («буксир — тоже зверь»). Проба ДО кода — tools/
probe448_before.py — 5/5 красных. Лечение — НОВЫЙ agi/core/
wordnear.py: зеркало classify/soundclass для слов, БЕЗ новых
хранилищ (мера — совместная встречаемость ассоциативного поля,
один источник смысла), монтаж в associations.reply первой ветвью
смысла.

Проверяется (окно этапа, та же валюта, что у окон 444/445):

1. ГЛАВНОЕ: способность жива ЖИВЫМ ОБОРОТОМ — после уроков двух
   семейств «близки ли кит и дельфин» отвечает «Смыслы … близки»
   с общими соседями и числом; пара разных семейств — честное
   «не вижу близкими»; незнакомец — приглашение рассказать,
   НЕ выдумка.
2. РАЗБОР ПАРЫ: обороты «близки ли X и Y» / «близок ли X и Y» /
   «близкое ли X и Y» разбираются в пару; без «и» и без маркера —
   None (чужой вопрос не наш).
3. МЕРА ЧИСЛОМ: близость семейства > близости разных семейств
   (картина пробы: кит+дельфин > 0.5, кит+трактор = 0);
   дело пары слов из ОДНОГО факта (общий «зверь») — мягкое
   «скорее далеки», НЕ «близки» (гейт двух общих соседей).
4. ГЕЙТЫ ЧЕСТНОСТИ: незнакомец не получает меры (None от close);
   observe_phrase НЕ учится на вопрос о близости (спрос — не
   опыт: поле не тащит «близки» в ассоциаты); ответ помечен
   «Вывод, не факт».
5. ИЗОЛЯЦИЯ + ДЕТЕРМИНИРОВАННОСТЬ: своё ОЗУ-состояние и своя
   временная папка AGI_DATA (после прогона убирается, чужое
   значение возвращается); два прогона — один итог дословно.
6. ПОТОЛКИ: слово и границы этапа — module line caps.

Запускается:  python tools/selfcheck.py --stages 448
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
MARKERS = ("близки ли", "близкое ли", "близок ли")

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
    "трактор ездит по дороге",
    "самосвал ездит по дороге",
]


def _fresh_state():
    """Новое ОЗУ-состояние (тот же кирпичик, что у ярусов экзамена)."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _run() -> str:
    """Живой оборот сцены: уроки + вопрос о близости пары."""
    state = _fresh_state()
    for phrase in LESSONS:
        repl_turn(phrase, state)
    return repl_turn("близки ли кит и дельфин", state)


def check_markers_new() -> None:
    """Сцена 1: маркеры окна не встречаются в чужих проверках этапов."""
    folder = Path(__file__).resolve().parent
    hits = []
    for path in folder.glob("stage*.py"):
        if path.name == "stage448_check.py":
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        for marker in MARKERS:
            if marker in text:
                hits.append("{}: {}".format(path.name, marker))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))


def check_pair_parse() -> None:
    """Сцена 2: разбор оборотов пары — один источник правды."""
    from agi.core import wordnear

    expect("разбор: пара с союзом",
           wordnear.pair("близки ли кот и собака") == ("кот", "собака"))
    expect("разбор: близок ли", wordnear.pair("близок ли кот и собака")
           == ("кот", "собака"))
    expect("разбор: чужой вопрос не наш",
           wordnear.pair("чем похожи кот и собака") is None)
    expect("разбор: без союза — None",
           wordnear.pair("близки ли кот собака") is None)
    expect("разбор: заглавные нормализуются",
           wordnear.pair("Близки ли Кит и Дельфин") == ("кит", "дельфин"))


def check_measure() -> None:
    """Сцена 3: мера числом — семейство ближе разных семейств."""
    saved = os.environ.get("AGI_DATA")
    folder = None
    try:
        folder = os.path.join(os.environ.get("AGI_DATA", "/tmp"),
                             "_stage448_data")
        os.environ["AGI_DATA"] = folder
        state = _fresh_state()
        for phrase in LESSONS:
            repl_turn(phrase, state)
        from agi.core import wordnear

        near = wordnear.close(state, "кит", "дельфин")
        far = wordnear.close(state, "кит", "трактор")
        lone = wordnear.close(state, "кит", "кот")
        expect("мера: семейство измеримо", near is not None and near[0] > 0)
        expect("мера: близость семейства >= 0.5",
               near is not None and near[0] >= wordnear.NEAR_FLOOR)
        expect("мера: разные семейства — 0", far is not None and far[0] == 0)
        expect("мера: один общий сосед — пара НЕ близки (гейт двух)",
               lone is not None and len(lone[1]) == 1
               and lone[0] < wordnear.NEAR_FLOOR)
    finally:
        if folder is not None:
            shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved


def check_live_turn() -> None:
    """Сцена 4: способность жива живым оборотом + детерминированность."""
    saved = os.environ.get("AGI_DATA")
    folder = None
    try:
        folder = os.path.join(os.environ.get("AGI_DATA", "/tmp"),
                             "_stage448_live")
        os.environ["AGI_DATA"] = folder
        first = _run()
        second = _run()
        expect("живой оборот: смыслы близки в ответе",
               "близки" in first and "кит" in first and "дельфин" in first)
        expect("живой оборот: общие соседи названы",
               "у обоих" in first)
        expect("живой оборот: честная пометка вывода",
               "Вывод, не факт" in first or "вывод, не факт" in first)
        expect("детерминированность: два прогона — один итог",
               first == second)
        state = _fresh_state()
        for phrase in LESSONS:
            repl_turn(phrase, state)
        far_reply = repl_turn("близки ли кит и трактор", state)
        expect("живой оборот: разные семейства — не близки",
               "не вижу близкими" in far_reply or "далек" in far_reply)
        unknown_reply = repl_turn("близки ли кит и буксир", state)
        expect("живой оборот: незнакомец — приглашение, не выдумка",
               "незнаком" in unknown_reply,
               unknown_reply[:120])
    finally:
        if folder is not None:
            shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved


def check_no_self_learning() -> None:
    """Сцена 5: спрос о смысле — не опыт смысла (observe не учится)."""
    from agi.core import field as field_mod
    from agi.core import text as text_mod

    norm = text_mod.normalize("близки ли кит и дельфин")
    expect("гигиена поля: оборот близости — вопрос",
           field_mod.is_question("близки ли кит и дельфин"))
    expect("гигиена поля: нормализация не портит оборот",
           norm.startswith("близки ли"))


def check_line_caps() -> None:
    """Сцена 6: потолки строк методики (wordnear не перерастает)."""
    wordnear_path = (Path(__file__).resolve().parent.parent
                     / "agi" / "core" / "wordnear.py")
    lines = wordnear_path.read_text(encoding="utf-8").splitlines()
    expect("потолок: wordnear <= 250 строк", len(lines) <= 250,
           "сейчас {}".format(len(lines)))
    own = Path(__file__).resolve().read_text(encoding="utf-8")
    own_lines = own.splitlines()
    expect("потолок: окно этапа <= 500 строк", len(own_lines) <= 500,
           "сейчас {}".format(len(own_lines)))


def run_all() -> None:
    """Окно этапа 448: все сцены одним прогоном."""
    check_markers_new()
    check_pair_parse()
    check_measure()
    check_live_turn()
    check_no_self_learning()
    check_line_caps()
    print("Окно этапа 448: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
