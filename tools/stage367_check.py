# -*- coding: utf-8 -*-
r"""Проверки этапа 367 — «НОВЫЙ РОД, ШАГ 2: СКЛАД ПРИМЕРОВ
+ ВЫРАВНИВАНИЕ» (0.357.0).

Задача Наработки/ЗАДАЧА_новый_род_программы_над_знанием.md, шаг 2.
Живая проба ДО кода — tools/probe367_before.py (сцена А замерила
пустоту: пары примеров не жили нигде; сцена Б — материал
выравнивания руками).

Суть этапа: (1) СКЛАД примеров объяснений (аги explainstore,
data/explain.json) — пара «предмет -> слова» тихо пишется слухом
(этап 366) и переживает оборот диалога: примеры двух предметов
приходят в РАЗНЫЕ реплики, а выравниванию нужны оба. (2) КИРПИЧИК
ВЫРАВНИВАНИЯ (explainalign.align) — ЧИСТАЯ комбинаторика: слово
предмета в ответе -> placeholder, общие слова — скелет, различия —
слоты, одной длины (граница v1), слот обязан быть (константа — не
программа над знанием). Запросы к знанию (шаги 3–4) ещё не здесь:
скелет+слоты — только материал.

Проверки (живым оборотом repl.turn на ОЗУ, как проба):

1. СКЛАД ЖИВ: два примера разных реплик — обе пары в складе,
   порядок научения сохранён.
2. ТИХАЯ ЗАПИСЬ: ответ оборота не меняется (тело учит дороги
   знания своим ответом — склад молчит).
3. ПЕРЕЗАПУСК: склад переживает рестарт файлом data/explain.json.
4. ПЕРЕМЕНА: повторное обучение того же предмета перезаписывает
   слова (черновики не копятся), тишина на тех же словах.
5. ВЫРАВНИВАНИЕ: скелет и слоты материала пробы — дословно
   ([«зверь», «который», None, None], [[«дышит», «питается»],
   [«лёгкими», «рыбой»]]).
6. ГРАНИЦЫ: длины разные / слота нет / пример один / предметы
   одинаковы — честный None.
7. ПРЕДМЕТ-PLACEHOLDER: слово предмета в собственном ответе —
   placeholder скелета (не мусор слота), применяется любым
   предметом.
8. ПОТОЛОК: склад не растёт бесконечно (самые старые уходят).
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import explainalign, explainhear, explainstore  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

# Материал пробы 367 (заморожен): живое знание и примеры.
TEACH_KNOWN = ("кит это зверь", "кит дышит лёгкими",
               "тюлень это зверь", "тюлень питается рыбой")
EXAMPLE_KIT = "объясни кит = зверь который дышит лёгкими"
EXAMPLE_SEAL = "объясни тюлень = зверь который питается рыбой"


def _taught() -> AppState:
    """Состояние с живым знанием о двух предметах (как проба)."""
    state = AppState(ram=True)
    for phrase in TEACH_KNOWN:
        repl_turn(phrase, state)
    return state


def store_lives() -> None:
    """1: два примера разных реплик — обе пары в складе."""
    state = _taught()
    repl_turn(EXAMPLE_KIT, state)
    repl_turn(EXAMPLE_SEAL, state)
    expect("367-склад: обе пары записаны",
           state.explain.items()
           == (("кит", "зверь который дышит лёгкими"),
               ("тюлень", "зверь который питается рыбой")),
           "items: {}".format(state.explain.items()))
    expect("367-склад: слова предмета достаются",
           state.explain.words("кит") == "зверь который дышит лёгкими")


def silent_note() -> None:
    """2: ответ оборота не меняется — запись тихая."""
    state = _taught()
    reply = repl_turn(EXAMPLE_KIT, state)
    expect("367-тишина: ответ — учение тела (не склада)",
           "Услышал и запомнил" in reply,
           "ответ: {}".format(reply[:80]))


def survives_restart() -> None:
    """3: склад переживает перезапуск файлом explain.json."""
    saved = os.environ.get("AGI_DATA")
    folder = None
    try:
        import tempfile

        folder = tempfile.mkdtemp(prefix="agi_stage367_")
        os.environ["AGI_DATA"] = folder
        first = AppState()
        for phrase in TEACH_KNOWN:
            repl_turn(phrase, first)
        repl_turn(EXAMPLE_KIT, first)
        second = AppState()  # перезапуск: склад читается файлом
        expect("367-перезапуск: пара пережила рестарт",
               second.explain.words("кит")
               == "зверь который дышит лёгкими",
               "words: {}".format(second.explain.words("кит")))
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        if folder:
            shutil.rmtree(folder, ignore_errors=True)


def retrain_rewrites() -> None:
    """4: перемена слов предмета перезаписывает, тишина на тех же."""
    state = AppState(ram=True)
    state.explain.note("кит", "зверь который дышит лёгкими")
    state.explain.note("кит", "огромный зверь")
    expect("367-перемена: последние слова главнее",
           state.explain.words("кит") == "огромный зверь"
           and state.explain.count() == 1,
           "items: {}".format(state.explain.items()))
    quiet = state.explain.note("кит", "огромный зверь")
    expect("367-перемена: те же слова — тишина",
           not quiet and state.explain.count() == 1)


def alignment() -> None:
    """5: скелет и слоты материала пробы — дословно."""
    pairs = [("кит", "зверь который дышит лёгкими"),
             ("тюлень", "зверь который питается рыбой")]
    found = explainalign.align(pairs)
    expect("367-выравнивание: скелет материала пробы",
           found is not None
           and found[0] == ["зверь", "который", None, None],
           "скелет: {}".format(found[0] if found else None))
    expect("367-выравнивание: слоты материала пробы",
           found is not None
           and found[1] == [["дышит", "питается"],
                            ["лёгкими", "рыбой"]],
           "слоты: {}".format(found[1] if found else None))


def gates() -> None:
    """6: границы выравнивания — честный None."""
    expect("367-граница: длины разные",
           explainalign.align([("кит", "зверь который дышит"),
                               ("тюлень", "рыба")]) is None)
    expect("367-граница: слота нет (константа)",
           explainalign.align([("кит", "зверь"),
                               ("тюлень", "зверь")]) is None)
    expect("367-граница: пример один",
           explainalign.align([("кит", "зверь который дышит")]) is None)
    expect("367-граница: предметы одинаковы",
           explainalign.align([("кит", "зверь который дышит"),
                               ("кит", "зверь который питается")])
           is None)


def placeholder_unit() -> None:
    """7: слово предмета в ответе — placeholder, не мусор слота."""
    hidden = explainalign.hide_subject(
        "кит", "зверь который дышит как кит")
    expect("367-предмет: в своём ответе — placeholder",
           hidden == ["зверь", "который", "дышит", "как",
                      explainalign.PLACEHOLDER],
           "скрытые слова: {}".format(hidden))
    aligned = explainalign.align(
        [("кит", "зверь который дышит как кит"),
         ("тюлень", "зверь который питается как тюлень")])
    expect("367-предмет: placeholder — общий скелет (не слот)",
           aligned is not None
           and aligned[0] == ["зверь", "который", None, "как",
                              explainalign.PLACEHOLDER],
           "скелет: {}".format(aligned[0] if aligned else None))


def ceiling() -> None:
    """8: потолок склада — самые старые предметы уходят."""
    store = explainstore.ExplainStore()
    for number in range(explainstore.MAX_SUBJECTS + 5):
        store.note("предмет{}".format(number), "слова {}".format(number))
    expect("367-потолок: склад не растёт бесконечно",
           store.count() == explainstore.MAX_SUBJECTS
           and store.words("предмет0") is None
           and store.words("предмет{}".format(
               explainstore.MAX_SUBJECTS + 4)) is not None,
           "осталось: {}".format(store.count()))
    pair = explainhear.example(EXAMPLE_KIT)
    expect("367-слух: пара примера всё ещё разбирается",
           pair == ("кит", "зверь который дышит лёгкими"),
           "пара: {}".format(pair))


def run_all() -> None:
    """Все проверки этапа 367 (окно контроля: --stage 367)."""
    store_lives()
    silent_note()
    survives_restart()
    retrain_rewrites()
    alignment()
    gates()
    placeholder_unit()
    ceiling()


if __name__ == "__main__":
    run_all()
