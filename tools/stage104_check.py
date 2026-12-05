# -*- coding: utf-8 -*-
"""Проверки этапа 104 (тайна поляны + кандидат-концепция — R14: шаг 1).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage101_check.py. Способность ступени R14 (docs/Лестница
AGI.md, этаж 4 «Миры и действие»), шаг 1 — мир-закономерность
и кандидат-концепция из опыта партий:

1. Мир с тайной честен: лаз открывается только когда ягода и ключ
   вместе (состояние видно игроку, ответ мира называет новое явление),
   путь через лаз короче (9 против 10), без ягоды лаз не мешает
   классической победе.
2. Добыча закономерности честна: свежий опыт — концепции нет;
   правило проверяется в обе стороны (по одному условию эффекта
   не было ни разу — иначе «только вместе» было бы ложью);
   обратные правила («есть лаз — есть и ключ») не проходят.
3. Открытие в совместной партии: одной тайной партии мало (нечем
   доказать нужность пары), после классической партии концепция
   есть — с собственным названием, объяснением и настоящими числами.
4. Показ в диалоге: «как ты играешь» и серия «поиграй» несут
   кандидата со источником «мой вывод из игры»; до опыта — честное
   молчание.

Автономное обнаружение той же закономерности (своими партиями, без
человека) — этап 105, его проверки в tools/stage105_check.py.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, flat, mind_reply

from agi.core import mind
from agi.core.state import AppState
from agi.worlds import concepts, joint, world
from agi.worlds.player import Player


def check_world_secret() -> None:
    """Этап 104: тайна мира честна — лаз только от пары, путь короче."""
    game = world.World()
    # свежий мир: лаза нет, он никому не обещан
    state = game.state()
    expect("тайна: в свежем мире лаза нет", "лаз нет" in state, state)
    # ягода без ключа — никакого лаза
    for action in ("вправо", "вправо", "возьми"):
        game.act(action)
    expect("тайна: ягода одна — лаза нет",
           game.held["ягода"] and not game.held["ключ"]
           and "лаз нет" in game.state(), game.state())
    answer = game.act("вперёд")
    expect("тайна: ход с ягодой — обычный ответ",
           "открылся" not in answer, answer)
    # ягода и ключ вместе — лаз открывается, мир его называет
    for action in ("вперёд", "вперёд", "вправо", "возьми"):
        answer = game.act(action)
    expect("тайна: пара открывает лаз",
           "поднял ключ, открылся лаз" in answer, answer)
    expect("тайна: лаз видно в состоянии",
           "лаз есть в (2, 3)" in game.state(), game.state())
    # путь через лаз короче классического: 9 против 10
    secret = world.World()
    for action in ("вправо", "вправо", "возьми", "вперёд",
                   "вперёд", "вперёд", "вправо", "возьми", "назад"):
        secret.act(action)
    expect("тайна: путь через лаз — победа за 9",
           secret.finished() and secret.score() == 9,
           "ходов {}".format(secret.score()))
    # без ягоды лаз не мешает и не помогает: классика — 10
    classic = world.World()
    for action in ("вперёд",) * 3 + ("вправо",) * 3 + ("возьми",) \
            + ("влево",) * 3:
        classic.act(action)
    expect("тайна: классика без ягоды — победа за 10",
           classic.finished() and classic.score() == 10,
           "ходов {}".format(classic.score()))


def _fake_player(states) -> Player:
    """Игрок с подсунутым опытом: состояния — как будто из партий.

    Кирпичик проверки честности добычи: опыт игрока — словари
    состояний (улучшенное/отвергнутое/испробованное); подсунутые
    состояния проверяют саму добычу — что она честна на любом опыте.
    """
    player = Player()
    for one in states:
        player._good[one] = "вперёд"
    return player


def check_mining_honest() -> None:
    """Этап 104: добыча честна — без опыта и с обманом концепции нет."""

    def _state(cell, key, berry, hole):
        parts = ["позиция {}".format(cell), "ключ есть" if key
                else "ключ нет", "ягода есть" if berry else "ягода нет",
                "лаз есть в (2, 3)" if hole else "лаз нет",
                "выход (3, 0)"]
        return ", ".join(parts)

    # свежий игрок — закономерности нет, строка кандидата пуста
    fresh = Player()
    expect("добыча: свежий опыт — без концепции",
           concepts.regularity(fresh) is None
           and concepts.candidate_line(fresh) == "")
    # честный опыт: пара всегда даёт лаз, по одному и без — никогда
    honest = [
        _state((3, 3), True, True, True),
        _state((3, 2), True, True, True),
        _state((3, 3), True, False, False),
        _state((3, 2), True, False, False),
        _state((0, 2), False, True, False),
        _state((1, 2), False, True, False),
        _state((0, 0), False, False, False),
    ]
    found = concepts.regularity(_fake_player(honest))
    expect("добыча: честный опыт — концепция есть", found is not None,
           str(found))
    if found is not None:
        expect("добыча: концепция — про лаз и пару",
               found[0] == "лаз" and {found[1], found[2]} == {"ключ",
                                                               "ягода"},
               str(found))
        expect("добыча: название построено из условий",
               concepts.name(found) == "дар пары ключ и ягода",
               concepts.name(found))
    # обман: лаз один раз открылся БЕЗ пары — «только вместе» ложно
    liar = honest + [_state((2, 2), True, False, True)]
    expect("добыча: лаз без пары — концепции нет",
           concepts.regularity(_fake_player(liar)) is None)
    # обман: пара один раз НЕ дала лаза — «вместе всегда» ложно
    liar2 = honest + [_state((3, 3), True, True, False)]
    expect("добыча: пара без лаза — концепции нет",
           concepts.regularity(_fake_player(liar2)) is None)
    # обратное правило («есть лаз — есть и ключ») не проходит:
    # состояний «лаз без ключа» не бывает, и лаз не набирает
    # свидетельств одиночества — концепция остаётся про пару
    expect("добыча: обратных правил нет",
           all(found and found[0] == "лаз"
               for found in [concepts.regularity(
                   _fake_player(honest))]))


def _human_game(state: AppState, moves) -> None:
    """Совместная партия человека: ходы фразами, как живой игрок."""
    mind_reply(state, "поиграем вместе")
    for one in moves:
        mind_reply(state, one)
        if state.player.game is None:
            break


def check_joint_discovery() -> None:
    """Этап 104: концепция открывается из партий с человеком."""
    # тайный путь с прогулкой у лаза (любопытство: посмотреть новое)
    secret_moves = ("вправо", "вправо", "возьми", "вперёд",
                    "вперёд", "вперёд", "вправо", "возьми",
                    "влево", "вправо", "назад")
    classic_moves = ("вперёд", "вперёд", "вперёд", "вправо",
                     "вправо", "вправо", "возьми", "влево",
                     "влево", "влево")
    # одной тайной партии мало: нечем доказать нужность пары
    state = AppState(ram=True)
    _human_game(state, secret_moves)
    expect("открытие: одной тайной партии мало",
           concepts.regularity(state.player) is None,
           str(concepts.regularity(state.player)))
    # классическая партия закрывает доказательство — концепция есть
    _human_game(state, classic_moves)
    found = concepts.regularity(state.player)
    expect("открытие: после классической партии — концепция",
           found is not None, str(found))
    line = concepts.candidate_line(state.player)
    expect("открытие: источник — мой вывод из игры",
           "мой вывод из игры" in line, line[:80])
    expect("открытие: проверяю ещё — кандидат, не факт",
           "проверяю ещё" in line, line[:80])
    expect("открытие: объяснение названия честно",
           "только когда оба вместе" in line, line[:80])
    expect("открытие: свидетели — настоящее число",
           "Свидетелей 2 из" in line, line[100:180])


def check_dialog_show() -> None:
    """Этап 104: диалог несёт кандидата; до опыта — честное молчание."""
    # до опыта — ни серии, ни рассказ не обещают закономерности
    fresh = AppState(ram=True)
    reply = mind_reply(fresh, "поиграй")
    expect("диалог: до опыта — молчание о концепции",
           "акономерност" not in flat(reply), flat(reply)[:70])
    reply = mind_reply(fresh, "как ты играешь")
    expect("диалог: до опыта рассказ без концепции",
           "акономерност" not in flat(reply), flat(reply)[:70])
    # после совместных партий — рассказ и серия несут кандидата
    state = AppState(ram=True)
    _human_game(state, ("вправо", "вправо", "возьми", "вперёд",
                        "вперёд", "вперёд", "вправо", "возьми",
                        "влево", "вправо", "назад"))
    _human_game(state, ("вперёд", "вперёд", "вперёд", "вправо",
                        "вправо", "вправо", "возьми", "влево",
                        "влево", "влево"))
    reply = mind_reply(state, "как ты играешь")
    text = flat(reply)
    expect("диалог: «как ты играешь» — с концепцией",
           "мой вывод из игры" in text and "дар пары" in text,
           text[-120:])
    reply = mind_reply(state, "поиграй")
    text = flat(reply)
    expect("диалог: серия — с концепцией",
           "мой вывод из игры" in text, text[-120:])


def run_all() -> None:
    """Прогоняет проверки этапа 104."""
    check_world_secret()
    check_mining_honest()
    check_joint_discovery()
    check_dialog_show()
