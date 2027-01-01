# -*- coding: utf-8 -*-
"""Проверки этапа 541 — ПРОСЧЁТ: состояние одним предметом, модель переходов, просчёт вперёд.

Что доказывает (около 15 секунд, только ОЗУ):
1. Состояние мира — один предмет; по его имени состояние читается строкой (доска
   находится), поэтому воображённое состояние знает свои легальные ходы.
2. После одной партии ум точно знает переходы: после «состояние + ход» самым
   вероятным продолжением стоит настоящее следующее состояние (последний ход —
   исход партии).
3. Отрицательный контроль: переход, которого ум никогда не видел, не выдумывается —
   точного ряда нет, и просчёт ценит такой ход прямым прогнозом.
4. Крестики-нолики против соперника силы 3 С НУЛЯ (без подготовки): с просчётом ум
   не проигрывает не менее 9 из 10 уже с третьей декады; арбитраж ВЫУЧИЛ доверять
   просчёту (вес просчёта не ниже 0,6) — в мире, где грубый контекст доски не видит.
5. Отрицательный контроль: без просчёта (глубина 0) та же декада слабее.
6. «Поляна» с просчётом не хуже прежнего: 19 из 20 со второго блока (грубый контекст
   переносит опыт по позициям, просчёт не мешает).
7. Модель переходов переживает запись и чтение (store.py).
8. Диалог не задет: после партий ум слышит фразу и отвечает из опыта, предметы-
   состояния — не слова.
Запуск: python3 tools/stage541_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import random
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import foresee  # noqa: E402
from agi.mind.acting import legal  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.mind.states import is_state, state_item, state_text  # noqa: E402
from agi.worlds import duel, world  # noqa: E402

FAILED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def _duel(depth: int, games: int = 60, strength: int = 3, seed: int = 3):
    """Партий против соперника заданной силы с нуля: (не проиграно по декадам, веса арбитража)."""
    foresee.DEPTH, duel.LEVEL = depth, strength
    random.seed(seed)
    mind = Mind()
    rows = [mind.play(duel.Game)[0] for _ in range(games)]
    duel.LEVEL = 1
    blocks = [sum(rows[i:i + 10]) for i in range(0, games, 10)]
    return blocks, mind.acting.foreseer.share()


def run_all() -> None:
    """Все проверки этапа 541."""
    game = duel.Game()
    game.act("б2")
    item, kind = state_item(game.state())
    check("состояние — один предмет рода «s»", kind == "s" and is_state(item), item[:40])
    check("по имени состояния читается его доска (ход игрока и ответ соперника)",
          "x" in state_text(item) and "o" in state_text(item)
          and len(legal(state_text(item), duel.CELLS)) == state_text(item).count(".") == 7,
          state_text(item))
    random.seed(1)
    mind = Mind()
    duel.LEVEL = 1
    _, _, moves = mind.play(duel.Game)
    lex, assoc = mind.lex, mind.assoc
    exact = 0
    for number, (state_text_in, action) in enumerate(moves):
        row, r = assoc.exact([lex.id(state_item(state_text_in)[0]), lex.id("a:" + action)])
        top = max(row, key=row.get) if row else -1
        truth = state_item(moves[number + 1][0])[0] if number + 1 < len(moves) else "o:" + ("+" if mind.acting.wins else "-")
        exact += lex.name(top) == truth
    check("после одной партии переходы точны (лучшее продолжение — настоящее)", exact == len(moves), "{} из {}".format(exact, len(moves)))
    unseen = assoc.exact([lex.id(state_item(duel.Game().state())[0]), lex.id("a:в3")])
    check("отрицательный контроль: невиданный переход не выдумывается", unseen == (None, 0.0))
    blocks, share = _duel(2)
    check("крестики против силы 3 с нуля: с просчётом не проиграно не менее 9 из 10 с третьей декады",
          all(b >= 9 for b in blocks[2:]), "по декадам {}".format(blocks))
    check("арбитраж выучил доверять просчёту там, где грубый контекст слеп", share[1] >= 0.6, "веса прямой/просчёт {:.2f}/{:.2f}".format(*share))
    plain, plain_share = _duel(0)
    check("отрицательный контроль: без просчёта третья декада слабее", plain[2] < blocks[2],
          "без просчёта {} против с просчётом {}; веса {:.2f}/{:.2f}".format(plain[2], blocks[2], *plain_share))
    random.seed(3)
    field = Mind()
    foresee.DEPTH = 2
    res = [field.play(world.World, world.ACTIONS)[0] for _ in range(60)]
    won = [sum(res[i:i + 20]) for i in range(0, 60, 20)]
    check("«поляна» с просчётом: не менее 19 из 20 со второго блока", all(w >= 19 for w in won[1:]), "по блокам {}".format(won))
    folder = tempfile.mkdtemp()
    try:
        duel.LEVEL = 1
        keeper = Mind(folder)
        first = keeper.play(duel.Game)[2][0][1]
        keeper.save()
        again = Mind(folder)
        again.load()
        row, _ = again.assoc.exact([again.lex.id(state_item(duel.Game().state())[0]), again.lex.id("a:" + first)])
        check("модель переходов переживает запись и чтение", row is not None and len(row) == 1, "первый ход «{}»".format(first))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        duel.LEVEL = 1
    mind.hear("привет как дела")
    answer, _, _ = mind.answer("привет")
    check("диалог не задет: фраза услышана, есть ответ из опыта", bool(answer) and not mind._is_word(mind.lex.id(state_item(duel.Game().state())[0])), answer)
    check("меры ума считают партии", mind.status()["игр"] == 1)
    print("итог: провалов {}".format(len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
