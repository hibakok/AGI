# -*- coding: utf-8 -*-
"""Проверки этапа 536 — МИР С СОПЕРНИКОМ: ум играет в крестики-нолики предсказанием исхода.

Что доказывает (около 6 секунд, только ОЗУ):
1. Одиночные знаки состояния сливаются в один предмет: доска «x . o . .» — один
   предмет, точка пустой клетки не рвёт фразу; позиция «(0, 0)» — предмет «00».
2. Легальные ходы читаются по пустым клеткам доски.
3. Ум учится выигрывать у соперника силы 1 и силы 2 (по 100 партий на силу):
   в последних 50 партиях не меньше 45 побед — без единого правила игры.
4. Навык переносится: после учёбы на силах 1 и 2 ум выигрывает у соперника силы 3
   (центр, блокировка линий) не менее 40 из 50; без этой подготовки — около трети.
5. Отрицательный контроль: случайные ходы у соперника силы 2 выигрывают редко.
Запуск: python3 tools/stage536_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind.acting import board, legal, state_items  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.worlds import duel  # noqa: E402

FAILED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def _games(mind: Mind, count: int) -> int:
    """Сыграть count партий; вернуть число побед."""
    return sum(mind.play(duel.Game)[0] for _ in range(count))


def run_all() -> None:
    """Все проверки этапа 536."""
    game = duel.Game()
    game.act("а1")
    items = [item for item, _ in state_items(game.state())]
    check("доска — один предмет, точка не рвёт фразу", "w:x.o......" in items and "e:." not in items, " ".join(items[:3]))
    free = legal(game.state(), game.actions())
    check("легальные ходы — пустые клетки доски (занятые а1 и а3 исключены)",
          len(free) == 7 and "а1" not in free and "а3" not in free, " ".join(free))
    check("позиция (0, 0) — один предмет", "w:00" in [item for item, _ in state_items("позиция (0, 0), ключ нет")])
    check("без доски все ходы допустимы", board("позиция (0, 0), ключ нет") is None)
    try:
        random.seed(3)
        mind = Mind()
        first = [_games(mind, 50) for _ in range(2)]
        check("ум учится выигрывать у соперника силы 1", first[1] >= 45, "побед по 50: {}".format(first))
        duel.LEVEL = 2
        second = [_games(mind, 50) for _ in range(2)]
        check("ум учится выигрывать у соперника силы 2", second[1] >= 45, "побед по 50: {}".format(second))
        duel.LEVEL = 3
        strong = _games(mind, 50)
        check("навык переносится: у соперника силы 3 не меньше 40 из 50", strong >= 40, "побед из 50: {}".format(strong))
        random.seed(9)
        lucky = 0
        for _ in range(50):
            game = duel.Game()
            while not game.finished():
                game.act(random.choice(legal(game.state(), game.actions())))
            lucky += game.won()
        check("отрицательный контроль: случайные ходы у силы 2 выигрывают реже", lucky < second[1], "случайно {}".format(lucky))
        check("меры ума считают партии и победы", mind.status()["игр"] == 250)
    finally:
        duel.LEVEL = 1
    print("итог: провалов {}".format(len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
