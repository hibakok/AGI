# -*- coding: utf-8 -*-
"""Захват эталонной батареи ответов мышления ДО рефакторинга (этап 247).

Живая проба ДО кода столпа «Единое ядро»: прогоняет diverse-набор фраз
через НАСТОЯЩЕЕ мышление (repl_learn, путь живой реплики) и печатает
(ответ, причина, уверенность) для каждой. Строки переносятся
в tools/stage247_check.py как побитовые ожидания: рефакторинг реестра
обязан сохранить поведение дословно. Проба не входит в selfcheck.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.checklib import repl_learn  # noqa: E402


def main() -> None:
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Обучение как в живой пробе: факты и уроки до вопросов.
    setup = [
        "акула это рыба",
        "рыба это животное",
        "воробей это птица",
        "москва это столица",
        "запомни город = Москва",
    ]
    for phrase in setup:
        repl_learn(phrase, state)

    battery = [
        "акула это что",
        "что такое москва",
        "акула это животное",
        "сколько будет 2+2",
        "дважды два",
        "сколько будет 2+2 и 3+3",
        "привет",
        "о чём мы говорили",
        "что ты умеешь",
        "чего ты не знаешь",
        "чему ты научился",
        "что ты знаешь про москва",
        "почему москва это столица",
        "докажи что москва это столица",
        "каких фактов не хватает чтобы связать акула и воробей",
        "ты меня понимаешь",
        "чем дышит кит",
        "абракадабра блаблабла",
        "сначала посчитай 2+2",
        "сколько будет 4 умножить на 3",
        "умножь 4 на 3",
        "сначала посчитай 2+2, потом умножь результат на 3",
        "сколько будет 10 поделить на 2",
    ]
    for phrase in battery:
        reply, reason, confidence = repl_learn(phrase, state)
        print("@PHRASE {}".format(phrase))
        print("@REPLY {}".format(" ".join(reply.split())))
        print("@REASON {}".format(reason))
        print("@CONF {}".format(confidence))


if __name__ == "__main__":
    main()
