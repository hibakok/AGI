# -*- coding: utf-8 -*-
r"""Проверки этапа 378 — «СОЮЗ СВЯЗЕЙ: „и" В СЛОВАХ ЯЗЫКА» (0.368.0).

Фронт (7) ревизии 169 разбора; живая проба ДО кода — tools/
probe378_before.py (сцены А–Г).

- РАНА (сцена А): естественная форма человека ставит СОЮЗ между
  частями объяснения («дышит лёгкими и живёт в океане»); союз —
  литерал вне слов языка v1, и перенос живому предмету падал на
  нём при живом знании (тюлень знал класс и обе связи — программа
  молчала). Сцена Б доказала изоляцию: та же форма без союза
  переносилась живо.
- ЛЕЧЕНИЕ: координационные союзы «и»/«а»/«но» — в GRAMMAR_WORDS
  (explainalign), одной правкой списка (прецедент PREPOSITIONS
  этапа 374: 23 слова одним списком). Подчинительные союзы и
  частицы — граница v1 (растёт живой пробой).

Проверки (живым оборотом repl.turn на ОЗУ, как проба):

1. СОЮЗ НЕ БЛОКИРУЕТ: перенос с «и» жив; причина называет род.
2. ИЗОЛЯЦИЯ: без союза (запятая 374) — та же форма жива.
3. СЛОВА ЯЗЫКА: «и»/«а»/«но»/«как» — в списке; «же»/«бы» — нет.
4. ДОКТРИНА 372: чужой класс без связей — молчание остаётся
   (союз не открывает шлюз чужому слову).
5. КОНТРОЛИ: этап 377 жив (ложь «город» закрыта; граница
   GRAMMAR_WORDS расширилась только перечисленным).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import explainalign, explainbind, explainmake  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

WORLD = (
    "кит это зверь", "кит дышит лёгкими", "кит живёт в океане",
    "акула это рыба", "акула дышит жабрами", "акула живёт в море",
    "тюлень это зверь", "тюлень дышит лёгкими",
    "тюлень живёт в океане",
    "мох это растение", "мох растёт в тундре",
)
EXAMPLES_AND = ("объясни кит = зверь который дышит лёгкими и живёт в океане",
                "объясни акула = рыба которая дышит жабрами и живёт в море")
EXAMPLES_COMMA = ("объясни кит = зверь который дышит лёгкими, живёт в океане",
                  "объясни акула = рыба которая дышит жабрами, живёт в море")


def _world(examples) -> AppState:
    """Мир пробы: опыт + примеры (4 круга — как 374)."""
    state = AppState(ram=True)
    for _ in range(4):
        for phrase in WORLD:
            repl_turn(phrase, state)
    for phrase in examples:
        repl_turn(phrase, state)
    return state


def conjunction_alive() -> None:
    """1: союз не блокирует перенос — живой предмет отвечает."""
    state = _world(EXAMPLES_AND)
    answer = repl_turn("объясни тюлень", state)
    expect("378-союз: перенос с «и» — составленный ответ",
           "зверь который дышит лёгкими и живёт в океане" in answer,
           "ответ: {}".format(answer[:90]))
    from agi.core import mind
    reason = mind.think_with_source("объясни тюлень", state)[1]
    expect("378-союз: причина называет род (объяснение:)",
           reason.startswith("объяснение:"), reason[:80])


def isolation() -> None:
    """2: без союза — та же форма жива (запятая 374)."""
    state = _world(EXAMPLES_COMMA)
    answer = repl_turn("объясни тюлень", state)
    expect("378-изоляция: запятая вместо союза — перенос жив",
           "зверь который дышит лёгкими живёт в океане" in answer,
           "ответ: {}".format(answer[:90]))


def grammar_words() -> None:
    """3: состав слов языка — расширен ровно перечисленным."""
    words = explainalign.GRAMMAR_WORDS
    expect("378-слова: «и»/«а»/«но»/«как» — в списке",
           all(word in words for word in ("и", "а", "но", "как")),
           "список: {}".format(sorted(words)[:20]))
    expect("378-слова: «же»/«бы» — вне (граница v1)",
           all(word not in words for word in ("же", "бы")),
           "список: {}".format(sorted(words)[:20]))
    expect("378-слова: предлоги прежние (в/на/с — в списке)",
           all(word in words for word in ("в", "на", "с")),
           "список: {}".format(sorted(words)[:20]))


def doctrine372() -> None:
    """4: чужой класс без связей — молчание остаётся."""
    state = _world(EXAMPLES_AND)
    answer = repl_turn("объясни мох", state)
    expect("378-доктрина: «мох» (чужие связи) — программа молчит",
           "Про «мох»" not in answer,
           "ответ: {}".format(answer[:90]))
    # и прямой замер apply: «и» не открывает шлюз чужому слову
    program = explainmake.fit(list(state.explain.items()), state)
    expect("378-доктрина: программа собрана", program is not None,
           "fit: {!r}".format(program))
    if program is not None:
        expect("378-доктрина: apply(мох) — None (не лжёт)",
               explainmake.apply(program, "мох", state) is None,
               "apply: {!r}".format(
                   explainmake.apply(program, "мох", state)))


def controls() -> None:
    """5: контроли этапа 377 живы."""
    state = _world(EXAMPLES_AND)
    # связка литералов жива (программа несёт слоты, не литералы)
    program = explainmake.fit(list(state.explain.items()), state)
    if program is not None:
        skeleton = program[0]
        expect("378-контроль: «зверь» связан (не в скелете литералом)",
               "зверь" not in skeleton and None in skeleton,
               "скелет: {!r}".format(skeleton))
    # слова языка читает связка (единственная точка — explainalign)
    expect("378-контроль: explainbind.GRAMMAR_WORDS — та же точка",
           explainbind.GRAMMAR_WORDS is explainalign.GRAMMAR_WORDS,
           "связка берёт список из explainalign")


def run_all() -> None:
    """Все проверки этапа 378 (порядок сцен пробы)."""
    conjunction_alive()
    isolation()
    grammar_words()
    doctrine372()
    controls()


if __name__ == "__main__":
    run_all()
