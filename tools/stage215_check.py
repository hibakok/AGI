#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 215 (совместная партия кормит смысл) + этапа 216 (снятый инвариант старта).

Ревизия 22 «Критического разбора» (одиннадцатая сессия после ревизии 21,
по коду и живым пробам): единственный поток действия с ЖИВЫМ человеком —
совместная партия «поиграем вместе» — не кормил нейро-основу ВООБЩЕ
(ходы писались только в таблицы игрока: проба — события восприятия 0),
а инвариант старта (этап 213) держал главный обучаемый субстрат
вдали от единственного потока опыта, растущего без человека
(между двумя запусками рос только play.json). Этап 215 закрыл первую
дыру (свидетель on_close в joint: закрытая партия кормит модель
тем же embedgame.feed_game, что и серия), этап 216 — вторую
(autonomy.practice передаёт on_game в play_series: старт кормит
смысл, инвариант концепций жив).

Что проверяется (этап 215):

1. КОНТРАКТ СВИДЕТЕЛЯ: joint.human_move без on_close — прежнее
   поведение (обратная совместимость); со свидетелем — зовётся
   при закрытии партии (победа, «стоп», потолок ходов) и НЕ зовётся,
   пока партия живёт (ходы, подсказки, не-ходы);
2. ЖИВОЙ ОБОРОТ: партия «поиграем вместе» + ходы + «стоп» кормят
   модель — слова мира входят в словарь, события тихих потоков
   растут;
3. КОРМ ЗАКРЫТИЯ НОВОЙ ИГРОЙ: живая партия, закрытая новой
   («поиграем вместе» снова или «поиграй»), кормит модель тоже —
   ни один прожитый взгляд не теряется (свидетель в drop_active);
4. ТЕКСТ НЕ МЕНЯЕТСЯ: ответы партии со свидетелем и без него
   совпадают дословно (корм — тихая учёба, поведение прежнее);
5. ГОЛОС ИГРЫ: слова партии отмечаются знаком «игра:» в книге
   происхождения (прожитое с человеком звучит в догадке).

Что проверяется (этап 216):

6. ПРАКТИКА КОРМИТ: autonomy.practice (старт) кормит модель —
   события растут, слова мира в словаре; мера речи НЕ считается
   (тихая учёба — материал, не экзамен).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checklib import expect, mind_reply, repl_turn

from agi.core import embedgame
from agi.core.state import AppState
from agi.worlds import joint


def _played_moves() -> list:
    """Ходы живой партии: старт + два хода (без победы — предсказуемо)."""
    from agi.worlds import world

    player_like = world.World(layout=world.POLYANA)
    moves = [(player_like.state(), "вперёд")]
    player_like.act("вперёд")
    moves.append((player_like.state(), "вперёд"))
    return moves


def check_contract() -> None:
    """Контракт свидетеля: зовётся при закрытии, не зовётся в живой партии."""
    from agi.worlds import world

    # Обратная совместимость: без свидетеля партия живёт как раньше.
    player = __import__("agi.worlds.player", fromlist=["Player"]).Player()
    joint.start(player)
    answer = joint.human_move(player, "вперёд")
    expect("контракт: без свидетеля ход жив",
           answer is not None and "Вы: вперёд" in answer
           and player.game is not None,
           str(answer))

    # Со свидетелем: живая партия (ход) — свидетель молчит.
    player = __import__("agi.worlds.player", fromlist=["Player"]).Player()
    joint.start(player)
    seen = []
    joint.human_move(player, "вперёд",
                     on_close=lambda moves, won: seen.append((moves, won)))
    expect("контракт: ход не закрывает партию — свидетель молчит",
           not seen and player.game is not None,
           "свидетель звался {} раз".format(len(seen)))

    # Подсказка — не ход и не закрытие.
    joint.human_move(player, "подскажи",
                     on_close=lambda moves, won: seen.append((moves, won)))
    expect("контракт: подсказка не закрывает партию", not seen,
           "свидетель звался {} раз".format(len(seen)))

    # «стоп» — закрытие: свидетель зовётся с ходами партии.
    joint.human_move(player, "стоп",
                     on_close=lambda moves, won: seen.append((moves, won)))
    expect("контракт: стоп кормит свидетеля ходами",
           len(seen) == 1 and len(seen[0][0]) == 1 and seen[0][1] is False,
           "свидетель: {}".format(seen))
    expect("контракт: партия закрыта", player.game is None)


def check_live_turn() -> None:
    """Живой оборот: партия с человеком кормит модель смыслами мира."""
    state = AppState(ram=True)
    before = state.embed.sense_count()
    words_before = len(state.embed._vocab.get("игра:ягода", "") and []) \
        or (1 if state.embed.knows("игра:ягода") else 0)
    repl_turn("поиграем вместе", state)
    repl_turn("вперёд", state)
    repl_turn("вперёд", state)
    # Живая партия ещё открыта: корм — только закрытие (этап 215);
    # события могли вырасти лишь от реплик речи, не от партии.
    expect("оборот: партия живёт — партия модель ещё не кормила",
           not state.embed.knows("игра:вперёд") or words_before,
           "игра:вперёд до закрытия: {}".format(
               state.embed.knows("игра:вперёд")))
    repl_turn("стоп", state)
    expect("оборот: закрытая партия кормит модель",
           state.embed.sense_count() > 0 and state.embed.words() > 0,
           "событий: {}".format(state.embed.sense_count()))
    # Слова мира вошли честно со знаком игры (изоляция, этап 216):
    # ягода и ключ — предметный язык поляны, живущий в своём
    # пространстве имён (публичная геометрия речи не тронута).
    expect("оборот: слова мира в модели (со знаком игры)",
           state.embed.knows("игра:ягода") and state.embed.knows("игра:ключ"),
           "игра:ягода={}, игра:ключ={}".format(
               state.embed.knows("игра:ягода"),
               state.embed.knows("игра:ключ")))


def check_close_by_new_game() -> None:
    """Закрытие новой игрой: живая партия кормит модель до конца."""
    state = AppState(ram=True)
    repl_turn("поиграем вместе", state)
    repl_turn("вперёд", state)
    sense_mid = state.embed.sense_count()
    expect("новая игра: партия жива", state.player.game is not None)
    # Новая совместная партия закрывает прежнюю — свидетель кормит.
    repl_turn("поиграем вместе", state)
    expect("новая игра: закрытие прежней партии накормило модель",
           state.embed.sense_count() > sense_mid,
           "событий было/стало: {}/{}".format(
               sense_mid, state.embed.sense_count()))

    # Серия «поиграй» закрывает живую партию тем же свидетелем.
    state = AppState(ram=True)
    repl_turn("поиграем вместе", state)
    repl_turn("вперёд", state)
    sense_mid = state.embed.sense_count()
    repl_turn("поиграй", state)
    expect("серия: закрытие живой партии кормит модель",
           state.embed.sense_count() > sense_mid,
           "событий было/стало: {}/{}".format(
               sense_mid, state.embed.sense_count()))
    # Серия кормит каждую партию (этап 212 жив): событий стало больше
    # ещё и от серии.
    expect("серия: партии серии кормят тоже",
           state.embed.sense_count() > sense_mid + 1,
           "событий: {}".format(state.embed.sense_count()))


def check_texts_unchanged() -> None:
    """Текст ответов со свидетелем и без него — дословно один."""
    plain = AppState(ram=True)
    plain_first = mind_reply(plain, "поиграем вместе")
    plain_move = repl_turn("вперёд", plain)
    plain_stop = repl_turn("стоп", plain)

    fed = AppState(ram=True)
    fed_first = mind_reply(fed, "поиграем вместе")
    fed_move = repl_turn("вперёд", fed)
    fed_stop = repl_turn("стоп", fed)

    expect("текст: правила партии не изменились",
           plain_first == fed_first,
           "{} != {}".format(plain_first[:80], fed_first[:80]))
    expect("текст: ход не изменился", plain_move == fed_move,
           "{} != {}".format(plain_move[:80], fed_move[:80]))
    expect("текст: итог не изменился", plain_stop == fed_stop,
           "{} != {}".format(plain_stop[:80], fed_stop[:80]))
    expect("текст: корм всё же случился", fed.embed.sense_count() > 0,
           "событий: {}".format(fed.embed.sense_count()))


def check_voice() -> None:
    """Голос: слова партии с человеком — со знаком «игра:» в книге."""
    from agi.core import embedvoice

    state = AppState(ram=True)
    repl_turn("поиграем вместе", state)
    repl_turn("вперёд", state)
    repl_turn("стоп", state)
    expect("голос: слова партии говорят голосом игры",
           embedvoice.voice_words(state.embed, "игра:ягода")
           or embedvoice.voice_words(state.embed, "игра:лаз"),
           "слова игры без голоса")


def check_practice_feeds() -> None:
    """Этап 216: автономная практика при старте кормит модель (мера молчит)."""
    from agi.core import autonomy

    state = AppState(ram=True)
    total_before = state.embed.total()
    line = autonomy.practice(state)
    expect("практика: события тихих потоков выросли",
           state.embed.sense_count() > 0,
           str(state.embed.sense_count()))
    expect("практика: слова мира в модели (изолированные)",
           state.embed.knows("игра:ягода") and state.embed.knows("игра:лаз")
           and state.embed.resolve("ягода") == "игра:ягода",
           "игра:ягода={}, игра:лаз={}".format(
               state.embed.knows("игра:ягода"),
               state.embed.knows("игра:лаз")))
    expect("практика: публичная геометрия речи не тронута",
           len(state.embed.all_words()) == 0,
           "публичных слов: {}".format(len(state.embed.all_words())))
    expect("практика: мера речи не считается (тихая учёба)",
           state.embed.total() == total_before,
           "реплик было/стало: {}/{}".format(
               total_before, state.embed.total()))
    expect("практика: баннер честен", line is not None
           and "сама сыграла" in line, str(line))


def run_all() -> None:
    """Прогоняет проверки этапов 215–216 (совместное действие и старт кормят смысл)."""
    check_contract()
    check_live_turn()
    check_close_by_new_game()
    check_texts_unchanged()
    check_voice()
    check_practice_feeds()
