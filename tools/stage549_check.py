# -*- coding: utf-8 -*-
"""Проверки этапа 549 — ГОЛОС НОВЫХ ИСТОЧНИКОВ ПО ДОКАЗАТЕЛЬСТВУ.

Что доказывает (секунды, ОЗУ):
1. без доказательства новый источник в живом голосе молчит, старый — говорит;
2. одна удача не открывает голос, две удачи открывают;
3. неудача снова закрывает недостаточно сильную пару;
4. перед выбором отсеивается запрещённый кандидат, поэтому допустимая альтернатива не теряется;
5. живой выбор увеличивает меру политики только один раз.

Запуск: python3 tools/stage549_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import voice  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.mind.policy import MEMORY, ORDER  # noqa: E402

FAILED = []
QUESTION = "как зовут кота?"
NEW = ("барсик", 0.9, "по предсказанию порядка слов", ORDER)
OLD = ("барсик", 0.9, "помню ответ", MEMORY)


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Печать проверки и накопление провалов."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def state(mind):
    """Минимальное состояние живого оборота."""
    return type("State", (), {"mind": mind, "mind_last": "", "mind_teacher": None})()


def run_all() -> None:
    """Все проверки этапа 549."""
    mind = Mind()
    mind.tokens = 1
    mind.options = lambda items: [NEW]
    shown = voice.first(QUESTION, "учитель", "кирпичик", state(mind))
    check("новый источник без доказательства молчит", shown == "учитель" and not mind.spoken)
    mind.policy.note(QUESTION, NEW[0], ORDER, True)
    check("одна удача ещё не доказывает пару", not mind.policy.proven(QUESTION, NEW))
    shown = voice.first(QUESTION, "учитель", "кирпичик", state(mind))
    check("после одной удачи новый источник всё ещё молчит", shown == "учитель")
    mind.policy.note(QUESTION, NEW[0], ORDER, True)
    check("две удачи доказывают пару", mind.policy.proven(QUESTION, NEW))
    shown = voice.first(QUESTION, "учитель", "кирпичик", state(mind))
    check("после двух удач новый источник говорит голосом ума",
          shown.startswith(NEW[0]) and "мой ответ из опыта" in shown and mind.spoken == 1)
    mind.policy.note(QUESTION, NEW[0], ORDER, False)
    shown = voice.first(QUESTION, "учитель", "кирпичик", state(mind))
    check("неудача снова закрывает недостаточно сильную пару", shown == "учитель" and mind.spoken == 1)
    fresh = Mind()
    fresh.tokens = 1
    fresh.policy.note(QUESTION, NEW[0], ORDER, True)
    fresh.options = lambda items: [NEW, OLD]
    shown = voice.first(QUESTION, "учитель", "кирпичик", state(fresh))
    check("запрещенный кандидат не глушит допустимую альтернативу",
          shown.startswith(OLD[0]) and "мой ответ из опыта" in shown)
    check("живой выбор политики посчитан один раз", fresh.policy.choices == 1, str(fresh.policy.choices))
    print("итог: провалов {}".format(len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
