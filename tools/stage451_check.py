#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 451 (хронология эпизодов: рассказ в порядке встречи).

КОРНЕВАЯ ЛОГИКА ЭТАПА (акт критического анализа сессии 245 —
Наработки/СЕССИЯ_245/РАЗМЫШЛЕНИЯ_АКТ1/2.md): этап 450 взял рассказ
из прямых цитат, но собирал события героя АЛФАВИТОМ ключей памяти —
порядок записи фраз не хранился НИГДЕ (dict памяти, json с
sort_keys=True — файл всегда алфавит; живой замер ДО кода — tools/
probe451_before.py: «устала -> засмеялась» пересказывалась как
«засмеялась -> устала», сюжет перевёрнут; после рестарта — то же).
Повествование без порядка событий — куча фактов, а не сюжет.
Лечение — субстрат, не симптом: НОМЕР ВСТРЕЧИ у записи памяти
(этап 49 вида — тот же прецедент эволюции формата): set_fact
штампует целое число каждой не-факт записи («порядок» в данных),
факт пользователя — строка, формат человека не меняется;
storylisten.episodes сортирует события героя по номерам (0 —
старый файл — честно старше пронумерованных).

Проверяется (окно этапа — ВКЛАД ЭТАПА по правилу 449):

1. ГЛАВНОЕ: рассказ живым оборотом пересказывает события В ПОРЯДКЕ
   ВСТРЕЧИ (контрастная пара: алфавит между фразами обратен
   порядку встречи).
2. ПЕРЕЗАПУСК: номер переживает рестарт (файловое состояние
   умирает и пересоздаётся — порядок жив, «порядок» в данных).
3. СУБСТРАТ: order_of читает номера (нет записи — 0; перезапись
   не-факта — новый номер; факт — номера нет); формат честен:
   старый файл без «порядок» читается (0), чужое значение — 0.
4. ГЕЙТЫ 450 ЖИВЫ: незнакомец — молчание ветви; один факт — не
   история; повтор фразы не перезаписывается; детерминированность
   (два прогона — один итог дословно).
5. МАРКЕРЫ: слова окна не в чужих проверках/коде ума.
6. ПОТОЛКИ: модули этапа <= 500 строк методики.

Запускается:  python tools/selfcheck.py --stages 451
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
MARKERS = ("мару устала", "мару засмеялась")

# История с контрастом «алфавит != порядок встречи» (та же, что в
# probe451_before.py — один материал с пробой этапа, прецедент 450).
STORY = [
    "мару это девочка",
    "мару устала",
    "мару засмеялась",
]

HERO_ASK = "расскажи историю про мару"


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


def _order(reply: str, first: str, second: str) -> bool:
    """Правда ли, что first в ответе раньше second (валюта окна)."""
    low = reply.lower()
    one = low.find(first)
    two = low.find(second)
    return one != -1 and two != -1 and one < two


def check_markers_new() -> None:
    """Сцена 0: маркеры окна живут в своей зоне батарей (правило 449)."""
    from tools import exam_facts

    # ЭТАП 452 (перегон за фактом, прецедент 424): история пробы
    # («мару устала» -> «мару засмеялась») — МАТЕРИАЛ семьи этапов
    # 451/452 (хронология и вопросы порядка меряют одни события —
    # «один материал с пробой этапа», прецедент 450). Сиблинг
    # stage452_check легитимно держит ту же историю — зона стены
    # дополнена: утечки нет, есть общая батарея семьи.
    hits = exam_facts.marker_leaks(
        MARKERS, skip=("stage451_check.py", "stage452_check.py"))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))


def check_substrate() -> None:
    """Сцена 1: номер встречи — запись, чтение, формат, рестарт."""
    import json
    import tempfile

    from agi.core import factkind
    from agi.core.memory import Memory

    folder = tempfile.mkdtemp(prefix="agi_stage451s_")
    path = os.path.join(folder, "memory.json")
    try:
        memory = Memory(path=path)
        memory.set_fact("мару устала", "устала", factkind.TALK)
        memory.set_fact("мару засмеялась", "засмеялась", factkind.TALK)
        memory.set_fact("москва", "столица россии")
        expect("субстрат: первый услышанный — меньший номер",
               memory.order_of("мару устала") == 1
               and memory.order_of("мару засмеялась") == 2,
               "{}, {}".format(memory.order_of("мару устала"),
                               memory.order_of("мару засмеялась")))
        expect("субстрат: факт пользователя — номера нет",
               memory.order_of("москва") == 0,
               str(memory.order_of("москва")))
        raw = json.loads(open(path, encoding="utf-8").read())
        expect("субстрат: «порядок» в данных у не-факта",
               raw["мару устала"] == {"вид": "из разговора",
                                      "значение": "устала", "порядок": 1},
               str(raw.get("мару устала")))
        # Рестарт: номера читаются из файла, новые — старше старых.
        again = Memory(path=path)
        expect("субстрат: рестарт не рвёт номера",
               again.order_of("мару устала") == 1
               and again.order_of("мару засмеялась") == 2, "")
        again.set_fact("мару улыбнулась", "улыбнулась", factkind.TALK)
        expect("субстрат: новый номер старше рестарта",
               again.order_of("мару улыбнулась") == 3,
               str(again.order_of("мару улыбнулась")))
        # Перезапись не-факта — новый номер (последний раз услышана).
        again.set_fact("мару устала", "устала снова", factkind.TALK)
        expect("субстрат: перезапись перештамповывает номер",
               again.order_of("мару устала") == 4
               and again.get_fact("мару устала") == "устала снова", "")
        # Формат честен: старый файл без «порядок» — номер 0.
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(
                {"мару устала": {"вид": "из разговора",
                                 "значение": "устала"}},
                ensure_ascii=False))
        legacy = Memory(path=path)
        expect("субстрат: старый файл без порядка — 0",
               legacy.order_of("мару устала") == 0, "")
        # Чужое значение «порядок» — честный 0, не слом.
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(
                {"мару устала": {"вид": "из разговора",
                                 "значение": "устала",
                                 "порядок": "мусор"}},
                ensure_ascii=False))
        alien = Memory(path=path)
        expect("субстрат: чужой порядок — честный 0",
               alien.order_of("мару устала") == 0, "")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_story_chrono() -> None:
    """Сцена 2: рассказ в порядке встречи + рестарт + гейты 450."""
    saved = os.environ.get("AGI_DATA")
    folder = None
    try:
        folder = os.path.join(os.environ.get("AGI_DATA", "/tmp"),
                              "_stage451_live")
        os.environ["AGI_DATA"] = folder

        def _run() -> str:
            state = _fresh_state()
            _teach_story(state)
            return _flat(repl_turn(HERO_ASK, state))

        first = _run()
        second = _run()
        expect("хронология: устала раньше засмеялась (живой оборот)",
               _order(first, "устала", "засмеялась"), first[:160])
        expect("детерминированность: два прогона — один итог",
               first == second)
        # Рестарт: файловое состояние умирает и пересоздаётся —
        # порядок жив только субстратом (номера в файле).
        from agi.core.state import AppState

        boot = AppState(ram=False)
        _teach_story(boot)
        del boot
        again = AppState(ram=False)
        reply = _flat(repl_turn(HERO_ASK, again))
        expect("хронология: рестарт не рвёт порядок рассказа",
               _order(reply, "устала", "засмеялась"), reply[:160])
        # Гейты 450 живы (гейт полноты — один факт не история;
        # незнакомец — молчание ветви, без выдумки).
        single = _fresh_state()
        repl_turn("мару это девочка", single)
        one_fact = _flat(repl_turn(HERO_ASK, single))
        expect("гейт полноты: один факт — не рассказ",
               "рассказ из разговора" not in one_fact.lower(),
               one_fact[:160])
        stranger = _fresh_state()
        _teach_story(stranger)
        alien_reply = _flat(repl_turn(
            "расскажи историю про зинбуля", stranger))
        expect("гейт честности: незнакомец — без выдумки",
               "устала" not in alien_reply.lower()
               and "засмеялась" not in alien_reply.lower(),
               alien_reply[:160])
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
    for name in ("memory.py", "storylisten.py", "storytell.py"):
        path = core / name
        lines = path.read_text(encoding="utf-8").splitlines()
        expect("потолок: {} <= 500 строк".format(name),
               len(lines) <= 500, "сейчас {}".format(len(lines)))
    own = Path(__file__).resolve().read_text(encoding="utf-8")
    expect("потолок: окно этапа <= 500 строк",
           len(own.splitlines()) <= 500,
           "сейчас {}".format(len(own.splitlines())))


def run_all() -> None:
    """Окно этапа 451: все сцены одним прогоном."""
    check_markers_new()
    check_substrate()
    check_story_chrono()
    check_line_caps()
    print("Окно этапа 451: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
