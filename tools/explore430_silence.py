# -*- coding: utf-8 -*-
"""Разведка этапа 430: подбор честной батареи-молчания для проверки
контура «язык растёт сам» (молчание НЕ ищется глубиной 4, но ищется
с смонтированной опорой). Урок 421–422: арифметику батарей проверять
КОДОМ до прогона. Запуск: python tools/explore430_silence.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))


def main() -> None:
    from agi.core import forge_search
    from agi.core.forge_lang import PRIMITIVES, apply_steps, to_text

    # 1. Что реально находит поиск на батарее FLAT (этап 429)?
    flat = [("кот дом сыр", "кот дом"), ("а кот банан", "кот банан")]
    status, payload = forge_search.find("слова длиннее двух букв", flat)
    print("FLAT: {} -> {}".format(status,
                                  forge_search.describe(payload)
                                  if payload else None))

    # 2. Кандидат-молчание: 5 базовых шагов (глубина 4 не достаёт),
    #    с опорой «слова -> длиннее 2» (2 шага) — 3 шага языка,
    #    развёрнутая цена 5 <= 4 + 3.
    silence = "длинные слова наоборот слитно"
    examples = [("кот дом", "модток"), ("дом сыр", "модрыс")]
    target = (("слова", ()), ("длиннее", (2,)),
              ("перевёрнутые", ()), ("сортировка", ()), ("слитно", ()))
    for given, expected in examples:
        got = to_text(apply_steps(target, given))
        print("target {!r} -> {!r} (ожидалось {!r}) {}".format(
            given, got, expected, "OK" if got == expected else "BS!"))

    # 3. Молчание без опоры (глубина 4):
    status, payload = forge_search.find(silence, examples)
    print("SILENCE без опоры: {} {}".format(status, payload))

    # 4. С опорой (имитация бутстрапа: привязка на время поиска):
    from agi.core.forge_composite import bind, unbind
    if bind("слова длиннее двух букв", (("слова", ()), ("длиннее", (2,)))):
        try:
            status, payload = forge_search.find(silence, examples)
            print("SILENCE с опорой: {} -> {}".format(
                status, forge_search.describe(payload)
                if payload else None))
        finally:
            unbind("слова длиннее двух букв")
    print("примитивов в языке: {}".format(len(PRIMITIVES)))

    # 5. Пары этапа 430: F монтируется живым оборотом (2 шага),
    #    M — молчание (5 шагов > глубины 4), с опорой F — 2 шага.
    print()
    print("=== пары этапа 430 (F = опора, M = молчание) ===")
    f_examples = [("кот дом сыр", "кот дом"), ("а кот банан", "кот банан")]
    status, payload = forge_search.find("слова длиннее двух букв", f_examples)
    print("F (слова длиннее двух букв): {} -> {}".format(
        status, forge_search.describe(payload) if payload else None))
    m_examples = [("кот дом сыр банан", "токмод"), ("дом сыр", "модсыс")]
    status, payload = forge_search.find("длинные слова наоборот слитно",
                                        m_examples)
    print("M без опоры: {} {}".format(status, payload))
    if bind("слова длиннее двух букв", payload or ()):
        try:
            status, payload = forge_search.find(
                "длинные слова наоборот слитно", m_examples)
            print("M с опорой F: {} -> {}".format(
                status, forge_search.describe(payload) if payload else None))
        finally:
            unbind("слова длиннее двух букв")


if __name__ == "__main__":
    main()
