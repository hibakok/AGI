# -*- coding: utf-8 -*-
"""Проверки этапа 542 — КОД СОСТОЯНИЯ (сборка частей) и ИГРА БЕЗ ОБУЧЕНИЯ.

Что доказывает (около секунды, только ОЗУ):
1. Код состояния — сборка кодов его частей (примитив для будущего переноса): та же
   доска при другой силе соперника похожа более 0,8, другая доска — слабее, чужой
   мир — почти нет.
2. Mind.play(learn=False) только играет: счёт и число предметов ума не меняются
   (инструмент честных замеров «замороженным умом»).
Перенос переходов по похожести кодов пробован (сессия 310) и убран: в изолированных
прогонах выбор хода не менял. Урок и следующий шаг — CHANGELOG 0.527.0 и планы.
Запуск: python3 tools/stage542_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import states  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.worlds import duel, world  # noqa: E402

FAILED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def run_all() -> None:
    """Все проверки этапа 542."""
    lex = Mind().lex
    start = states.state_item(duel.Game().state())[0]
    other_strength = states.state_item(duel.Game(strength=2).state())[0]
    game = duel.Game()
    game.act("а1")
    other_board = states.state_item(game.state())[0]
    field = states.state_item(world.World().state())[0]
    code = states.code(lex, start)
    same = states.alike(code, states.code(lex, other_strength))
    board = states.alike(code, states.code(lex, other_board))
    far = states.alike(code, states.code(lex, field))
    check("код состояния — сборка частей: та же доска при другой силе похожа более 0,8", same > 0.8, "{:.2f}".format(same))
    check("другая доска похожа слабее, чужой мир — почти нет", same > board > 0.5 > far, "{:.2f} > {:.2f} > {:.2f}".format(same, board, far))
    random.seed(5)
    mind = Mind()
    mind.play(duel.Game)
    tokens, rows = mind.tokens, len(mind.assoc.rows)
    mind.play(duel.Game, learn=False)
    check("play(learn=False) только играет: ум не изменился", mind.tokens == tokens and len(mind.assoc.rows) == rows)
    print("итог: провалов {}".format(len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
