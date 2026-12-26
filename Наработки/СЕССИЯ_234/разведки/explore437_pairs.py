# -*- coding: utf-8 -*-
"""Разведка сессии 234 (этап 436 принят): семейство «пары
ключ=значение» — следующий фронт сеятеля.

Разведка КОДОМ (методика разведок сессии 233 — Наработки/
СЕССИЯ_233/разведки/): замер БЕЗ правки программы. Вопрос:
лечит ли уже выращенный примитив «счёт_символа» семейство «пары
ключ=значение», если разбор перестанет искажать материал?

Сцены:

- A: материал молчания искажён — forge.parse режет «=» дважды:
  примеры «кот=мурка, дом=ива = 2» доходят до молчания как
  («кот», «мурка»), («дом», «ива 2») — счёт пар непредставим;
- B: честный материал (пары как ЦЕЛЫЕ строки входа, ответ —
  число пар) правдой «счёт_символа(ord('='))» выражается:
  «кот=мурка дом=ива» -> 2 — один шаг выращенного примитива;
- C: граница: ЖИВОЙ оборот (repl_turn) с батареей пар молчит
  ДО кода следующего этапа — разбор лечится отдельным шагом
  (forge.parse: split('=', 1) уже честен к вложению, но
  формат «пары ... = число» требует разбора «вход без деления»).

Вывод для следующей сессии: семейство «пары» НЕ требует нового
примитива — оно требует ЛЕЧЕНИЯ РАЗБОРА (пример «кот=мурка,
дом=ива = 2» обязан читаться как ВХОД «кот=мурка, дом=ива» и
ОТВЕТ «2», а не рваться на «кот» -> «мурка»). Правда выразима
уже выращенным счётом_символа. Правило 405 живо: собрать из
имеющихся ДО добавления нового.

Запускается:  python tools/explore437_pairs.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))


def scene_a_material() -> None:
    """A: материал молчания искажён разбором — счёт пар непредставим."""
    from agi.core import forge

    phrase = ("пары ключ значение: кот=мурка, дом=ива = 2, "
              "сон=тень, мир=ряд = 2")
    parsed = forge.parse(phrase)
    print("parse:", parsed)
    # Правильный материал был бы («кот=мурка дом=ива», «2») — пары
    # как ЦЕЛЫЕ входы; фактический — рвётся по «=» и «,».
    if parsed:
        _subject, examples = parsed
        whole = all("=" in given for given, _ in examples)
        print("A: примеры-входы содержат «=» (материал цел):", whole)


def scene_b_expressible() -> None:
    """B: честный материал правдой «счёт_символа» выражается."""
    from agi.core import forge_vocab
    from agi.core.forge_seed import SCOUNT_CODE

    forge_vocab.apply("счёт_символа", "счёт", SCOUNT_CODE, 1, "строка")
    from agi.core.forge_lang import apply_step

    cases = (("кот=мурка дом=ива", 2), ("сон=тень", 1),
             ("а=1 б=2 в=3", 3))
    ok = all(apply_step("счёт_символа", (ord("="),), given) == answer
             for given, answer in cases)
    print("B: счёт_символа(ord('=')) считает пары:", ok)
    forge_vocab.reset()  # изоляция: разведка не оставляет посева


def scene_c_live() -> None:
    """C: живой оборот молчит ДО кода следующего этапа."""
    from checklib import flat, repl_turn

    folder = tempfile.mkdtemp(prefix="agi_exp437_")
    try:
        os.environ["AGI_DATA"] = folder
        from agi.core.state import AppState

        state = AppState()
        answer = repl_turn("пары ключ значение: кот=мурка, дом=ива = 2, "
                          "сон=тень, мир=ряд = 2", state)
        print("C: живой ответ (начало):", flat(answer)[:80])
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все сцены разведки (одним вызовом)."""
    scene_a_material()
    scene_b_expressible()
    scene_c_live()


if __name__ == "__main__":
    run_all()
