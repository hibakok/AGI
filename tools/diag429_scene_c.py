# -*- coding: utf-8 -*-
"""Диагностика пробы 429: почему сцена C (рост языка опорой) молчит.

Урок 207 методики: молчание не всегда рана, диагностика по КОДУ
обязательна ДО лечения. Проба 429 показала: Y («слова длиннее
одной буквы») НЕ монтировался и X после него не нашёлся. Здесь
зовём поиск кузницы напрямую и печатаем статусы.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))


def main() -> None:
    from agi.core import forge, forge_branch, forge_search

    print("=== Диагностика сцены C пробы 429 ===")
    y_examples = [("а кот", "кот"), ("и ты мы", "ты мы")]
    parsed = forge.parse("слова длиннее одной буквы: а кот = кот, и ты мы = ты мы")
    print("[Y parse] {}".format(parsed is not None and parsed[0]))
    status, payload = forge_search.find(
        "слова длиннее одной буквы", y_examples)
    print("[Y find] статус={!r} payload={!r}".format(status, payload))
    x_examples = [("а кот дом", "модток"), ("и ты мы", "ымыт"),
                   ("о сын", "ныс"), ("о кот мы", "токым")]
    status_x, payload_x = forge_search.find(
        "перевёрнутые слова без коротких слитно", x_examples)
    print("[X find плоско] статус={!r}".format(status_x))
    pillar = tuple(y_examples and () or ())
    # X с опорой Y (2 базовых шага) — как ищет кузница после монтажа Y.
    from agi.core.forge_composite import bind, unbind

    skills = (("слова длиннее одной буквы",
               (("слова", ()), ("длиннее", (1,)))),)
    bound = []
    for name, steps in skills:
        bound.append(bind(name, steps))
    try:
        status_xp, payload_xp = forge_search.find(
            "перевёрнутые слова без коротких слитно", x_examples)
        print("[X find с опорой Y] статус={!r} payload={!r}".format(
            status_xp, payload_xp and forge_search.describe(payload_xp)))
    finally:
        for name, _steps in skills:
            unbind(name)
    status_b, payload_b = forge_branch.find(
        "перевёрнутые слова без коротких слитно", x_examples)
    print("[X развилка] статус={!r}".format(status_b))


if __name__ == "__main__":
    main()
