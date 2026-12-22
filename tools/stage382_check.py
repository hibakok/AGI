# -*- coding: utf-8 -*-
r"""Проверки этапа 382 — «ПРИМЕР ОБЪЯСНЕНИЯ В СВЕЖЕЙ ПАМЯТИ
НЕ УМИРАЕТ МНЕНИЕМ» (0.372.0).

Рана найдена живой разведкой сессии 196 при проверке рода
«программы над знанием» ЕСТЕСТВЕННЫМ порядком человека (примеры
объяснений ДО фактов о предметах — «сначала покажу, о чём
говорить, потом расскажу факты»): тело примера «кит = зверь
который дышит лёгкими» в СВЕЖЕЙ памяти перехватывала ветвь
мнений (хвост «лёгкими» — хрупкий корневой сигнал «лёгк»,
свидетеля нет), склад мнений рос мусором с СОСТАВНЫМ предметом
«кит зверь который дышит», а связь «дышит» не рождалась вовсе.
Порядок этапа 257 защищал только дороги ВЫСЛУШИВАНИЯ, а ветвь
мнений этапа 379 стоит в реестре ВЫШЕ выслушивания — все
проверки 366–381 учили факты ДО примеров и раны не видели.
Живая проба ДО кода — tools/probe382_before.py (сцены А–Г).

ЛЕЧЕНИЕ — кирпичик opinionhear.teaching_form (одна точка правды
о знаке пары «=» по СЫРОЙ фразе: нормализация знак изымает,
как «?» у asked) + ворота в opinion.heard ДО разбора: фраза
формы учёбы мнением не слышится вовсе — тело примера живёт
дорогами учения (синтез, объяснение, пары), с которыми мнение
не конкурирует. Путь «кофе вкусный» без «=» не тронут.

Проверки:

1. СВЕЖАЯ ПАМЯТЬ: пример объяснения НЕ мнение (склад чист,
   запасной ответ честный — знание придёт фактами);
2. ПОРЯДОК НЕ РЕШАЕТ: сцена Б (факты до примеров) побитово
   прежняя — связь рождается, текст прежний;
3. РОД ЖИВЁТ В ОБОИХ ПОРЯДКАХ: программа собирается и отвечает
   дельфину и в естественном порядке (примеры до фактов);
4. СКЛАД МНЕНИЙ ЧИСТ: после двух примеров ноль мусорных мнений
   ни о предметах, ни о составных предметах;
5. НАСТОЯЩЕЕ МНЕНИЕ ЖИВО: «кофе вкусный», «мне нравится чай»,
   «мне кажется мёд вкусным» — мнениями, как всегда (форма
   без «=» лечением не тронута);
6. ВОРОТА СЫРОЙ ФРАЗЫ: полноширинное «＝» и пара в середине
   («посчитай 2+2 = 4») — тоже форма учёбы; мнение с «=» в
   ПРЕДМЕТЕ не слышится (форма учёбы главнее разбора);
7. ПЕРЕМЕНА МНЕНИЯ С «=» НЕ УМИРАЕТ ТИХО: «передумал: кофе =
   скучный» живёт дорогами учения, а не переменой мнения
   (склад views не тронут).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

EXAMPLE_WHALE = "объясни кит = зверь который дышит лёгкими"
EXAMPLE_SHARK = "объясни акула = рыба которая дышит жабрами"
FACTS = ("кит это зверь", "кит дышит лёгкими",
         "акула это рыба", "акула дышит жабрами",
         "дельфин это зверь", "дельфин дышит воздухом")


def _fresh_examples() -> AppState:
    """Состояние естественного порядка: примеры ДО фактов."""
    state = AppState(ram=True)
    for phrase in (EXAMPLE_WHALE, EXAMPLE_SHARK):
        repl_turn(phrase, state)
    for phrase in FACTS:
        repl_turn(phrase, state)
    return state


def fresh_example_is_not_opinion() -> None:
    """1: пример в свежей памяти — НЕ мнение (склад чист)."""
    state = AppState(ram=True)
    reply = repl_turn(EXAMPLE_WHALE, state)
    expect("382-свежая: пример не пишется мнением (склад пуст)",
           not state.views.items("кит")
           and not state.views.items("кит зверь который дышит"),
           "мнений: {}".format(len(state.views.items("кит"))))
    expect("382-свежая: мусорного составного предмета нет",
           not any(state.views.items(key) for key
                   in ("кит зверь который дышит",
                       "кит зверь который")),
           "склад растёт хламом")


def order_does_not_decide() -> None:
    """2: факты ДО примеров — прежний путь (связь жива, текст прежний)."""
    state = AppState(ram=True)
    for phrase in FACTS[:4]:
        repl_turn(phrase, state)
    reply = repl_turn(EXAMPLE_WHALE, state)
    expect("382-порядок: факты раньше — связь рождается",
           "Услышал и запомнил" in reply,
           "ответ: {}".format(reply[:80]))
    expect("382-порядок: склад мнений чист и здесь",
           not state.views.items("кит")
           and not state.views.items("кит зверь который дышит"),
           "мнений: {}".format(len(state.views.items("кит"))))


def kind_alive_both_orders() -> None:
    """3: род отвечает дельфину в ОБОИХ порядках научения."""
    natural = _fresh_examples()
    ask_natural = repl_turn("объясни дельфин", natural)
    expect("382-род: естественный порядок — программа отвечает",
           "объяснение собрано программой" in ask_natural
           and "воздухом" in ask_natural,
           "ответ: {}".format(ask_natural[:90]))
    taught = AppState(ram=True)
    for phrase in FACTS:
        repl_turn(phrase, taught)
    for phrase in (EXAMPLE_WHALE, EXAMPLE_SHARK):
        repl_turn(phrase, taught)
    ask_taught = repl_turn("объясни дельфин", taught)
    expect("382-род: порядок проверок — программа отвечает",
           "объяснение собрано программой" in ask_taught
           and "воздухом" in ask_taught,
           "ответ: {}".format(ask_taught[:90]))


def opinions_stay_alive() -> None:
    """4-5: настоящее мнение мнением живо (форма без «=»)."""
    state = AppState(ram=True)
    one = repl_turn("кофе вкусный", state)
    expect("382-мнение: «кофе вкусный» — мнение живо",
           "Услышал ваше мнение" in one,
           "ответ: {}".format(one[:70]))
    two = repl_turn("мне нравится чай", state)
    expect("382-мнение: глагольный оборот жив",
           "Услышал ваше мнение" in two,
           "ответ: {}".format(two[:70]))
    three = repl_turn("мне кажется мёд вкусным", state)
    expect("382-мнение: кажимость жива",
           "Услышал ваше мнение" in three,
           "ответ: {}".format(three[:70]))


def raw_phrase_gate() -> None:
    """6: ворота видят СЫРУЮ фразу — широта валюты знаков пары."""
    from agi.core import opinionhear

    expect("382-знак: обычное «=» — форма учёбы",
           opinionhear.teaching_form("объясни кит = зверь"))
    expect("382-знак: полноширинное «＝» — форма учёбы",
           opinionhear.teaching_form("объясни кит＝зверь"))
    expect("382-знак: пара в середине — форма учёбы",
           opinionhear.teaching_form("посчитай 2 + 2 = 4"))
    expect("382-знак: фраза без пары — не форма",
           not opinionhear.teaching_form("кофе вкусный"))
    expect("382-знак: пустая фраза — не форма",
           not opinionhear.teaching_form(""))


def rethink_with_pair_is_not_hidden() -> None:
    """7: перемена мнения с «=» не умирает — форма учёбы главнее."""
    state = AppState(ram=True)
    reply = repl_turn("передумал: кофе = скучный", state)
    expect("382-перемена: «=» не становится переменой мнения",
           not state.views.items("кофе")
           and "передумал" not in reply,
           "ответ: {}".format(reply[:70]))


def main() -> int:
    print("= Проверки этапа 382: пример объяснения в свежей памяти =")
    fresh_example_is_not_opinion()
    order_does_not_decide()
    kind_alive_both_orders()
    opinions_stay_alive()
    raw_phrase_gate()
    rethink_with_pair_is_not_hidden()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 382 (машина ярусов зовёт без выхода)."""
    fresh_example_is_not_opinion()
    order_does_not_decide()
    kind_alive_both_orders()
    opinions_stay_alive()
    raw_phrase_gate()
    rethink_with_pair_is_not_hidden()


if __name__ == "__main__":
    sys.exit(main())
