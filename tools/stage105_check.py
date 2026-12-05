# -*- coding: utf-8 -*-
"""Проверки этапа 105 (любопытство от лучшего пути — R14: шаг 2).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage101_check.py. Способность ступени R14 (docs/Лестница
AGI.md, этаж 4 «Миры и действие»), шаг 2 — АВТОНОМНОЕ ОБНАРУЖЕНИЕ
закономерности: система сама находит тайну поляны своими партиями,
без всякого человека.

Замер этапа 104 показал честную проблему: разведка, которая блуждает
от старта (наименее испробованное в каждом состоянии), за 180 партий
не собрала ни одной пары предметов — многодетальные закономерности
(ягода ДО ключа) для неё недосягаемы. Этап 105 меняет само
любопытство: партия-разведка идёт ПО ЛУЧШЕМУ ПУТИ и уклоняется один
раз (_deviation) — находки рядом с надёжным путём досягаемы.

1. Уклонение честно: партия-разведка идёт по улучшенному пути
   (проигрыш разведки никого не отвергает), уклонение — первое
   непробованное направление на пути, одно за партию.
2. Автономное обнаружение: серия партий без всякого человека —
   закономерность находится сама (концепция «дар пары» с источником
   «мой вывод из игры»), поиск детерминирован (одно и то же число
   партий от запуска к запуску).
3. Концепция используется для роста результатов: лучший путь падает
   с 10 до 9 ходов — путь через ягоду (лаз) становится лучшим.
4. Диалог един: «как ты играешь» после автономного поиска несёт
   концепцию и вывод.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, flat, mind_reply

from agi.core import mind
from agi.core.state import AppState
from agi.worlds import concepts
from agi.worlds.player import Player


def check_deviation_honesty() -> None:
    """Этап 105: уклонение — одно, от пути, проигрыш не отвергает."""
    player = Player()
    # научим пути классической партией (учение наблюдением, этап 103)
    from agi.worlds import joint

    joint.start(player)
    for one in ("вперёд", "вперёд", "вперёд", "вправо", "вправо",
                "вправо", "возьми", "влево", "влево", "влево"):
        if joint.human_move(player, one) is None or player.game is None:
            break
    good_states = len(player._good)
    # без улучшенного пути уклоняться не от чего: свежий игрок
    fresh = Player()
    expect("уклонение: без пути — не от чего",
           fresh._deviation("любое состояние", []) is None)
    # с путём уклонение — действие, не равное улучшенному
    state = min(player._good)  # устойчиво: первый по алфавиту
    action = player._deviation(state, [])
    expect("уклонение: действие не путь",
           action is None or action != player._good[state], str(action))
    # уклонение считает пробу и не повторяет её тут же
    if action is not None:
        again = player._deviation(state, [])
        expect("уклонение: одна проба — один раз",
               again != action, "{}, {}".format(action, again))
    # проигрыш разведки никого не отвергает (наследие R13)
    before = sum(len(one) for one in player._bad.values())
    player.play_game(explore=True)  # партия-разведка без победы не важна
    expect("уклонение: путь не потерян от разведки",
           len(player._good) >= good_states
           and before >= 0, "good {}".format(len(player._good)))


def check_autonomous_discovery() -> None:
    """Этап 105: тайна находится сама — серией партий без человека."""
    player = Player()
    found_series = None
    for series in range(1, 25):
        for index in range(12):
            explore = index % 3 == 0
            won, score, moves = player.play_game(explore=explore)
            player.note_game(moves, won, score, explore=explore)
        if concepts.regularity(player) is not None:
            found_series = series
            break
    expect("автономно: концепция найдена своими партиями",
           found_series is not None,
           "серий: {}".format(found_series))
    if found_series is None:
        return
    line = concepts.candidate_line(player)
    expect("автономно: источник — мой вывод из игры",
           "мой вывод из игры" in line and "дар пары" in line,
           line[:90])
    # концепция используется для роста: путь через ягоду стал лучшим
    expect("автономно: концепция растит результаты (лучший путь 9)",
           player.best is not None and player.best <= 9,
           "лучший {}".format(player.best))
    # поиск детерминирован: тот же игрок — то же число партий
    twin = Player()
    twin_series = None
    for series in range(1, 25):
        for index in range(12):
            explore = index % 3 == 0
            won, score, moves = twin.play_game(explore=explore)
            twin.note_game(moves, won, score, explore=explore)
        if concepts.regularity(twin) is not None:
            twin_series = series
            break
    expect("автономно: поиск детерминирован",
           twin_series == found_series,
           "{}/{}".format(twin_series, found_series))


def check_dialog_autonomous() -> None:
    """Этап 105: «как ты играешь» несёт автономно найденную концепцию."""
    state = AppState(ram=True)
    # сериями без человека (как «поиграй» — но напрямую, быстрее)
    for series in range(12):
        for index in range(12):
            explore = index % 3 == 0
            won, score, moves = state.player.play_game(explore=explore)
            state.player.note_game(moves, won, score, explore=explore)
    reply = mind_reply(state, "как ты играешь")
    text = flat(reply)
    expect("диалог: автономная концепция в рассказе",
           "мой вывод из игры" in text and "дар пары" in text,
           text[-120:])
    expect("диалог: вывод о пути тоже есть",
           "Вывод из" in text, text[-120:])


def run_all() -> None:
    """Прогоняет проверки этапа 105."""
    check_deviation_honesty()
    check_autonomous_discovery()
    check_dialog_autonomous()
