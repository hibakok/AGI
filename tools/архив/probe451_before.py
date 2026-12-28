#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАМЕР 451 (ДО кода) — хронология эпизодов: рассказ в порядке встречи.

Фронт «порождение длинной речи», вторая половина (этап 450 взял
рассказ из прямых цитат; остаток — ХРОНОЛОГИЯ): storytell собирает
события героя по storylisten.episodes, а тот сканит Memory.items() —
АЛФАВИТ ключей. Порядок записи фраз в памяти не хранится НИГДЕ
(dict памяти, json sort_keys=True, журнал свежих фактов — ОЗУ),
поэтому рассказ пересказывает события в алфавитном порядке, а не
в порядке встречи: история «устала -> засмеялась» звучит как
«засмеялась -> устала». Повествование без порядка событий — куча
фактов, а не сюжет.

Замер живым оборотом (repl_turn, изоляция):

СЦЕНА А (порядок в рассказе): учим «мару это девочка», «мару
устала», «мару засмеялась» (два ЭПИЗОДА — хвосты-глаголы без
дополнения, дорога этапа 450). Алфавит ключей: «мару засмеялась»
< «мару устала» — то есть ДО лечения рассказ обязан выдать
«засмеялась» РАНЬШЕ «устала», перевернув сюжет. Ждём обратное:
«устала» раньше «засмеялась».

СЦЕНА Б (перезапуск): файловое состояние (AGI_DATA-папка), та же
история; состояние пересоздаётся (реальный рестарт программы) —
порядок обязан жить и после перезапуска. ДО лечения: алфавит
(номер не переживает рестарт — его просто нет).

СЦЕНА В (карта для следующего фронта, НЕ рана 451): «с чего
началась история мару» и «чем закончилась история мару» — живой
замер сегодняшнего поведения (материал этапа 452 «вопросы
порядка»: субстрат — номера встреч — появится этим этапом).
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # место в tools/
if not (ROOT / "agi").is_dir():  # черновик лежит в Наработках/СЕССИЯ_N/
    ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import repl_turn  # noqa: E402

# История с контрастом «алфавит != порядок встречи» (маркеры не из
# экзамена и не из батарей окон — правило новизны): «мару устала»
# сказана ПЕРВОЙ, но алфавит ставит «засмеялась» раньше.
STORY = [
    "мару это девочка",
    "мару устала",
    "мару засмеялась",
]

HERO_ASK = "расскажи историю про мару"


def _flat(reply) -> str:
    return " ".join(str(reply).split())


def scene_order_in_story() -> None:
    """Сцена А: порядок событий в рассказе — порядок встречи."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    for phrase in STORY:
        repl_turn(phrase, state)
    reply = _flat(repl_turn(HERO_ASK, state))
    low = reply.lower()
    tired = low.find("устала")
    laughed = low.find("засмеялась")
    right_order = tired != -1 and laughed != -1 and tired < laughed
    print("СЦЕНА А (порядок в рассказе, живой оборот)")
    print("  ответ: {}".format(reply[:240]))
    print("  индекс «устала»: {}, индекс «засмеялась»: {}"
          .format(tired, laughed))
    print("  вердикт: {}\n"
          .format("зелёный (порядок встречи жив)"
                  if right_order
                  else "КРАСНЫЙ (алфавит перевернул сюжет)"))
    return right_order


def scene_restart() -> None:
    """Сцена Б: перезапуск — порядок обязан пережить рестарт."""
    from agi.core.state import AppState

    saved = os.environ.get("AGI_DATA")
    folder = os.path.join(os.environ.get("AGI_DATA", "/tmp"),
                          "_probe451_restart")
    os.environ["AGI_DATA"] = folder
    try:
        first = AppState(ram=False)
        for phrase in STORY:
            repl_turn(phrase, first)
        # реальный рестарт: старое состояние умирает, новое читает файлы
        del first
        second = AppState(ram=False)
        reply = _flat(repl_turn(HERO_ASK, second))
        low = reply.lower()
        tired = low.find("устала")
        laughed = low.find("засмеялась")
        right_order = (tired != -1 and laughed != -1
                       and tired < laughed)
        print("СЦЕНА Б (перезапуск: файловое состояние, рестарт)")
        print("  ответ: {}".format(reply[:240]))
        print("  индекс «устала»: {}, индекс «засмеялась»: {}"
              .format(tired, laughed))
        print("  вердикт: {}\n"
              .format("зелёный (порядок пережил рестарт)"
                      if right_order
                      else "КРАСНЫЙ (после рестарта — алфавит)"))
        return right_order
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved


def scene_order_questions() -> None:
    """Сцена В: карта для этапа 452 (вопросы «с чего началось»)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    for phrase in STORY:
        repl_turn(phrase, state)
    print("СЦЕНА В (карта следующего фронта — вопросы порядка)")
    for ask in ("с чего началась история мару",
                "чем закончилась история мару"):
        reply = _flat(repl_turn(ask, state))
        print("  «{}» -> {}".format(ask, reply[:160]))
    print("")


def main() -> None:
    print("=== ЗАМЕР 451 (ДО кода, живой оборот) — хронология эпизодов ===\n")
    a = scene_order_in_story()
    b = scene_restart()
    scene_order_questions()
    print("=== ИТОГ ДО кода: сцена А — {}, сцена Б — {} ==="
          .format("зелёная" if a else "КРАСНАЯ",
                  "зелёная" if b else "КРАСНАЯ"))


if __name__ == "__main__":
    main()
