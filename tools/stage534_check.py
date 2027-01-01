# -*- coding: utf-8 -*-
"""Проверки этапа 534 — ГОЛОС УМА ПЕРВЫМ: обучаемый ум отвечает в живом обороте раньше учителя.

Сквозной прогон настоящего диалога (agi.console.repl.turn,AppState в ОЗУ, папка
данных временная). Что доказывает (секунды):
1. Утверждение ум не «отвечает»: показан ответ учителя, метки ума нет.
2. Вопрос, на который у ума есть опыт, ум отвечает сам, раньше учителя: в ответе
   метка «мой ответ из опыта», уверенность и причина.
3. Вопрос без опыта — показан ответ учителя, метки ума нет; повтор вопроса —
   тоже (отказ учителя не стал «ответом» ума).
4. Меры ума считают ответы в обороте.
Запуск: python3 tools/stage534_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["AGI_DATA"] = tempfile.mkdtemp(prefix="agi_stage534_")
os.environ["AGI_PRACTICE"] = "0"

import checklib  # noqa: E402
from agi.core.state import AppState  # noqa: E402

FAILED = []
MARK = "мой ответ из опыта"


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def run_all() -> None:
    """Все проверки этапа 534."""
    state = AppState(ram=True)
    try:
        reply = checklib.repl_turn("киты дышат лёгкими", state)
        check("утверждение — отвечает учитель, ум молчит", MARK not in reply, reply.splitlines()[0][:60])
        reply = checklib.repl_turn("кит дышат чем?", state)
        check("вопрос с опытом — ум отвечает первым", MARK in reply and reply.splitlines()[0].startswith("лёгкими"), reply.replace("\n", " | ")[:90])
        checklib.repl_turn("мой котика зовут барсик", state)
        reply = checklib.repl_turn("как зовут кота?", state)
        check("как зовут кота? — барсик голосом ума", MARK in reply and reply.splitlines()[0].startswith("барсик"), reply.replace("\n", " | ")[:90])
        first = checklib.repl_turn("стол дышит чем?", state)
        again = checklib.repl_turn("стол дышит чем?", state)
        check("вопрос без опыта — учитель, метки ума нет", MARK not in first and MARK not in again,
              again.splitlines()[0][:60])
        check("отказ учителя не стал ответом ума", not again.startswith("Мне пока"), again.splitlines()[0][:40])
        for phrase in ("дельфин это зверь", "кит это зверь"):
            checklib.repl_turn(phrase, state)
        analogy = checklib.repl_turn("дельфин дышит чем?", state)
        check("аналогия ниже порога голоса — говорит учитель", MARK not in analogy, analogy.splitlines()[0][:60])
        spoken = state.mind.status()["сказал в обороте"]
        check("меры ума считают ответы в обороте", spoken == 2, "сказал в обороте {}".format(spoken))
    finally:
        shutil.rmtree(os.environ["AGI_DATA"], ignore_errors=True)
    print("итог: провалов {}".format(len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
