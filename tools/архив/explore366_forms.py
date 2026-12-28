# -*- coding: utf-8 -*-
r"""РАЗВЕДКА 366 — КАРТА ФОРМ ГОЛОВЫ «объясни» (до кода шага 1).

Задача Наработки/ЗАДАЧА_новый_род_программы_над_знанием.md, шаг 1 —
«входная щель»: пример «объясни X = Y» умирает мнением (probe366,
сцены А–Г, заморожена). Эта разведка меряет ГРАНИЦЫ формы ДО правки:
какие обороты с головой «объясни» сегодня кем отвечаются, чтобы
ворота нового слуха (голова + одна пара «X = Y») не задели чужие
пути:

- А: пара при ЖИВОМ факте (знает ли роли фразу с «=»?);
- Б: пара с вычислением («объясни 2 + 2 = 4» — вычисление живо?);
- В: «вы»-форма головы («объясните»);
- Г: пачка пар одной фразой (два «=»);
- Д: вопрос без «=» (контроль: роли, как всегда);
- Е: двоеточие внутри («объясни буквы: мир = 3» — территория
  синтеза, один пример — «мало примеров» synteach);
- Ж: запятая после головы («объясни, кит = …» — живая речь).

Разведка — измерение, не экзамен: выходной код всегда 0.
Запуск: python tools/explore366_forms.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402


def show(title: str, phrase: str, state: AppState) -> None:
    """Один замер: фраза -> ветвь (причина) и первые слова ответа."""
    reply, reason, _ = _turn(phrase, state)
    print("  [{}] «{}»".format(title, phrase))
    print("        причина: {}".format(reason))
    print("        ответ:   {}".format(reply[:110]))


def _turn(phrase: str, state: AppState):
    """Оборот repl.turn с возвратом источника (почему)."""
    from agi.console import repl
    from agi.core import mind

    text_in = phrase
    reply = repl_turn(text_in, state)
    return reply, _last_reason(text_in, state), None


def _last_reason(phrase: str, state: AppState) -> str:
    """Причина последнего ответа — мышление тем же состоянием."""
    from agi.core import mind

    _, reason, _ = mind.think_with_source(phrase, state)
    return reason


def main() -> int:
    print("А: пара при живом факте")
    state = AppState(ram=True)
    for teach in ("москва это столица россии",):
        repl_turn(teach, state)
    show("факт+пара", "объясни москва = столица россии", state)
    print()
    print("Б: пара с вычислением")
    show("вычисление", "объясни 2 + 2 = 4", AppState(ram=True))
    print()
    print("В: «вы»-форма головы")
    state = AppState(ram=True)
    for teach in ("кит это зверь", "кит дышит лёгкими"):
        repl_turn(teach, state)
    show("множественное", "объясните кит = зверь который дышит лёгкими",
         state)
    print()
    print("Г: пачка пар одной фразой (два «=»)")
    show("пачка", "объясни кит = зверь, тюлень = зверь", AppState(ram=True))
    print()
    print("Д: вопрос без «=» (контроль ролей)")
    state = AppState(ram=True)
    for teach in ("кит это зверь", "кит дышит лёгкими"):
        repl_turn(teach, state)
    show("вопрос", "объясни кит", state)
    print()
    print("Е: двоеточие внутри (территория синтеза)")
    show("двоеточие", "объясни буквы: мир = 3", AppState(ram=True))
    print()
    print("Ж: запятая после головы")
    state = AppState(ram=True)
    for teach in ("кит это зверь", "кит дышит лёгкими"):
        repl_turn(teach, state)
    show("запятая", "объясни, кит = зверь который дышит лёгкими", state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
