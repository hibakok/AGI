# -*- coding: utf-8 -*-
"""Проверка этапа 513 — ПОТОК ДЕЙСТВУЕТ (agi/core/streamplay.py, worlds/player.py: adviser):
обучаемая модель выбирает ходы мира из прогноза следующего слова и учится на исходе партии.

Быстрая (секунды, профиль TINY). Что доказывает:
0. ЗАПИСЬ: партия пишется в Поток каналом событий — в записи исход, состояния, действия.
1. МОЛЧИТ БЕЗ ОПЫТА: свежий Поток не предлагает хода — играет рукописный игрок.
2. УЧИТСЯ НА ИСХОДЕ: после серии с победами модель предлагает ходы выигранного пути.
3. ВЕДЁТ САМА: в свежей партии модель ведёт до ПОБЕДЫ, рукописный игрок — запасной путь.
4. ОТРИЦАТЕЛЬНЫЙ КОНТРОЛЬ: Поток, слышавший только ПРОИГРАННЫЕ партии, путь победы
   не воспроизводит — знание хода рождается из исхода, а не из одних слов состояния.
5. БАЗА: рукописный игрок один за те же 12 партий не побеждает — победы серии
   принесены предложениями модели.
Запуск: python3 tools/stage513_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.core.streamplay import StreamPlay, game_text, key  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.tokens import EVENT_ID  # noqa: E402
from agi.worlds import world  # noqa: E402
from agi.worlds.player import Player  # noqa: E402

FAILED = []
GAMES = 12          # партий серии — как в живой команде «поиграй» (player.SERIES)


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помнит провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def series(player: Player, games: int = GAMES):
    """Серия партий игроком: каждая третья — разведка (как в живой программе)."""
    for index in range(games):
        explore = index % 3 == 2   # каждая третья партия — разведка (player.EXPLORE_EVERY)
        won, score, moves = player.play_game(explore=explore)
        player.note_game(moves, won, score, explore=explore)


def lost_games(stream, count: int = 12) -> None:
    """Накормить Поток только проигранными партиями (ходы по кругу — без победы)."""
    adviser = StreamPlay(stream)
    for _ in range(count):
        game, moves, answers = world.World(), [], []
        while not game.finished() and game.steps < 40:
            state = game.state()
            action = world.ACTIONS[len(moves) % len(world.ACTIONS)]
            moves.append((state, action))
            answers.append(game.act(action))
        adviser.note(moves, game.finished(), game.score(), answers, game.layout.name)


def run_all() -> int:
    """Все проверки этапа; возврат — число провалов (0 — зелёный)."""
    del FAILED[:]
    began = time.monotonic()
    stream = Stream(TINY)
    adviser = StreamPlay(stream)
    player = Player()
    player.adviser = adviser

    # 0. Запись партии в Поток
    text = game_text("поляна", [("позиция (0, 0), ключ нет", "вперёд")], ["шаг"], True, 1)
    tokens = stream.tokens
    adviser.note([("позиция (0, 0), ключ нет", "вперёд")], True, 1, ["шаг"], "поляна")
    check("запись: в тексте исход, состояние, действие и ответ мира",
          all(word in text for word in ("победа", "позиция", "действие вперёд", "ответ шаг", "конец")), text[:90])
    check("запись: партия дошла до Потока каналом событий", stream.tokens > tokens
          and stream.history[:1] == [EVENT_ID], "токенов +{}".format(stream.tokens - tokens))

    # 1. Молчание без опыта
    silent = StreamPlay(Stream(TINY))
    check("без опыта модель молчит (ход делает рукописный игрок)",
          silent.move("позиция (0, 0), ключ нет", []) is None)

    # 2–3. Серия с победами, затем модель ведёт сама
    series(player)
    check("серия с советником: победы есть, лучший путь — 10 ходов",
          player.best is not None and player.best <= 10, "лучший {} ходов".format(player.best))
    best = None
    for explore in (False, True):
        won, score, moves = player.play_game(explore=explore)
        if won and (best is None or score < best[1]):
            best = (moves, score)
    same = sum(1 for state, action in best[0] if adviser.move(state, []) == action)
    check("учится на исходе: модель предлагает ходы выигранного пути",
          same >= 0.9 * len(best[0]), "{} из {}".format(same, len(best[0])))
    leader = Player()
    leader.adviser = adviser
    before = adviser.spoke
    won, score, moves = leader.play_game()
    share = (adviser.spoke - before) / max(1, len(moves))
    check("ведёт сама: свежая партия выиграна, ходы даёт модель",
          won and share >= 0.8, "победа за {} ходов, доля ходов модели {:.0f} %".format(score, 100 * share))
    check("числа «статуса» честны: спрошено >= предложено >= 1", adviser.asked >= adviser.spoke >= 1,
          "вопросов {}, ходов {}, партий {}".format(adviser.asked, adviser.spoke, adviser.games))
    check("строка «статуса» появляется, когда модель предложила ход", len(adviser.lines()) == 1)

    # 4. Отрицательный контроль: только проигрыши
    control = StreamPlay(Stream(TINY))
    lost_games(control.stream)
    blind = sum(1 for state, action in best[0] if control.move(state, []) == action)
    check("контроль: Поток только проигрышей путь победы не воспроизводит",
          blind <= 0.6 * len(best[0]) and blind < same, "{} из {}".format(blind, len(best[0])))

    # 5. Рукописный путь без советника — как прежде
    plain = Player()
    series(plain)
    check("база: рукописный игрок один за те же 12 партий не побеждает — победы принесла модель",
          plain.best is None and player.best is not None,
          "без советника лучший {}, с советником {}".format(plain.best, player.best))
    check("ключ различает исход: победа и проигрыш — разные слова",
          key("позиция (0, 0)", True) != key("позиция (0, 0)", False))
    print("время: {:.1f} с".format(time.monotonic() - began))
    return len(FAILED)


if __name__ == "__main__":
    sys.exit(1 if run_all() else 0)
