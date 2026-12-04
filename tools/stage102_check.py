# -*- coding: utf-8 -*-
"""Проверки этапов 102–103 (выводы игрока + совместная игра — взятие R13).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage101_check.py. Способности ступени R13 (docs/Лестница
AGI.md, этаж 4 «Миры и действие»), которой недоставало до взятия:

Этап 102 — ЧЕМУ НАУЧИЛАСЬ (сценарий R13: «система честно
рассказывает, чему научилась — вывод из N попыток»):

1. Вывод строится из опыта: после научения «как ты играешь»
   и итог серии несут строку «Вывод из N попыток: к победе ведёт
   путь …» — путь настоящий (проход мира улучшенными ходами),
   число попыток настоящее (счётчик партий).
2. Побед не было — вывода нет, честная строка без выдумки.

Этап 103 — ИГРА С ЧЕЛОВЕКОМ (учение наблюдением):

3. «поиграем вместе» — партия с человеком: ходы человека фразами
   («вперёд» … «возьми»), мир отвечает, победа — итог с счётом роста.
4. Учение наблюдением: партия человека пишется в опыт игрока —
   свежий игрок (0 партий) после одной победной партии человека
   сам побеждает выученным путём.
5. «подскажи» — ход из опыта (не ход, партия живёт); «стоп» —
   партия закрыта, опыт записан; фраза без действия («что такое
   ключ») — не ход, партия живёт; серия «поиграй» честно закрывает
   живую партию.
6. Экзамен ступени живым запуском (серия без всякого человека):
   результаты растут числом — серия 1 против поздних серий,
   Агни честно рассказывает, чему научилась (вывод из попыток).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil
import tempfile
import os

from checklib import expect, flat, mind_reply, repl_learn

from agi.core import mind
from agi.core.state import AppState
from agi.worlds import joint, world
from agi.worlds.player import Player


def check_lessons_from_experience() -> None:
    """Этап 102: вывод «к победе ведёт путь» — из опыта, не выдуман."""
    state = AppState(ram=True)
    # побед не было — вывода нет, честная строка
    reply = mind_reply(state, "поиграй")
    expect("выводы: без побед — без вывода",
           "Вывод из" not in flat(reply) and "опыт" in flat(reply),
           flat(reply)[:80])
    # после научения — вывод с настоящим числом попыток
    reply = mind_reply(state, "поиграй")
    text = flat(reply)
    expect("выводы: после научения — вывод из попыток",
           "Вывод из" in text and "к победе ведёт" in text,
           text[:120])
    expect("выводы: путь настоящий (проход мира)",
           "путь" in text and "возьми" in text, text[:120])
    # рассказ «как ты играешь» несёт тот же вывод
    reply = mind_reply(state, "как ты играешь")
    text = flat(reply)
    expect("выводы: «как ты играешь» — с выводом",
           "Вывод из" in text, text[:120])


def check_joint_game() -> None:
    """Этап 103: совместная партия — ходы человека, победа, счёт роста."""
    state = AppState(ram=True)
    mind_reply(state, "поиграй")  # научим серией
    mind_reply(state, "поиграй")
    # зов совместной игры — партия открыта
    reply = mind_reply(state, "поиграем вместе")
    expect("совместная: партия открыта",
           "Совместная партия" in flat(reply)
           and state.player.game is not None, flat(reply)[:70])
    # ходы человека ведут к победе (оптимальный путь — 10 ходов)
    plan = ["вперёд", "вперёд", "вперёд", "вправо", "вправо",
            "вправо", "возьми", "влево", "влево", "влево"]
    last = ""
    for one in plan:
        last = mind_reply(state, one)
        if state.player.game is None:
            break
    text = flat(last)
    expect("совместная: победа человека — итог с числом",
           "Победа" in text and "10 ходов" in text, text[:90])
    expect("совместная: партия закрыта после победы",
           state.player.game is None, str(state.player.game))


def check_observation_learning() -> None:
    """Этап 103: учение наблюдением — путь человека становится опытом."""
    state = AppState(ram=True)
    # свежий игрок: ни одной партии
    expect("наблюдение: игрок свеж", state.player.games == 0,
           str(state.player.games))
    mind_reply(state, "поиграем вместе")
    plan = ["вперёд", "вперёд", "вперёд", "вправо", "вправо",
            "вправо", "возьми", "влево", "влево", "влево"]
    for one in plan:
        mind_reply(state, one)
        if state.player.game is None:
            break
    # одна партия человека научила: лучший путь — путь человека
    expect("наблюдение: партия человека записана",
           state.player.games == 1 and state.player.best == 10,
           "партий {}, лучший {}".format(
               state.player.games, state.player.best))
    # и игрок сам побеждает выученным путём
    won, score, _moves = state.player.play_game()
    expect("наблюдение: выученный путь побеждает сам",
           won and score <= 10, "победа {}, ходов {}".format(won, score))


def check_joint_boundaries() -> None:
    """Этап 103: границы честны — стоп, подсказка, не-ход, серия."""
    state = AppState(ram=True)
    mind_reply(state, "поиграй")
    mind_reply(state, "поиграем вместе")
    # подсказка — не ход, партия живёт
    reply = mind_reply(state, "подскажи")
    expect("границы: «подскажи» — подсказка, партия живёт",
           "опыт" in flat(reply) and state.player.game is not None,
           flat(reply)[:70])
    # фраза без действия мира — не ход, партия живёт
    mind_reply(state, "что такое ключ")
    expect("границы: не-ход не трогает партию",
           state.player.game is not None, str(state.player.game))
    # серия честно закрывает живую партию
    mind_reply(state, "поиграй")
    expect("границы: серия закрывает живую партию",
           state.player.game is None, str(state.player.game))
    # стоп — партия закрыта, опыт записан
    mind_reply(state, "поиграем вместе")
    reply = mind_reply(state, "стоп")
    expect("границы: «стоп» закрывает партию",
           "остановлена" in flat(reply) and state.player.game is None,
           flat(reply)[:70])
    # грамматика числа: «1 ход», не «1 ходов»
    expect("границы: число ходов грамотно",
           joint.steps_word(1) == "1 ход"
           and joint.steps_word(2) == "2 хода"
           and joint.steps_word(5) == "5 ходов"
           and joint.steps_word(11) == "11 ходов",
           joint.steps_word(1) + "/" + joint.steps_word(11))
    # «поиграем вместе» без зова игры — не партия
    state2 = AppState(ram=True)
    reply = mind_reply(state2, "поиграем в шахматы когда-нибудь")
    expect("границы: «поиграем в шахматы когда-нибудь» — не зов партии",
           state2.player.game is None, flat(reply)[:70])


def check_exam_r13() -> None:
    """Экзамен R13 живым запуском: серия без человека — рост числом.

    Сценарий ступени (docs/Лестница AGI.md): «в мире-испытателе
    с наградой система играет серию партий без всякого обучения
    от человека → результаты партий растут; система честно
    рассказывает, чему научилась». Рост честен числом: победы
    первой серии < победы после научения; вывод из попыток —
    в ответе.
    """
    from agi.worlds import insights_game

    state = AppState(ram=True)
    first_won = 0
    for index in range(12):
        explore = index % 3 == 0
        won, score, moves = state.player.play_game(explore=explore)
        state.player.note_game(moves, won, score, explore=explore)
        if won:
            first_won += 1
    # научение: ещё три серии
    later_won = 0
    for _ in range(3):
        for index in range(12):
            explore = index % 3 == 0
            won, score, moves = state.player.play_game(explore=explore)
            state.player.note_game(moves, won, score, explore=explore)
            if won:
                later_won += 1
    expect("экзамен: результаты растут числом",
           later_won > first_won,
           "серия 1: {} побед, серии 2–4: {} из 36".format(
               first_won, later_won))
    # честный рассказ: вывод из попыток в ответе «поиграй»
    reply = mind_reply(state, "поиграй")
    text = flat(reply)
    expect("экзамен: рассказ о научении с выводом",
           "Вывод из" in text and "попыток" in text, text[:110])


def check_persistence_joint() -> None:
    """Опыт игры (включая совместной) переживает перезапуск."""
    folder = tempfile.mkdtemp(prefix="agi_joint_")
    old_data = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        from agi.system import paths

        first = AppState()
        mind_reply(first, "поиграем вместе")
        for one in ("вперёд", "вперёд", "вперёд", "вправо",
                    "вправо", "вправо", "возьми", "влево",
                    "влево", "влево"):
            mind_reply(first, one)
            if first.player.game is None:
                break
        games, best = first.player.games, first.player.best
        second = AppState()
        expect("хранение: опыт совместной игры переживает перезапуск",
               second.player.games == games
               and second.player.best == best,
               "было {}/{}, стало {}/{}".format(
                   games, best, second.player.games,
                   second.player.best))
        # активная партия не переживает перезапуск (она живая, не опыт)
        expect("хранение: живая партия не переживает перезапуск",
               second.player.game is None, str(second.player.game))
    finally:
        if old_data is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = old_data
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Прогоняет проверки этапов 102–103 (взятие R13)."""
    check_lessons_from_experience()
    check_joint_game()
    check_observation_learning()
    check_joint_boundaries()
    check_exam_r13()
    check_persistence_joint()
