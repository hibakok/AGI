# -*- coding: utf-8 -*-
"""Проверка этапа 515 — МИР С СОПЕРНИКОМ (agi/worlds/duel.py): крестики-нолики в контуре действия.

Быстрая (секунды, профиль TINY). Что доказывает:
0. МИР: победа, ничья и поражение различаются; ничья — не поражение (won).
1. СОПЕРНИК — часть мира: два «x» в ряд закрываются, свой выигрыш берётся.
2. ЗАПИСЬ: партия пишется в Поток с именем мира «крестики»; ходы — слова-клетки.
3. УЧЕБНАЯ ПРОГРАММА: сила соперника растёт, пока игрок не перестанет проигрывать;
   с нуля на силе 3 непроигранных нет, с программой — 9+ из 12 к четвёртой серии.
4. КОНТУР: тому же состоянию условие «победа» даёт ход выигрыша, условие
   «проигрыш» — ход проигрыша: выбор модели идёт от исхода, а не от слов состояния.
Запуск: python3 tools/stage515_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("AGI_STREAM_TINY", "1")   # малая модель: проверка — секунды

from agi.core.streamplay import StreamPlay, game_text  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.worlds import duel, insights_game  # noqa: E402
from agi.worlds.player import Player  # noqa: E402

FAILED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def kept_game(player: Player, tries: int = 30):
    """Первая непроигранная партия игрока: (ходы, победа, счёт) или None."""
    for _ in range(tries):
        won, score, moves = player.play_game(game=duel.Game)
        if won:
            return moves, won, score
    return None


def run_all() -> int:
    """Все проверки этапа; возврат — число провалов (0 — зелёный)."""
    del FAILED[:]
    began = time.monotonic()

    # 0–1. Мир и соперник
    game = duel.Game(strength=3)
    for cell in ("а1", "а2", "б1"):
        game.act(cell)
    check("мир: соперник закрывает ряд и выигрывает — партия окончена проигрышем",
          game.finished() and not game.won() and game.board[4] == "o" and game.board[2] == "o",
          game.state())
    block = duel.Game(strength=2)
    block.board, block.moves = ["x", "x", ".", ".", "o", ".", ".", ".", "."], 3
    check("соперник: два «x» в ряд закрываются", duel.CELLS[block._answer()] == "а3")
    win = duel.Game(strength=3)
    win.board, win.moves = ["o", ".", "x", ".", "o", ".", "x", ".", "."], 4
    check("соперник: свой выигрыш берётся раньше помехи", duel.CELLS[win._answer()] == "в3")
    weak = duel.Game(strength=0)
    weak.board, weak.moves = ["x", "x", ".", ".", "o", ".", ".", ".", "."], 3
    code = 1 * 1 + 2 * 1 + 5 * 2   # x в а1 -> 1, x в а2 -> 2, o в б2 -> 10
    check("сила 0: выбор — функция доски, без помехи и выигрыша",
          duel.CELLS[weak._answer()] == duel.CELLS[[i for i in range(9) if weak.board[i] == "."][code % 6]]
          and weak._answer() == weak._answer())
    check("мир: ходы — слова-клетки, имя мира «крестики»", duel.Game().actions() == duel.CELLS and game.layout.name == "крестики")

    # 2. Запись партии
    stream = Stream(TINY)
    adviser = StreamPlay(stream)
    opener = duel.Game().state()
    adviser.note([(opener, "а1")], True, 1, ["поставил x в а1"], "крестики")
    text = game_text("крестики", [(opener, "а1")], ["поставил x в а1"], True, 1)
    check("запись: в тексте мир, победа, доска, ход-клетка и ответ мира",
          all(word in text for word in ("крестики", "победа", "доска", "действие а1", "ответ поставил")), text[:100])

    # 3. Контур: учебная программа (сила соперника растёт с игроком), затем мера на силе 3
    duel.LEVEL = 1
    player = Player()
    player.adviser = adviser
    level_log = []   # (сила, непроиграно) по сериям — для честного отчёта

    def witness(moves, won, score) -> None:
        level_log.append(duel.LEVEL)   # свидетель серии: серия идёт (записи в Поток — adviser.note игрока)

    path = []
    for _ in range(8):
        kept, _best = insights_game.play_series(player, on_game=witness, game=duel.Game)
        path.append((duel.LEVEL, kept))
        if kept * 2 >= insights_game.player_module.SERIES and duel.LEVEL < 3:
            duel.LEVEL += 1
    check("учебная программа: сила растёт с игроком, на силе 3 — 9+ непроигранных из 12",
          path[-1][0] == 3 and path[-1][1] >= 9 and path[0][1] >= 6,
          " -> ".join("сила {}: {}".format(*one) for one in path))
    check("зачем программа: с нуля на силе 3 игрок непроигранных почти не берёт",
          insights_game.play_series(Player(), game=duel.Game)[0] <= 2)
    found = kept_game(player)
    moves = found[0] if found else []
    check("контур: после серий игрок берёт ходы мира, непроигранная партия есть",
          bool(moves) and len(moves) <= 5 and player.actions == duel.CELLS and player.world_name == "крестики",
          "ходов {}".format(len(moves)))
    # Условие исхода — прямо: одно состояние, два исхода, два хода
    fork = "доска . . . . . . . . . ходов 0 соперник сила 3"
    ladder = StreamPlay(Stream(TINY))
    ladder.note([(fork, "а1")], True, 1, ["поставил x в а1"], "крестики")
    ladder.note([(fork, "в3")], False, 1, ["поставил x в в3"], "крестики")
    check("условие исхода: тому же состоянию — «победа» даёт ход выигрыша, «проигрыш» — ход проигрыша",
          ladder.move(fork, [], duel.CELLS) == "а1" and ladder.move(fork, [], duel.CELLS, won=False) == "в3",
          "{} / {}".format(ladder.move(fork, [], duel.CELLS), ladder.move(fork, [], duel.CELLS, won=False)))
    check("строка «статуса» называет игру модели", len(adviser.lines()) == 1, adviser.lines()[0] if adviser.lines() else "")
    duel.LEVEL = 1

    # 4. Без советника — рукописный игрок тоже играет (запасной путь)
    plain = Player()
    kept_plain, _ = insights_game.play_series(plain, game=duel.Game)
    check("запасной путь: рукописный игрок без модели играет серию до конца", plain.games == insights_game.player_module.SERIES,
          "непроиграно {}".format(kept_plain))
    print("время: {:.1f} с".format(time.monotonic() - began))
    return len(FAILED)


if __name__ == "__main__":
    sys.exit(1 if run_all() else 0)
