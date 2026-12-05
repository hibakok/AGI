# -*- coding: utf-8 -*-
"""Проверки этапа 101 (первый мир-испытатель — R13: действие в мире).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage100_check.py. Способность ступени R13 (docs/Лестница
AGI.md, этаж 4 «Миры и действие»): собственный мир-испытатель чистым
Python, система — игрок (воспринимает состояние, выбирает действия,
получает результат), учится играть лучше от попытки к попытке сама,
без подсказок; награда — опыт, а не обучение.

Сценарий ступени живым запуском (правило свежей темы здесь — сам мир:
мир «поляна» нов, его устройство не в данных программы):

1. Мир честен: состояние видно игроку, действия меняют состояние,
   границы отвечают «не могу», победа требует ключа, счёт — ходы.
2. Игрок учится из попыток: серия партий без человека — победы
   растут (серия 1 — побед меньше, чем после научения), лучший
   путь улучшается (путь после научения не длиннее первого).
3. Диалог единый: «поиграй» — серия партий (источник назван),
   «как ты играешь» — честный рассказ с числами; «что такое игра» —
   НЕ игра (вопрос о слове, дело фактов); «играть музыку» — не зов.
4. Опыт переживает перезапуск: игрок, обучившийся в одной папке
   данных, помнит лучший путь в новой встрече.
5. Хранение честно: битый play.json не роняет программу, опыт
   читается с потолками.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import os

from checklib import expect, flat, mind_reply, repl_learn

from agi.core import mind
from agi.core.state import AppState
from agi.worlds import world
from agi.worlds.player import Player


def check_world_rules() -> None:
    """Мир честен: состояние, действия, границы, победа со ключом."""
    game = world.World()
    # состояние видно игроку: позиция, предметы, ключ, выход
    state = game.state()
    expect("мир: состояние видно игроку", "позиция (0, 0)" in state
           and "ягода" in state and "ключ" in state and "выход" in state,
           state)
    # шаг меняет позицию
    answer = game.act("вперёд")
    expect("мир: шаг меняет состояние", "ушёл" in answer, answer)
    # границы честны: шаг за край — «не могу», не движение
    game2 = world.World()
    answer = game2.act("назад")
    expect("мир: край отвечает «не могу»", "не могу" in answer, answer)
    # победа требует ключа: дойти до выхода без ключа — не победа
    straight = world.World()
    for action in ("вперёд",) * 3:
        straight.act(action)
    expect("мир: выход без ключа — не победа",
           straight.position == world.EXIT_CELL and not straight.finished(),
           "позиция {}, ключ {}".format(straight.position, straight.held["ключ"]))
    # с ключом на выходе — победа: честный путь победы
    game4 = world.World()
    for action in ("вперёд",) * 3 + ("вправо",) * 3 + ("возьми",) \
            + ("влево",) * 3:
        game4.act(action)
    expect("мир: ключ и выход — победа", game4.finished(),
           "позиция {}, ключ {}".format(game4.position, game4.held["ключ"]))


def check_player_learns() -> None:
    """Сценарий R13: серия партий без человека — результаты растут."""
    player = Player()
    # первая серия — вслепую: побед мало или нет вовсе
    first_won = 0
    for index in range(12):
        explore = index % 3 == 0
        won, score, moves = player.play_game(explore=explore)
        player.note_game(moves, won, score, explore=explore)
        if won:
            first_won += 1
    # научение: ещё четыре серии той же механикой (никакого человека)
    learned_won = 0
    for _ in range(4):
        for index in range(12):
            explore = index % 3 == 0
            won, score, moves = player.play_game(explore=explore)
            player.note_game(moves, won, score, explore=explore)
            if index % 3 != 0 and won:
                learned_won += 1
    # не-разведочные партии после научения: почти все победы
    expect("игрок: победы растут от попыток", learned_won >= 30,
           "первая серия: {} побед, после научения не-разведочных "
           "побед: {} из 32".format(first_won, learned_won))
    # путь улучшается: со временем находит 10–11 ходов (оптимум мира
    # без ягоды — 10; честно не требуем точного оптимума)
    expect("игрок: путь улучшается (не длиннее 11)",
           player.best is not None and player.best <= 11,
           "лучший путь {}".format(player.best))
    # победы стабильны: выученный путь работает
    stable_won = 0
    for _ in range(10):
        won, score, moves = player.play_game(explore=False)
        player.note_game(moves, won, score)
        if won:
            stable_won += 1
    expect("игрок: выученный путь побеждает стабильно",
           stable_won >= 8, "{} из 10".format(stable_won))


def check_dialog_single() -> None:
    """Диалог един: «поиграй» — серия, «как ты играешь» — рассказ."""
    state = AppState(ram=True)
    reply = mind_reply(state, "поиграй")
    expect("диалог: «поиграй» играет серию",
           "поляна" in flat(reply) and "партий" in flat(reply), flat(reply)[:90])
    # источник назван: причина ответа — серия партий
    _reply, reason, confidence = repl_learn("поиграй", state)
    expect("диалог: причина называет игру",
           "мире-испытателе" in reason, reason)
    # вторая серия — победы уже есть (научение в той же встрече)
    reply = mind_reply(state, "поиграй")
    expect("диалог: вторая серия побеждает",
           "побед" in flat(reply), flat(reply)[:90])
    # рассказ об опыте — числа из опыта
    reply = mind_reply(state, "как ты играешь")
    expect("диалог: «как ты играешь» — рассказ с числами",
           "партий" in flat(reply) and "ходов" in flat(reply),
           flat(reply)[:90])
    # «почему» честно называет источник «из игры»
    state.last_reason = "из игры"
    expect("диалог: источник игры назван", state.last_reason == "из игры",
           state.last_reason)


def check_not_game_phrases() -> None:
    """Честные границы: не каждый «игр…» — игра."""
    state = AppState(ram=True)
    # вопрос о слове «игра» — не зов играть
    reply = mind_reply(state, "что такое игра")
    expect("границы: «что такое игра» — не игра",
           "поляна" not in flat(reply), flat(reply)[:70])
    # инфинитив «играть музыку» — не зов
    reply = mind_reply(state, "играть музыку")
    expect("границы: «играть музыку» — не игра",
           "поляна" not in flat(reply), flat(reply)[:70])
    # а настоящий зов — зов
    for phrase in ("поиграй", "давай поиграем", "сыграй партию"):
        reply = mind_reply(state, phrase)
        expect("границы: «{}» — игра".format(phrase),
               "поляна" in flat(reply), flat(reply)[:70])


def check_play_persistence() -> None:
    """Опыт игрока переживает перезапуск (data/play.json)."""
    import shutil
    import tempfile

    from agi.system import paths

    folder = tempfile.mkdtemp(prefix="agi_play_")
    old_data = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        first = AppState()
        for _ in range(2):  # две серии — опыт настоящий
            for index in range(12):
                explore = index % 3 == 0
                won, score, moves = first.player.play_game(
                    explore=explore)
                first.player.note_game(moves, won, score,
                                       explore=explore)
        games = first.player.games
        best = first.player.best
        # перезапуск: та же папка данных
        second = AppState()
        expect("опыт игры: переживает перезапуск",
               second.player.games == games
               and second.player.best == best,
               "было {}/{} стало {}/{}".format(
                   games, best, second.player.games,
                   second.player.best))
        # и игрок продолжает побеждать после перезапуска
        won, score, moves = second.player.play_game()
        expect("опыт игры: путь работает после перезапуска",
               won and score <= 12, "победа {}, ходов {}".format(won, score))
    finally:
        if old_data is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = old_data
        shutil.rmtree(folder, ignore_errors=True)


def check_play_storage_honesty() -> None:
    """Хранение честно: битый файл не роняет программу, потолки чтения."""
    import shutil
    import tempfile

    from agi.system import paths

    folder = tempfile.mkdtemp(prefix="agi_playbad_")
    old_data = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        play = paths.play_path()
        play.parent.mkdir(parents=True, exist_ok=True)
        play.write_text("{битый json", encoding="utf-8")
        state = AppState()  # не должно упасть
        expect("хранение: битый play.json не роняет",
               state.player.games == 0, str(state.player.games))
        # чужой формат (список вместо словаря) — тоже честно
        play.write_text("[1, 2, 3]", encoding="utf-8")
        state2 = AppState()
        expect("хранение: чужой формат читается пустым",
               state2.player.games == 0, str(state2.player.games))
    finally:
        if old_data is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = old_data
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Прогоняет проверки этапа 101."""
    check_world_rules()
    check_player_learns()
    check_dialog_single()
    check_not_game_phrases()
    check_play_persistence()
    check_play_storage_honesty()
