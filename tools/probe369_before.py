# -*- coding: utf-8 -*-
r"""ЖИВАЯ ПРОБА 369 ДО КОДА — «МОНТАЖ ВЕТВИ ОБЪЯСНЕНИЯ»
(шаги 5–6 задачи Наработки/ЗАДАЧА_новый_род_программы_над_знанием.md;
шаги 1–4 — этапы 366–368: слух пишет склад, выравнивание даёт
скелет+слоты, запросы класса и связи подогнаны — но ветви,
отвечающей «объясни X» программой, НЕТ).

КОНТЕКСТ ПО КОДУ. Кирпичики рода живут (explainhear/store/align/
query/make), однако вопрос «объясни X» всё ещё отвечает ветвь
ролей — только классом («Вы сказали в разговоре: «кит» — это —
«зверь»»): программа не звучит. Эта проба меряет щель монтажа
(живым оборотом, материал пробы 368):

- СЦЕНА А: учу классы + связи + ДВА примера «объясни X = …»,
  спрашиваю «объясни кит» — сегодня только класс;
- СЦЕНА Б: ПЕРЕНОС — свежий предмет (дельфин), о котором есть
  знание, но примера-объяснения НЕ БЫЛО: «объясни дельфин» сегодня
  падает в ассоциации («Слова «объясни» я напрямую не знаю…»);
- СЦЕНА В: контроль — что отвечали бы роли без программы (граница
  честности: программа НЕ молчит на незнакомом предмете).

Проба — измерение, не экзамен: выходной код всегда 0.
Запуск: python tools/probe369_before.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core import explainmake  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402

# Материал: знание о двух предметах + примеры (союз «что» — род
# русского языка «который»/«которая» — честная граница v1 выравнивания).
TEACH = ("кит это зверь", "кит дышит лёгкими",
         "акула это рыба", "акула дышит жабрами")
EXAMPLES = ("объясни кит = зверь что дышит лёгкими",
            "объясни акула = рыба что дышит жабрами")


def _world() -> AppState:
    """Мир с знанием и примерами (учёба — живым оборотом)."""
    state = AppState(ram=True)
    for phrase in TEACH:
        repl_turn(phrase, state)
    for phrase in EXAMPLES:
        repl_turn(phrase, state)
    return state


def scene_a() -> None:
    """А: вопрос знакомому предмету — что отвечает сегодня."""
    print("Сцена А: «объясни кит» (пример был)")
    state = _world()
    program = explainmake.fit(list(state.explain.items()), state)
    print("  программа кирпичиками: {}".format(
        program[1] if program else None))
    answer = repl_turn("объясни кит", state)
    print("  вопрос -> «{}»".format(answer[:110]))


def scene_b() -> None:
    """Б: перенос — свежий предмет без примера."""
    print("Сцена Б: «объясни дельфин» (перенос, примера НЕ было)")
    state = _world()
    for teach in ("дельфин это рыба", "дельфин дышит жабрами"):
        repl_turn(teach, state)
    answer = repl_turn("объясни дельфин", state)
    print("  вопрос -> «{}»".format(answer[:110]))


def scene_c() -> None:
    """В: контроль — незнакомый предмет без знания."""
    print("Сцена В: «объясни тритон» (знания нет)")
    state = _world()
    answer = repl_turn("объясни тритон", state)
    print("  вопрос -> «{}»".format(answer[:110]))


def main() -> int:
    scene_a()
    print()
    scene_b()
    print()
    scene_c()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
