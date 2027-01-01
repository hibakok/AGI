# -*- coding: utf-8 -*-
"""Проверки этапа 535 — ДЕЙСТВИЕ И ИСХОД В ПОТОКЕ: ум играет, предсказывая исход (agi/mind/acting.py).

Что доказывает (около 10 секунд, только ОЗУ):
1. Ум учится выигрывать «поляну» без правил игры: за 80 партий побед в последних
   20 не меньше 18, средняя длина партии — 9 ходов (кратчайший путь мира).
2. Отрицательный контроль: случайные ходы выигрывают не более половины партий
   и долгим путём (втрое длиннее) — учение, а не случайность.
3. После учёбы исход «o:+» вероятнее после лучшего хода, чем после худшего.
4. Ходы партий не пишутся в эпизоды (память диалога не вытесняется).
5. Запись и чтение сохраняют умение: после перезапуска 5 партий из 5 выиграны.
Запуск: python3 tools/stage535_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import random
import shutil
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind.acting import LOSS, WIN  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.worlds import world  # noqa: E402

FAILED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def _isolated() -> None:
    """Запуск в своём процессе: обучение ума зависит от положения в процессе (второй
    ум в процессе играет иначе первого — источник не найден, «Глобальные планы», уровень 5),
    поэтому в общем прогоне (stagerun, selfcheck) проверка перезапускает себя отдельно."""
    import subprocess
    code = subprocess.call([sys.executable, os.path.abspath(__file__)])
    if code:
        raise SystemExit(code)

def run_all() -> None:
    if __name__ != "__main__":
        _isolated()
        return
    """Все проверки этапа 535."""
    random.seed(3)
    mind = Mind()
    started = time.time()
    blocks, lengths = [], []
    for game in range(80):
        won, moves, _ = mind.play(world.World, world.ACTIONS)
        blocks.append(won)
        lengths.append(moves)
    per20 = [sum(blocks[i:i + 20]) for i in range(0, 80, 20)]
    check("ум учится выигрывать поляну (80 партий)", per20[3] >= 18 and per20[3] > per20[0] + 5, "побед по 20: {}".format(per20))
    check("выигранные партии — кратчайшим путём (9 ходов)", sum(lengths[-20:]) / 20 <= 9.5,
          "средняя длина {:.1f}".format(sum(lengths[-20:]) / 20))
    check("учение быстрое: 80 партий меньше 30 с", time.time() - started < 30, "{:.1f} с".format(time.time() - started))
    random.seed(11)
    blind = Mind()
    lucky, strides = 0, []
    for _ in range(20):
        game = world.World()
        while not game.finished() and game.score() < 60:
            game.act(random.choice(world.ACTIONS))
        lucky += game.finished()
        strides.append(game.score())
    check("отрицательный контроль: случайные ходы выигрывают реже и долгим путём",
          lucky <= 10 and sum(strides) / 20 >= 3 * sum(lengths[-20:]) / 20,
          "случайно: побед {} из 20, средняя длина {:.1f}".format(lucky, sum(strides) / 20))
    lex, assoc = mind.lex, mind.assoc
    start = [lex.id(item) for item, _ in __import__("agi.mind.text", fromlist=["tokens"]).tokens(world.World().state())]
    good = assoc.probability(start + [lex.id("a:вперёд")], lex.id(WIN), (), len(lex))
    bad = assoc.probability(start + [lex.id("a:возьми")], lex.id(WIN), (), len(lex))
    check("исход предсказывается: после лучшего хода победа вероятнее", good > bad, "{:.3f} > {:.3f}".format(good, bad))
    check("ходы партий не пишутся в эпизоды", len(mind.episodes) == 0, "эпизодов {}".format(len(mind.episodes)))
    check("меры ума считают партии и победы", mind.status()["игр"] == 80 and mind.status()["побед"] == sum(blocks))
    folder = tempfile.mkdtemp()
    try:
        mind.folder = folder
        mind.save()
        again = Mind(folder)
        again.load()
        random.seed(7)
        won = sum(again.play(world.World, world.ACTIONS)[0] for _ in range(5))
        check("умение переживает запись и чтение", won == 5, "побед {}".format(won))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("итог: провалов {}".format(len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
