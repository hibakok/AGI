# -*- coding: utf-8 -*-
"""Проверки этапа 548 — СОН С ЧЕСТНЫМИ ВОПРОСАМИ.

Что доказывает (секунды, ОЗУ):
1. сохранённый вопрос получает настоящий ответ политики до повторения;
2. принудительно пустой набор кандидатов — честный промах, а не попадание через указатель;
3. после промаха повторение тренирует векторы; самопроверка не создаёт исходы диалога;
4. восстановленная память снова отвечает верно;
5. вопрос без ответа не считается вопросом сна; меры переживают запись и чтение.

Запуск: python3 tools/stage548_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind.mind import Mind  # noqa: E402

FAILED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Печать проверки и накопление провалов."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def taught() -> Mind:
    """Ум с одной парой «вопрос → ответ» и одним вопросом без ответа."""
    mind = Mind()
    mind.hear("как зовут кота?")
    mind.hear("барсик", "агни")
    mind.hear("что такое неизвестное?")
    return mind


def run_all() -> None:
    """Все проверки этапа 548."""
    mind = taught()
    row = 0
    check("сохранённый вопрос получает настоящий ответ до повторения",
          mind._self_test(row) and mind.hits == 1 and not mind.self_misses)
    original = mind.options
    mind.options = lambda items: []
    check("пустой набор кандидатов — промах, а не попадание через указатель",
          not mind._self_test(row) and mind.self_misses == 1)
    mind.options = original
    before = mind.embed.step
    done = mind.rehearse(0.01)
    check("после промаха сон повторяет урок и тренирует векторы",
          done >= 1 and mind.embed.step > before, "шагов векторов +{}".format(mind.embed.step - before))
    check("самопроверка не создаёт ложных исходов диалога",
          mind.policy.total == 0 and mind.policy.choices == 0 and mind.policy.changed == 0)
    check("восстановленная память снова отвечает верно", mind._self_test(row))
    mind.options = lambda items: []
    choices = mind.policy.choices
    mind._self_test(row)
    check("самопроверка не меняет даже меру выборов политики", mind.policy.choices == choices)
    mind.options = original
    questions = mind.self_questions
    check("вопрос без ответа не становится вопросом сна",
          mind._self_test(2) and mind.self_questions == questions)
    folder = tempfile.TemporaryDirectory(prefix="agi548_")
    mind.folder = folder.name
    mind.save()
    again = Mind(folder.name)
    check("меры вопросов и промахов переживают запись и чтение",
          again.load() and again.self_questions == mind.self_questions
          and again.self_misses == mind.self_misses)
    folder.cleanup()
    print("итог: провалов {}".format(len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
