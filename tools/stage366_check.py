# -*- coding: utf-8 -*-
r"""Проверки этапа 366 — «НОВЫЙ РОД, ШАГ 1: ВХОДНАЯ ЩЕЛЬ
УЧЕНИЯ ОБЪЯСНЕНИЯ» (0.356.0).

Задача Наработки/ЗАДАЧА_новый_род_программы_над_знанием.md, шаг 1.
Главный фронт этажа 6 — «выход за метод примеров — новый род, не
кирпичи» (ревизии 148/156/159/160 «Критического разбора»). Живая
проба ДО кода — tools/probe366_before.py (сцены А–Г, заморожена
задачей), карта форм — tools/explore366_forms.py.

Суть этапа: пример учения объяснения «объясни X = Y» УМИРАЛ
мнением («Услышал ваше мнение: «объясни кит зверь который дышит —
лёгкими»», probe366, сцена А) — голова повеления «объясни» (глагол
речи, SPEECH_VERBS) топила тело «X = Y» в оценку ДО разбора, и род
«программы над знанием» не мог учиться на собственных примерах:
входная щель. Голова теперь прячется кирпичиком explainhear.body_of
(прецедент — этап 310 «просьба без врат»): тело отдаётся дорогам
учения ЦЕЛИКОМ, обычным путём мышления — как если бы тело сказали
без головы. Измерение — контрольная сцена Г пробы.

Проверки (живым оборотом repl.turn на ОЗУ, как проба):

1. ЩЕЛЬ ЗАКРЫТА: пример учится (не мнение) — связь «дышит»
   рождается, склад мнений пуст.
2. КОНТРОЛЬ ТЕЛА: пример с головой и голое тело отвечают
   ОДНОЙ причиной (сцена Г — контроль; побитово).
3. ЧИСТОТА СКЛАДА: мнение о предмете примера НЕ записано
   (мнение — не путь учения объяснения).
4. ФОРМА ЧИСЛА: «объясните» (ствол requestform.singular) —
   то же учение, что «объясни».
5. ДВОЕТОЧИЕ: учёба синтеза («объясни буквы: мир = 3») —
   территория синтеза, ответ «мало примеров» прежний.
6. ВОПРОС БЕЗ ПАРЫ: «объясни кит» — вопрос ролей, как всегда.
7. ГРАНИЦЫ КИРПИЧИКА: пачка пар (два «=»), вопрос с «=»,
   пустая сторона пары — formой не являются (тело без головы
   живёт прежним путём).
8. ПАРА ПРИМЕРА: example() разбирает предмет и слова; группа
   («красное море») и маркер («что») — честный None (границы v1).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import explainhear  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

# Материал пробы 366 (заморожен задачей): живое знание о предмете
# и пример-объяснение для него.
TEACH_KNOWN = ("кит это зверь", "кит дышит лёгкими")
EXAMPLE = "объясни кит = зверь который дышит лёгкими"
BODY = "кит = зверь который дышит лёгкими"


def _taught() -> AppState:
    """Состояние с живым знанием о предмете (как сцена Г пробы)."""
    state = AppState(ram=True)
    for phrase in TEACH_KNOWN:
        repl_turn(phrase, state)
    return state


def gap_closed() -> None:
    """1: пример учится — связь рождается, мнение не пишется."""
    state = _taught()
    reply = repl_turn(EXAMPLE, state)
    expect("366-щель: пример учится (не запасной)",
           "Услышал и запомнил" in reply,
           "ответ: {}".format(reply[:90]))
    expect("366-щель: пример не мнение (склад мнений пуст)",
           not state.views.items("объясни кит зверь который дышит")
           and not state.views.items("кит"),
           "мнений: {}".format(len(state.views.items("кит"))))


def body_control() -> None:
    """2: пример с головой и голое тело — одна причина (сцена Г)."""
    with_head = _taught()
    repl_turn(EXAMPLE, with_head)
    bare = _taught()
    repl_turn(BODY, bare)
    from agi.core import mind

    reason_head = mind.think_with_source(EXAMPLE, with_head)[1]
    reason_bare = mind.think_with_source(BODY, bare)[1]
    expect("366-контроль: причина с головой == причина голого тела",
           reason_head == reason_bare,
           "«{}» == «{}»".format(reason_head, reason_bare))


def store_clean() -> None:
    """3: повтор примера не растит мнений (мнение — не путь рода)."""
    state = _taught()
    for _ in range(3):
        repl_turn(EXAMPLE, state)
    expect("366-склад: три примера — ноль мнений о предмете",
           not state.views.items("кит"),
           "мнений о «кит»: {}".format(len(state.views.items("кит"))))


def plural_form() -> None:
    """4: «вы»-форма головы — то же учение (число — не смысл)."""
    state = _taught()
    reply = repl_turn("объясните кит = зверь который дышит лёгкими",
                      state)
    expect("366-число: «объясните» учится, как «объясни»",
           "Услышал и запомнил" in reply,
           "ответ: {}".format(reply[:90]))


def colon_is_synthesis() -> None:
    """5: двоеточие — территория синтеза (учёба по форме прежняя)."""
    state = AppState(ram=True)
    reply = repl_turn("объясни буквы: мир = 3", state)
    expect("366-двоеточие: синтез отвечает «мало примеров»",
           "по одному примеру" in reply,
           "ответ: {}".format(reply[:90]))


def question_kept() -> None:
    """6: «объясни кит» без пары — вопрос ролей, как всегда."""
    state = _taught()
    reply = repl_turn("объясни кит", state)
    expect("366-вопрос: без пары — прежний путь (вопрос по ролям)",
           "вопрос" in reply and "зверь" in reply,
           "ответ: {}".format(reply[:90]))


def gates() -> None:
    """7: границы формы — кирпичик честно молчит на чужом."""
    expect("366-граница: пачка пар (два «=») — не форма",
           explainhear.body_of("объясни кит = зверь, тюлень = зверь")
           is None)
    expect("366-граница: вопрос с парой — не форма",
           explainhear.body_of("объясни кит = зверь?") is None)
    expect("366-граница: пустая сторона пары — не форма",
           explainhear.body_of("объясни кит =") is None
           and explainhear.body_of("объясни = зверь") is None)
    expect("366-граница: чужая голова — не форма",
           explainhear.body_of("скажи кит = зверь который дышит") is None)
    expect("366-граница: голова без пары — не форма",
           explainhear.body_of("объясни кит") is None)


def example_pairs() -> None:
    """8: пара примера — предмет и слова; границы v1 честны."""
    pair = explainhear.example(EXAMPLE)
    expect("366-пара: предмет и слова разобраны",
           pair == ("кит", "зверь который дышит лёгкими"),
           "пара: {}".format(pair))
    expect("366-пара: группа «красное море» — граница v1",
           explainhear.example(
               "объясни красное море = лежит в африке") is None)
    expect("366-пара: маркер («что») — не предмет",
           explainhear.example("объясни что = зверь") is None)
    expect("366-пара: тело группы всё равно живёт дорогами учения",
           explainhear.body_of("объясни красное море = лежит в африке")
           == "красное море = лежит в африке")


def run_all() -> None:
    """Все проверки этапа 366 (окно контроля: --stage 366)."""
    gap_closed()
    body_control()
    store_clean()
    plural_form()
    colon_is_synthesis()
    question_kept()
    gates()
    example_pairs()


if __name__ == "__main__":
    run_all()
