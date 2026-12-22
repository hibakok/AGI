# -*- coding: utf-8 -*-
r"""Проверки этапа 381 — «МАРКЕР МНЕНИЙ: ОЦЕНОЧНОЕ СЛОВО НЕ
СТАНОВИТСЯ МАРКЕРОМ ВОПРОСА» (0.371.0).

Рана найдена живой разведкой сессии 195 при глубокой пробе моста
380 (этап 379/380 — ветвь мнений и мост мнений к свойствам):
три мнения о разных ЗНАКОМЫХ предметах («кит красивая», «море
красивая», «река красивая») отдавали оценочное слово словарю
ВЫУЧЕННЫХ МАРКЕРОВ (roles._learn_marker, этап 66 — улики копятся
любому незнакомому слову вокруг знакомого куска), порог срабатывал
— и ветвь ролей ПОНИМАЛА новое мнение как вопрос («озеро красивая»
— «понял как вопрос про озеро», субъект «озеро», вокруг один
«маркер»), отвечала тройкой ДО ветви мнений: мнение умирало
неслышанным (views пуст, факт мостом 380 не писался, повтор
не узнавался). Живая проба ДО кода — tools/probe381_before.py
(сцены А–Г: «красивая»/«вкусный» — маркеры; «озеро красивая» —
перехват ролей; «плиз» — контроль выучки).

ЛЕЧЕНИЕ — один кирпичик в roles._learn_marker: улика НЕ копится
оценочному слову (opinionhear.eval_word по корню — язык мнений,
не украшение вопроса; пропуск ДО склада маркеров). Пороги маркеров
и путь «плиз» не тронуты вовсе.

Проверки:

1. СЛОВАРЬ ЧИСТ: три мнения о знакомых предметах — «красивая»
   НЕ маркер (улика не копится); склад маркеров без оценочных слов.
2. МНЕНИЕ ЖИВЁТ: четвёртое мнение о новом предмете слышится
   ветвью мнений (текст прежний), views пишется, мост 380 пишет
   факт о знакомом предмете.
3. КОНТРОЛЬ МОСТА: «озеро красивая» после трёх мнений — И мнение,
   И факт (мост жив после фиксации маркеров).
4. ПУТЬ ЭТАПА 66 ЦЕЛ: «плиз» в трёх вопросах выучивается как
   прежде (маркер жив, лечение не тронуло путь выучки).
5. КОНТРОЛИ: повтор мнения («море красивая» второй раз) — прежний
   текст «уже звучало»; вопрос о мнении живёт ветвью мнений;
   «что такое озеро» — тройкой (доктрина моста цела).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import factkind  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402


def _acquaint(state) -> None:
    """Знакомые предметы: тройки ДО мнений (гейт моста 380 жив)."""
    for phrase in ("кит это зверь", "акула это рыба", "море это вода",
                   "река это вода", "озеро это вода", "сосна это дерево"):
        repl_turn(phrase, state)


def dictionary_clean() -> None:
    """1: оценочное слово не становится маркером вопроса."""
    state = AppState(ram=True)
    _acquaint(state)
    for phrase in ("кит красивая", "море красивая", "река красивая"):
        repl_turn(phrase, state)
    expect("381-словарь: «красивая» НЕ маркер после трёх мнений",
           not state.markers.is_learned("красивая"),
           str([item for item in state.markers.items()
                if item[0] == "красивая"]))
    state2 = AppState(ram=True)
    _acquaint(state2)
    for phrase in ("кит вкусный", "море вкусный", "река вкусный"):
        repl_turn(phrase, state2)
    expect("381-словарь: «вкусный» НЕ маркер",
           not state.markers.is_learned("вкусный")
           and not state2.markers.is_learned("вкусный"),
           str(state2.markers.items()))


def opinion_alive() -> None:
    """2: четвёртое мнение слышится и пишется."""
    state = AppState(ram=True)
    _acquaint(state)
    for phrase in ("кит красивая", "море красивая", "река красивая"):
        repl_turn(phrase, state)
    reply = repl_turn("озеро красивая", state)
    expect("381-мнение: четвёртое слышится ветвью мнений",
           reply.startswith("Услышал ваше мнение: «озеро — красивая»"),
           reply[:40])
    expect("381-мнение: views(озеро) пишется",
           state.views.items("озеро") == ["красивая"],
           str(state.views.items("озеро")))
    expect("381-мнение: мост пишет факт о знакомом предмете",
           state.memory.kind("озеро красивая") == factkind.TALK,
           str(state.memory.kind("озеро красивая")))


def bridge_whole() -> None:
    """3: мост 380 жив после фиксации маркеров."""
    state = AppState(ram=True)
    _acquaint(state)
    for phrase in ("кит красивая", "море красивая", "река красивая"):
        repl_turn(phrase, state)
    repl_turn("озеро красивая", state)
    question = repl_turn("озеро какая", state)
    expect("381-мост: «озеро какая» отвечает знанием оценки",
           "красивая" in question and "из разговора" in question,
           question[:60])


def path66_whole() -> None:
    """4: путь выучки маркеров этапа 66 цел."""
    state = AppState(ram=True)
    _acquaint(state)
    for phrase in ("кит плиз", "акула плиз", "море плиз"):
        repl_turn(phrase, state)
    expect("381-путь-66: «плиз» выучивается как прежде",
           state.markers.is_learned("плиз"),
           str(state.markers.items()))


def controls() -> None:
    """5: контроли — повтор мнения, вопрос о мнении, доктрина моста."""
    state = AppState(ram=True)
    _acquaint(state)
    repl_turn("море красивая", state)
    repeat = repl_turn("море красивая", state)
    # мост 380 написал факт — повтор отвечает ПРЯМЫМ ФАКТОМ («Я это
    # помню»: знание уже живёт, честнее мнения); views пишется обоими
    expect("381-контроль: повтор моста — прямой факт, не мнение-дубль",
           "помню" in repeat.lower()
           and state.memory.kind("море красивая") == factkind.TALK,
           repeat[:60])
    asked = repl_turn("что ты думаешь про море", state)
    expect("381-контроль: вопрос о мнении отвечает ветвью мнений",
           "красивая" in asked and "ваше" in asked.lower(),
           asked[:60])
    tripled = repl_turn("что такое озеро", state)
    expect("381-контроль: «что такое» — тройкой, не оценкой",
           "вода" in tripled, tripled[:60])


def main() -> int:
    print("= Проверки этапа 381: оценочное слово — не маркер вопроса =")
    dictionary_clean()
    opinion_alive()
    bridge_whole()
    path66_whole()
    controls()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 381 (машина ярусов зовёт без выхода)."""
    dictionary_clean()
    opinion_alive()
    bridge_whole()
    path66_whole()
    controls()


if __name__ == "__main__":
    sys.exit(main())
