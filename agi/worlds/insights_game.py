# -*- coding: utf-8 -*-
"""Выводы игрока из опыта: что ведёт к победе (этап 102).

Ступень R13 «Действие в мире: игра» (docs/Лестница AGI.md), шаг 2 —
ЧТО НАУЧИЛОСЬ. Сценарий ступени требует: «система честно рассказывает,
чему научилась („действие X ведёт к награде — вывод из N попыток")».
До этого шага «как ты играешь» называла только числа (партий, лучший
путь) — числа без вывода — статистика, а не рассказ о научении.

Этап 104 (ступень R14 «Самостоятельные концепции», шаг 1): рядом
с выводами о пути итог серии несёт и КАНДИДАТ-КОНЦЕПЦИЮ — за-
кономерность мира, найденную в опыте партий (worlds/concepts.py:
«мой вывод из игры (проверяю ещё)…» с собственным названием). Так
итог серии — рассказ не только о том, КАК ходить, но и о том, ЧТО
МИР ДЕЛАЕТ: путь и закономерность — два вывода из одного опыта.

Вывод честно строится ИЗ ОПЫТА партий, а не пишется заранее:

- ПОБЕДНЫЙ ПУТЬ: прохождение мира улучшенными ходами игрока —
  то, что реально вело к победе; строится проходом по улучшенному
  опыту от стартового состояния (ход бьётся в край или путь
  обрывается — путь не собрался, честная строка без выдумки);
- ЧИСЛО ПОПЫТОК: у каждого вывода — из скольких партий он вырос
  (счётчик игрока), чтобы «вывод из N попыток» был настоящим числом;
- ЧТО ОТВЕРГНУТО: второй вывод — сколько неудачных ходов опыт
  запретил (что мешало — не делаю);
- ПОБЕД НЕ БЫЛО — вывода нет, честная строка без выдумки.

Модуль — кирпичик ветви миров (как player.py): знает игрока (его
улучшенный опыт и числа) и мир (правила прохождения); ни про память
фактов, ни про консоль. Выводы показывает мышление о игре
(core/gameplay.py) в «как ты играешь», «статусе» и после серии.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import concepts, player as player_module
from .player import Player
from .world import Layout

# Потолок показа пути: партии длиннее не печатаются ход за ходом —
# вместо них честное число («путь из 14 ходов»), рассказ не стена.
MAX_PATH_SHOWN = 12


def winning_path(player: Player,
                 layout: Layout = None) -> Optional[List[str]]:
    """Победный путь игрока: действия лучшей партии из опыта.

    Кирпичик вывода: улучшенный опыт «состояние -> действие» — путь
    от стартового состояния к победному. Путь строится честно,
    проходом мира по улучшенным ходам: состояние без улучшенного
    хода или ход в край — путь не собрался (None, без выдумки
    продолжения). Возвращает список действий или None. Этап 107:
    layout — мир, по которому собирается путь (None — «поляна»);
    опыт различает миры сам (состояния говорят на языке свойств
    своего мира).
    """
    from . import world

    if player.best is None or not player._good:
        return None
    game = world.World(layout=layout)
    path: List[str] = []
    while not game.finished() and len(path) < player_module.MAX_STEPS:
        state = game.state()
        action = player._good.get(state)
        if action is None:
            return None  # улучшенного хода нет — путь не собрался
        answer = game.act(action)
        if answer.startswith("не могу"):
            return None  # улучшенный ход бьётся в край — путь нечестен
        path.append(action)
    return path if game.finished() else None


def _compress(path: List[str]) -> List[str]:
    """Сжимает повторяющиеся ходы: «вперёд, вперёд, вперёд» -> «3×вперёд».

    Кирпичик читаемости: путь из 10 ходов — это «3×вперёд, 3×вправо,
    возьми, 3×влево», а не стена одинаковых слов. Порядок сохранён.
    """
    parts: List[str] = []
    for action in path:
        if parts and parts[-1].endswith(action):
            head = parts[-1].split("×")
            if len(head) == 2 and head[1] == action:
                parts[-1] = "{}×{}".format(int(head[0]) + 1, action)
                continue
        if parts and parts[-1] == action:
            parts[-1] = "2×{}".format(action)
            continue
        parts.append(action)
    return parts


def path_line(path: List[str]) -> str:
    """Строка пути для показа: короткий — сжатый ход за ходом, длинный — числом.

    «3×вперёд -> 3×вправо -> возьми -> 3×влево» — читаемо; путь
    из 14 ходов — «путь из 14 ходов» (стена ходов рассказом
    не считается). Пустой путь — честная пустая строка.
    """
    if not path:
        return ""
    if len(path) > MAX_PATH_SHOWN:
        return "путь из {} ходов".format(len(path))
    return "путь " + " -> ".join(_compress(path))


def lessons(player: Player, layout: Layout = None) -> List[str]:
    """Выводы игрока из опыта: строки «что ведёт к победе».

    Сценарий R13: «действие X ведёт к награде — вывод из N попыток».
    Строки строятся из настоящего опыта игрока (улучшенные ходы,
    число партий, лучший путь) — ничего не выдумано: победный путь —
    главный вывод с числом попыток; отвергнутое — второй вывод;
    побед не было — честная строка без выводов.
    """
    if player.games == 0:
        return []
    lines: List[str] = []
    if player.best is not None:
        path = winning_path(player, layout=layout)
        if path is not None:
            lines.append("Вывод из {} попыток: к победе ведёт {} "
                         "({} ходов).".format(
                             player.games, path_line(path), len(path)))
        else:
            lines.append("Победы есть (лучший путь — {} ходов), но "
                         "полного пути из улучшенных ходов ещё "
                         "не сложилось.".format(player.best))
    else:
        lines.append("Побед ещё не было — вывода из побед нет, "
                     "есть только опыт попыток.")
    rejected = sum(len(one) for one in player._bad.values())
    if rejected:
        lines.append("Что мешало — не делаю: {} неудачных ходов "
                     "опыт отверг.".format(rejected))
    return lines


def play_series(player: Player, layout: Layout = None,
                 on_game=None, game=None) -> Tuple[int, Optional[int]]:
    """Играет серию партий: (побед, лучший путь серии) — кирпичик серий.

    Серия без текста: живая просьба «поиграй» (series_report), проверки
    этапов и АВТОНОМНАЯ ПРАКТИКА при старте (этап 213) играют ОДНИМИ
    и теми же партиями — SERIES игр, разведка каждой EXPLORE_EVERY-й, опыт записывается
    note_game (победы улучшают путь, неудачи отвергаются). on_game —
    необязательный СВИДЕТЕЛЬ партии, зовётся после записи опыта
    с (ходы, победа, награда): мышление кормит нейро-основу опытом
    действия (этап 212 — embedgame.feed_game: состояния и действия
    мира становятся тихим потоком смысла); None — прежнее поведение
    без вызовов. Возвращает (побед в серии, лучший путь серии или
    None — побед не было). Потолки серии — константы игрока
    (player.SERIES, EXPLORE_EVERY): одна честная серия на любом
    вызывающем.
    """
    won_count = 0
    best: Optional[int] = None
    for index in range(player_module.SERIES):
        explore = index % player_module.EXPLORE_EVERY == 0
        won, score, moves = player.play_game(explore=explore,
                                             layout=layout, game=game)   # этап 515: иной мир — фабрикой
        player.note_game(moves, won, score, explore=explore)
        if on_game is not None:
            on_game(moves, won, score)
        if won:
            won_count += 1
            if best is None or score < best:
                best = score
    return won_count, best


def series_report(player: Player, layout: Layout = None, game=None,
                  on_game=None) -> str:   # game — фабрика иного мира (этап 515)
    """Серия партий с итогом и выводом: готовый текст (этапы 101–104).

    Общий кирпичик показа серии: SERIES партий (разведка — каждая
    EXPLORE_EVERY-я), победы, лучший путь и ВЫВОД — чему научилась
    (lessons: «к победе ведёт … — вывод из N попыток»). Этап 104:
    рядом с выводом о пути — кандидат-концепция, если закономерность
    мира уже нашлась в опыте (concepts.candidate_line: «мой вывод
    из игры (проверяю ещё)…»). Числа и выводы из настоящего опыта,
    ничего не выдумано. Этап 212: on_game — необязательный свидетель
    партии (передаётся play_series): мышление кормит нейро-основу
    состоятиями и действиями мира — опыт действия входит
    в пространство смысла; None — прежнее поведение.
    """
    won_count, best = play_series(player, layout=layout, on_game=on_game, game=game)
    from . import world as world_module

    from . import duel
    game_layout = layout if layout is not None \
        else (duel.LAYOUT if game is not None else world_module.POLYANA)
    lines = ["Сыграла {} партий в мире-испытателе «{}»:".format(
        player_module.SERIES, game_layout.name)]
    if game is not None:   # этап 515: мир с соперником — ничья — не поражение, сила соперника растёт учебной программой
        lines.append("— соперник силы {} (учебная программа растит силу, пока я проигрываю).".format(duel.LEVEL))
    if won_count == 0:
        lines.append("— побед пока нет: ходы уходили впустую, "
                     "следующая серия будет осмотрительнее.")
    else:
        lines.append("— побед: {} из {}, лучший путь — {} ходов.".format(
            won_count, player_module.SERIES, best))
    if game is None:   # выводы из опыта и кандидат-концепция — язык мира-загадки (предметы и путь)
        lines.extend(lessons(player, layout=layout))
        fresh = world_module.World(layout=layout)
        concept = concepts.candidate_line(player, fresh=fresh)
        if concept:
            lines.append(concept)
    return "\n".join(lines)
