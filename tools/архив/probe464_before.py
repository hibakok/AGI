# -*- coding: utf-8 -*-
"""Проба 464 ДО кода: применение чужой темы = уже-ответ (рана замером).

Сцена А: живая способность «перевёрнутые слова» (двумя правками,
как учит человек), вопрос ЧУЖОЙ ей темой-рифмой: «сколько букв в
слове стол» — тема «букв» НЕ смонтирована, но корень контейнера
«слове» рифмуется с темой «слова» — КРАСНАЯ, если применение
уверенно отвечает переворотом («лотс»).

Сцена Б (контур 454/455 мёртв на дороге рифмы): три круга
«вопрос → правка» — пары корма НЕ копятся, предмет
«сколько букв в слове» не появился — КРАСНАЯ.

Живой оборот repl.turn (та же валюта, что все пробы этапов).
"""
import sys
sys.path.insert(0, ".")

from agi.console import repl  # noqa: E402
from agi.core.state import AppState  # noqa: E402


def scene_a(state):
    """Сцена А: вопрос чужой темой-рифмой отвечает переворотом?"""
    repl.turn("перевёрнутые слова: сон = нос, кот = ток", state)
    out = repl.turn("сколько букв в слове стол", state)
    text = str(out)
    red = "лотс" in text
    print("СЦЕНА А (чужая тема-рифма):",
          "КРАСНАЯ — уверенный переворот чужой темой" if red
          else "зелёная")
    print("   ответ:", text[:120].replace("\n", " | "))
    return not red


def scene_b(state):
    """Сцена Б: три круга правок — пары корма копятся?"""
    for word, answer in (("дом", "3"), ("сон", "3"), ("кот", "3")):
        repl.turn("сколько букв в слове {}".format(word), state)
        repl.turn(answer, state)
    pairs = state.forgefeed.pairs_of("сколько букв в слове")
    print("СЦЕНА Б (правки копятся):",
          "зелёная ({} пары)".format(len(pairs)) if pairs
          else "КРАСНАЯ — корм пуст, контур 454/455 мёртв")
    return bool(pairs)


def main():
    state_a = AppState()
    ok_a = scene_a(state_a)
    state_b = AppState()
    ok_b = scene_b(state_b)
    verdict = "ЗЕЛЁНЫЙ" if ok_a and ok_b else "КРАСНЫЙ"
    print("ИТОГ ДО:", verdict)


if __name__ == "__main__":
    main()
