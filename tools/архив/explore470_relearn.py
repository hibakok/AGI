#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""РАЗВЕДКА 470 — рана-3 (задел 469): смонтированный ДО роста знания
суррогат. Что происходит ПОСЛЕ роста знания?

Сценарий раны (замер 469, первая редакция сцены Б): батарея,
смонтированная строкой без знания, остаётся строкой, когда знание
выросло — «уже есть» сильнее роста.

Три дороги проверки (живой оборот, AppState(ram=True)):

- СЦЕНА А (контроль раны): смонтированный суррогат при живом
  знании отвечает свежим материалом ПО СУРРОГАТУ (ложь знания —
  рана жива ДО противоречия: система не знает, что правда выросла).
- СЦЕНА Б (переучивание): пользователь даёт НОВУЮ батарею того же
  предмета с ПРОТИВОРЕЧАЩИМ суррогату примером (ответ — НЕ первое
  слово) — путь relearn обязан заменить суррогат формой «связь»
  (шов 469 зовёт кузницу до дверей; в try_subject декларации
  первые; relearned=True → unmake старого до монтажа нового).
- СЦЕНА В (память молчания НЕ блокирует): тот же предмет после
  роста знания и без смонтированного суррогата — окно 469 уже
  мерило (сцена Б пробы 469); здесь контроль каскада.

Маркеры яруса 469 (авлос/уклос/норла/полда/чадло) — грепом
проверены (probe469_before); разведка — не батарея, стеной
новизны не сканируется.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402

SUBJECT = "кто летает быстро из"


def _teach(state) -> None:
    """Живая память: факты связей яруса 469."""
    repl_turn("авлос летает быстро", state)
    repl_turn("уклос летает быстро", state)
    repl_turn("норла летает медленно", state)
    repl_turn("полда летает медленно", state)
    repl_turn("чадло летает медленно", state)


def _kind(state, subject: str) -> str:
    """Что смонтировано: «связь» / «строка» / «нет» / «иное»."""
    if subject not in set(state.sandbox.subjects()):
        return "нет"
    module = state.sandbox.mounted_module(subject)
    steps = getattr(module, "STEPS", None)
    if isinstance(steps, list) and steps and steps[0] == "связь":
        return "связь"
    if getattr(module, "PROGRAM", None) is not None:
        return "строка"
    return "иное"


def scene_a_surrogate_answers() -> bool:
    """СЦЕНА А (контроль раны): суррогат лжёт свежим материалом."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    # батарея БЕЗ знания: двери монтируют строку (суррогат честен
    # на своих примерах — ответ всегда первое слово)
    repl_turn("кто летает быстро из: авлос норла = авлос, "
              "уклос чадло = уклос, авлос полда = авлос", state)
    kind_before = _kind(state, SUBJECT)
    # знание выросло ПОСЛЕ монтажа
    _teach(state)
    fresh = repl_turn("кто летает быстро из норла авлос", state)
    print("[А] смонтировано (до знания): {}".format(kind_before))
    print("[А] свежий вопрос (знание живо): {!r}".format(fresh[:100]))
    # суррогат «первое слово» отвечает «норла» — ложь (правда авлос)
    return fresh.rstrip(".").endswith("норла")


def scene_b_relearn_replaces() -> bool:
    """СЦЕНА Б (лечение relearn): противоречащая батарея меняет
    суррогат на форму связи (шов 469 + relearned=True)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("кто летает быстро из: авлос норла = авлос, "
              "уклос чадло = уклос, авлос полда = авлос", state)
    _teach(state)
    # НОВАЯ батарея с ПРОТИВОРЕЧИЕМ суррогату: ответ — второе слово
    answer = repl_turn("кто летает быстро из: норла авлос = авлос, "
                       "чадло уклос = уклос", state)
    kind = _kind(state, SUBJECT)
    print("[Б] ответ переучивания: {!r}".format(answer[:110]))
    print("[Б] смонтировано после: {}".format(kind))
    return kind == "связь"


def scene_c_silence_route() -> bool:
    """СЦЕНА В (контроль каскада): без смонтированного суррогата
    рост знания будит молчание (рана-2 излечена, без регресса)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    battery = ("кто летает быстро из: норла авлос чадло = авлос, "
               "уклос норла полда = уклос, норла уклос чадло = уклос")
    first = repl_turn(battery, state)
    _teach(state)
    second = repl_turn(battery, state)
    kind = _kind(state, SUBJECT)
    print("[В] молчание: {!r}".format(first[:60]))
    print("[В] после знания: {!r}".format(second[:60]))
    print("[В] смонтировано: {}".format(kind))
    return kind == "связь"


def main() -> int:
    print("=== РАЗВЕДКА 470: рана-3 — суррогат до роста знания ===")
    a = scene_a_surrogate_answers()
    b = scene_b_relearn_replaces()
    c = scene_c_silence_route()
    print()
    print("СЦЕНА А (суррогат лжёт до противоречия): {}".format(
        "ДА — рана жива (ожидаемо: система не провидец)" if a
        else "нет (неожиданно)"))
    print("СЦЕНА Б (противоречие лечит relearn): {}".format(
        "ДА — шов 469 заменяет суррогат формой" if b
        else "НЕТ — рана-3 жива и в переучивании"))
    print("СЦЕНА В (молчание просыпается):       {}".format(
        "ДА" if c else "НЕТ — регресс раны-2!"))
    return 0


if __name__ == "__main__":
    main()
