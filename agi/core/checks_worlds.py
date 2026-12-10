# -*- coding: utf-8 -*-
"""Проверки самопознания этажа миров: игра и концепции (этапы 101–107).

Вынесено из checks_self.py гигиеной потолка строк (файл вырос до 502
строк — правило методики «файл растёт — делим»; прецеденты —
checks_views.py этапа 114 и checks_bricks.py этапа 123). Ступени R13
(игра в мире-испытателе из попыток и наблюдения) и R14 (концепция
игры становится знанием и отвечает в диалоге): правило лестницы
«самопроверка покрывает новую ступень» — программа сама проверяет
умения верхних этажей, не только мастерская (tools/stage<N>_check.py).
Подключение — одной строкой в checks_self.run_self_checks: команда
«статус» и tools/selfcheck.py подхватывают автоматически (проверки
быстрые: AppState(ram=True), без файлов и консоли).
"""
from __future__ import annotations

from collections import namedtuple
from typing import List

from .state import AppState

# Результат проверки — тот же формат, что в core/selfcheck.py.
Check = namedtuple("Check", ["name", "ok", "detail"])


def check_world_playing() -> Check:
    """Проверка самопознания R13: игра в мире-испытателе (этапы 101–103).

    Ступень R13 («самопроверка покрывает новую ступень» — правило
    лестницы): программа сама проверяет умение играть — мир честен
    (состояние видно, границы отвечают), игрок учится из попыток
    (серия партий поднимает победы), диалог един («поиграй» —
    серия, «как ты играешь» — рассказ), вывод из опыта честен
    (этап 102: «к победе ведёт путь — вывод из N попыток»),
    совместная партия учит наблюдением (этап 103: путь человека
    становится опытом игрока). Проверка быстрая: ОЗУ, без файлов
    и консоли.
    """
    from ..worlds import insights_game, joint
    from ..worlds import world
    from ..worlds.player import Player

    game = world.World()
    ok = "позиция" in game.state() and not game.finished()
    # границы честны
    ok = ok and "не могу" in world.World().act("назад")
    # победа требует ключа: дойти до выхода без ключа — не победа
    straight = world.World()
    for action in ("вперёд",) * 3:
        straight.act(action)
    ok = ok and straight.position == world.EXIT_CELL \
        and not straight.finished()
    # игрок учится: серия из 24 партий поднимает победы
    player = Player()
    won_first = 0
    for index in range(12):
        explore = index % 3 == 0
        won, score, moves = player.play_game(explore=explore)
        player.note_game(moves, won, score, explore=explore)
        if won:
            won_first += 1
    won_later = 0
    for _ in range(3):
        for index in range(12):
            explore = index % 3 == 0
            won, score, moves = player.play_game(explore=explore)
            player.note_game(moves, won, score, explore=explore)
            if index % 3 != 0 and won:
                won_later += 1
    # не-разведочные партии после научения: почти все победы
    ok = ok and player.best is not None and player.best <= 11
    ok = ok and won_later >= 20  # 24 не-разведочных партий из 36
    lines = player.lines()
    ok = ok and any("партий" in line for line in lines)
    # этап 102: вывод из опыта честен — путь настоящий, число попыток
    lessons = insights_game.lessons(player)
    ok = ok and any("Вывод из" in line and "попыток" in line
                    for line in lessons)
    # этап 103: учение наблюдением — путь человека становится опытом
    fresh = Player()
    joint.start(fresh)
    for one in ("вперёд", "вперёд", "вперёд", "вправо", "вправо",
                "вправо", "возьми", "влево", "влево", "влево"):
        if fresh.game is None:
            break
        joint.human_move(fresh, one)
    ok = ok and fresh.games == 1 and fresh.best == 10
    won, score, _moves = fresh.play_game()
    ok = ok and won and score <= 10
    return Check("игра в мире", ok,
                 "мир честен, игрок учится из попыток и наблюдения")


def check_game_concept() -> Check:
    """Концепция игры в общем знании (ступень R14, этап 106).

    Ядро умения R14 — шаг 3: закономерность, найденная в опыте партий,
    становится ЗНАНИЕМ — отвечает в диалоге тем же мышлением, что
    и любые факты. Проверяется вся петля: разговор об игровом опыте
    вписывает концепцию (вид «мой вывод из игры»), вопрос о ней
    отвечает честно (пометка «проверяю ещё», уверенность «не
    уверен», источник в «почему»), занятое слово концепцией
    не становится (вывод не спорит со знанием).
    """
    from ..worlds import joint
    from . import factkind, mind, triples

    state = AppState(ram=True)

    def _human_game(moves):
        mind.think("поиграем вместе", state)
        for one in moves:
            mind.think(one, state)
            if state.player.game is None:
                break

    # две партии человека (тайная и классическая) открывают тайну
    _human_game(("вправо", "вправо", "возьми", "вперёд", "вперёд",
                 "вперёд", "вправо", "возьми", "влево", "вправо",
                 "назад"))
    _human_game(("вперёд", "вперёд", "вперёд", "вправо", "вправо",
                 "вправо", "возьми", "влево", "влево", "влево"))
    ok = triples.word_fact(state.memory, "дар пары ключ и ягода") is None
    # разговор об опыте вписывает концепцию в общее знание
    reply = mind.think("как ты играешь", state)
    ok = ok and "Концепция стала моим знанием" in reply
    fact = triples.word_fact(state.memory, "дар пары ключ и ягода")
    ok = ok and fact is not None
    if fact is not None:
        key = triples.triple_key("дар пары ключ и ягода", fact)
        ok = ok and state.memory.kind(key) == factkind.GAME
    # вопрос о концепции отвечает честно — источник и кандидат
    answer, reason, confidence = mind.think_with_source(
        "что такое дар пары ключ и ягода", state)
    ok = ok and "Мой вывод из игры (проверяю ещё)" in answer
    ok = ok and reason.startswith("мой вывод из игры")
    ok = ok and confidence == "не уверен"
    # занятое слово: пользователь знает своё — вывод не спорит
    # (этап 107: commit возвращает список — пустой, когда нечего)
    busy = AppState(ram=True)
    busy.memory.set_fact("дар пары ключ и ягода", "игра слов")
    from . import gamemind

    ok = ok and not gamemind.commit(busy)
    # этап 107 (перенос в другие миры): тот же кирпичик работает
    # и во втором мире — совместные партии в пещере открывают её
    # тайну, концепция называется из условий НОВОГО мира и отвечает
    # в диалоге тем же мышлением
    cave_state = AppState(ram=True)

    def _cave_game(moves):
        mind.think("поиграем вместе в пещере", cave_state)
        for one in moves:
            mind.think(one, cave_state)
            if cave_state.player.game is None:
                break

    _cave_game(("вперёд", "возьми", "вперёд", "вперёд", "вправо",
                "возьми", "вправо", "назад"))
    _cave_game(("вперёд", "вперёд", "вперёд", "вправо", "возьми",
                "назад", "назад", "назад", "вправо", "вправо"))
    mind.think("как ты играешь", cave_state)
    cave_fact = triples.word_fact(cave_state.memory,
                                  "дар пары кристалл и факел")
    ok = ok and cave_fact is not None
    if cave_fact is not None:
        answer, _reason, _confidence = mind.think_with_source(
            "что такое дар пары кристалл и факел", cave_state)
        ok = ok and "проход появляется" in answer
    return Check("концепция игры", ok,
                 "закономерность игры становится знанием и отвечает в диалоге")


def run_self_checks_worlds() -> List[Check]:
    """Проверки этажа миров одной строкой для checks_self.run_self_checks."""
    return [check_world_playing(), check_game_concept()]
