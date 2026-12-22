# -*- coding: utf-8 -*-
r"""Проверки этапа 372 — «ГЛАГОЛ СЛОТА У РОДА "ПРОГРАММЫ НАД
ЗНАНИЕМ": РАЗЛИЧЕНИЕ СВЯЗЕЙ» (0.362.0).

Фронт (1а) планов части 11 («сосед поля — запрос смысла у слотов»)
принёс ГЛАВНУЮ НАХОДКУ, замершую щелью глубже плана: проба 372
(tools/probe372_before.py, сцена Д) воспроизвела РАНУ РОДА —
«объясни дельфин» собирал ЛОЖЬ «зверь что дышит океане»:
слот-связь брал объект ПЕРВОЙ связи предмета, не различая
ГЛАГОЛ скелета (объект «океане» принадлежал связи «живёт»,
скелет говорил «дышит»). Сосед поля пробы честно НЕ запрос
(асимметрия косинуса — сцена Г: первый сосед «кит» — «акула»,
первый сосед «акула» — «жабрами»; плюс MEANING_MEET = 9 у бедного
опыта — сцена Б): сосед остаётся полем ассоциаций, НЕ слотом.

Суть этапа: ЗАПРОСЫ ПРОГРАММЫ — ПАРЫ (имя, глагол). fit хранит
для слота-связи ГЛАГОЛ СКЕЛЕТА перед слотом (общее слово примеров),
и запрос связи (link_object_verb) берёт объект только той связи,
чья глагольная голова совпала (точно или спряжённой формой —
morph.conjugate, прецедент 269). Слоты-класс/свойство глагола
не несут ((имя, None)). Причина ответа называет слоты с глаголом
(«связь-объект/дышит») — различение видно человеку.

Проверки (живым оборотом repl.turn на ОЗУ, как проба):

1. РАНА ЗАКРЫТА: «объясни дельфин» (связь «дышит» отсутствует)
   больше НЕ собирает «дышит океане» — ветвь молчит, роли
   называют класс; «объясни кит» — корректный слот с глаголом.
2. ЗАПРОС: link_object_verb читает объект связи по глаголу
   (точно, спряжённой формой), чужой глагол — None, незнакомый
   предмет — None; link_object (старая валюта) жив.
3. ГЛАГОЛ СЛОТА: _slot_verb берёт слово скелета перед слотом;
   слот первый / за PLACEHOLDER — None.
4. ПРОГРАММА: fit хранит пары (имя, глагол); воспроизведение
   примеров живо; слот-класс/свойство — глагола нет.
5. ПРИМЕНЕНИЕ: apply вербовой дорогой — объект только совпавшей
   связи; связь с чужим глаголом — молчание (не выдумывать).
6. СОСЕД ПОЛЯ — НЕ ЗАПРОС: перекрёстный слот [акула, кит]
   подгонкой не наполняется (гейт (б)) — сосед остаётся полем
   ассоциаций, рана не лечится фальшивым запросом.
7. КОНТРОЛИ: программы со слотом-классом/связью/свойством живы
   (этапы 368–371 не тронуты — сцена В пробы 371, пример 371).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import explainmake, explainquery  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

# Мир раны (сцена Д пробы 372): примеры «дышит» у кита/акулы,
# дельфин со связью «живёт» и тройкой.
WORLD = ("кит это зверь", "кит дышит лёгкими",
         "акула это рыба", "акула дышит жабрами",
         "кит живёт в океане", "акула живёт в море",
         "дельфин плавает быстро", "дельфин живёт в океане")
EXAMPLES = ("объясни кит = зверь что дышит лёгкими",
             "объясни акула = рыба что дышит жабрами")


def _world() -> AppState:
    """Мир раны: богатый опыт + тройка дельфина + примеры рода."""
    state = AppState(ram=True)
    for _ in range(6):
        for phrase in WORLD:
            repl_turn(phrase, state)
    repl_turn("дельфин это зверь", state)
    for phrase in EXAMPLES:
        repl_turn(phrase, state)
    return state


def wound_closed() -> None:
    """1: рана закрыта — ложь «дышит океане» не собирается."""
    state = _world()
    reply = repl_turn("объясни дельфин", state)
    expect("372-рана: «дельфин» больше НЕ дышит океане",
           "дышит океане" not in reply,
           "ответ: {}".format(reply[:90]))
    expect("372-рана: молчание программы — класс ролей честен",
           "зверь" in reply and "объяснение собрано" not in reply,
           "ответ: {}".format(reply[:90]))
    reply_kit = repl_turn("объясни кит", state)
    expect("372-рана: «кит» — прежний корректный слот",
           "зверь что дышит лёгкими" in reply_kit,
           "ответ: {}".format(reply_kit[:90]))
    from agi.core import mind
    reason = mind.think_with_source("объясни кит", state)[1]
    expect("372-рана: причина называет глагол слота",
           "связь-объект/дышит" in reason, reason[:80])


def verb_query() -> None:
    """2: запрос связи с глаголом — совпадение, спряжение, чужой."""
    state = _world()
    expect("372-запрос: глагол совпал — объект связи",
           explainquery.link_object_verb("кит", "дышит", state)
           == "лёгкими")
    expect("372-запрос: другой глагол — свой объект",
           explainquery.link_object_verb("кит", "живёт", state)
           == "океане")
    expect("372-запрос: чужого глагола нет — None (не выдумывать)",
           explainquery.link_object_verb("дельфин", "дышит", state)
           is None)
    expect("372-запрос: незнакомый предмет — None",
           explainquery.link_object_verb("тритон", "дышит", state)
           is None)
    expect("372-запрос: старая валюта link_object жива",
           explainquery.link_object("дельфин", state) == "океане")


def slot_verb() -> None:
    """3: глагол слота — слово скелета перед слотом / None."""
    skeleton = [None, "что", "дышит", None]
    expect("372-глагол: слово перед слотом №1 — «дышит»",
           explainmake._slot_verb(skeleton, 1) == "дышит")
    expect("372-глагол: первый слот — None",
           explainmake._slot_verb(skeleton, 0) is None)
    expect("372-глагол: за PLACEHOLDER — None",
           explainmake._slot_verb(
               ["кто", "<предмет>", None], 0) is None)


def program_pairs() -> None:
    """4: программа хранит пары (имя, глагол); гейты живы."""
    state = _world()
    pairs = list(state.explain.items())
    program = explainmake.fit(pairs, state)
    expect("372-программа: слоты — пары (класс без глагола, "
           "связь с глаголом)",
           program == ([None, "что", "дышит", None],
                       [("класс", None), ("связь-объект", "дышит")]),
           "программа: {}".format(program))
    expect("372-программа: воспроизведение примеров живо",
           program is not None
           and explainmake.reproduce(program, pairs, state))


def apply_verb_road() -> None:
    """5: применение — вербовая дорога, чужой глагол — молчание."""
    state = _world()
    pairs = list(state.explain.items())
    program = explainmake.fit(pairs, state)
    expect("372-применение: кит — «зверь что дышит лёгкими»",
           explainmake.apply(program, "кит", state)
           == "зверь что дышит лёгкими")
    expect("372-применение: дельфин без связи «дышит» — None",
           explainmake.apply(program, "дельфин", state) is None)


def neighbor_not_query() -> None:
    """6: сосед поля — НЕ запрос: перекрёстный слот не наполняется."""
    state = _world()
    pairs = [("кит", "зверь что дышит как акула"),
             ("акула", "рыба что дышит как кит")]
    program = explainmake.fit(pairs, state)
    expect("372-сосед: перекрёстный слот — отказ подгонки (гейт (б))",
           program is None, "программа: {}".format(program))


def controls_alive() -> None:
    """7: контроли — программы прошлых этапов не тронуты."""
    prop = AppState(ram=True)
    for phrase in ("море это вода", "море синяя",
                   "озеро это вода", "озеро пресная",
                   "объясни море = вода синяя",
                   "объясни озеро = вода пресная"):
        repl_turn(phrase, prop)
    reply = repl_turn("объясни море", prop)
    expect("372-контроль: слот-свойство жив (этап 371)",
           "вода синяя" in reply, "ответ: {}".format(reply[:90]))
    reply_kit = repl_turn("объясни кит", state=_world())
    expect("372-контроль: слот-связь жив (этап 368–369)",
           "зверь что дышит лёгкими" in reply_kit,
           "ответ: {}".format(reply_kit[:90]))
    class_world = AppState(ram=True)
    for phrase in ("море это синяя", "море синяя",
                   "озеро это пресная", "озеро пресная"):
        repl_turn(phrase, class_world)
    program = explainmake.fit(
        [("море", "синяя"), ("озеро", "пресная")], class_world)
    expect("372-контроль: слот-класс — глагола нет (пара (имя, None))",
           program == ([None], [("класс", None)]),
           "программа: {}".format(program))


def run_all() -> None:
    """Все проверки этапа 372 (окно контроля: --stage 372)."""
    wound_closed()
    verb_query()
    slot_verb()
    program_pairs()
    apply_verb_road()
    neighbor_not_query()
    controls_alive()


if __name__ == "__main__":
    run_all()
