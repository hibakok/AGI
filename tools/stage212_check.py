#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 212 (игра кормит смысл: опыт действия — тихий поток).

Ревизия 21 «Критического разбора» (11.12.2026, шестьдесят четвёртая
сессия, по коду): действие — единственный поток опыта с наградой —
оставался немым для нейро-основы. Состояния мира («ягода нет, ключ
нет, лаз нет»), действия («возьми») и предметы никогда не входили
в пространство смысла: серия «поиграй» учила игрока и писала
концепции, векторы были глухи.

ЭТАП 216 (ревизия 22 разбора) правит этот модуль ТЕМ ЖЕ ШАГОМ, каким
меняет контракт корма: слова партии живут в модели СО ЗНАКОМ
«игра:X» (изоляция вырожденного корпуса игры в своём пространстве
имён — публичная геометрия речи не трогается, живые пробы ревизии 22
нашли кластеризацию всех векторов от однородного корма), а спрос
«ягода» находит «игра:ягода» четвёртой пробой resolve (единое
восприятие живо). Проверки «knows(ягода)» стали «knows(игра:ягода)»
+ изоляция публичного словаря — новая гарантия, объявленная здесь.

Что проверяется:

1. КОРМ: после живой серии «поиграй» слова мира входят в словарь
   модели со знаком «игра:» («игра:ягода», «игра:ключ», «игра:лаз»),
   события тихих потоков растут; публичный словарь речи ЧИСТ
   (изоляция);
2. ЧИСТКА: координаты сетки («0», «2») — не смысл, в словарь
   не входят; game_words отрезает числа;
3. ДЕДУПЛИКАЦИЯ ВЗГЛЯДОВ: повтор того же взгляда не кормит
   (блуждание даёт слово-в-слово одну строку после чистки),
   смена состояния — кормит всегда;
4. ГОЛОС: слова партии отмечаются знаком «игра:» в книге
   происхождения (порождение может говорить прожитое);
5. КОНТРАКТ СЕРИИ: series_report без свидетеля — прежний вызов
   (None, обратная совместимость), со свидетелем — свидетель зовётся
   после каждой партии, текст ответа не меняется вовсе;
6. ЖИВОЙ ОБОРОТ: «поиграй» в настоящем диалоге кормит модель
   (ОЗУ-состояние, файлы не трогаются), спрос «ягода» находит
   изолированное слово (четвёртая проба resolve).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checklib import expect, mind_reply

from agi.core import embedgame
from agi.core.state import AppState
from agi.worlds import insights_game


def check_feed() -> None:
    """Корм: серия живых партий кормит модель смыслами мира (этап 216:
    изолированные слова «игра:X» — геометрия речи не трогается)."""
    state = AppState(ram=True)
    words_before = state.embed.words()
    public_before = len(state.embed.all_words())
    reply = mind_reply(state, "поиграй")
    expect("корм: серия сыграна", "Сыграла" in reply and "партий" in reply,
           reply)
    expect("корм: слова мира вошли в модель (со знаком игры)",
           state.embed.words() > words_before
           and state.embed.knows("игра:ягода")
           and state.embed.knows("игра:ключ")
           and state.embed.knows("игра:лаз"),
           "слов было {}, стало {}, знает игра:ягода={}".format(
               words_before, state.embed.words(),
               state.embed.knows("игра:ягода")))
    expect("корм: изоляция — публичный словарь речи чист",
           len(state.embed.all_words()) == public_before
           and "игра:ягода" not in state.embed.all_words(),
           "публичных было {}, стало {}".format(
               public_before, len(state.embed.all_words())))
    expect("корм: события тихих потоков выросли",
           state.embed.sense_count() > 0,
           str(state.embed.sense_count()))


def check_clean() -> None:
    """Чистка: координаты — не смысл, числа отрезаются."""
    state = AppState(ram=True)
    words = embedgame.game_words(
        state.embed, "позиция (0, 2), ягода в (0, 2), ключ в (3, 3)")
    expect("чистка: координаты отрезаны",
           words == ["позиция", "ягода", "ключ"], str(words))
    state.embed._vocab.setdefault("0", 0)  # страховка пустоты не нужна
    expect("чистка: чистые числа не проходят",
           embedgame.game_words(state.embed, "выход (3, 0)")
           == ["выход"])


def check_dedup() -> None:
    """Дедупликация: повтор взгляда не кормит, смена состояния — кормит."""
    state = AppState(ram=True)
    same = [("ключ нет, ягода нет", "вперёд"),
            ("ключ нет, ягода нет", "вперёд"),
            ("ключ нет, ягода нет", "вправо")]
    fed_same = embedgame.feed_game(state.embed, same)
    expect("дедуп: одинаковые взгляды кормятся один раз",
           fed_same == 2, str(fed_same))
    change = [("ключ нет, ягода нет", "вперёд"),
              ("ключ есть, ягода нет", "возьми")]
    count_before = state.embed.sense_count()
    fed_change = embedgame.feed_game(state.embed, change)
    expect("дедуп: смена состояния кормится всегда",
           fed_change == 2 and state.embed.sense_count() > count_before,
           "{}, {}".format(fed_change, state.embed.sense_count()))


def check_voice() -> None:
    """Голос: слова партии — со знаком «игра:» в книге происхождения."""
    state = AppState(ram=True)
    embedgame.feed_game(state.embed,
                        [("ягода нет, лаз нет", "возьми"),
                         ("ягода есть, лаз нет", "вперёд")])
    expect("голос: «игра:ягода» в книге", "игра:ягода" in state.embed._user_words)
    expect("голос: «игра:лаз» в книге", "игра:лаз" in state.embed._user_words)
    from agi.core import embedvoice
    expect("голос: слово игры звучит в догадке",
           embedvoice.voice_words(state.embed, "лаз"))


def check_series_contract() -> None:
    """Контракт серии: без свидетеля — прежний вызов, со свидетелем — зовётся."""
    first = AppState(ram=True)
    text_plain = insights_game.series_report(first.player)
    expect("контракт: серия без свидетеля играет",
           "Сыграла 12 партий" in text_plain, text_plain[:120])
    second = AppState(ram=True)
    seen = []
    text_witness = insights_game.series_report(
        second.player, on_game=lambda moves, won, score: seen.append(moves))
    expect("контракт: свидетель зовётся после каждой партии",
           len(seen) == 12 and all(seen),
           "партий: {}".format(len(seen)))
    expect("контракт: текст ответа не меняется вовсе",
           text_plain == text_witness,
           "разные тексты: {} != {}".format(text_plain[:80],
                                            text_witness[:80]))


def check_live_turn() -> None:
    """Живой оборот: «поиграй» в настоящем диалоге кормит модель."""
    from agi.console import repl

    state = AppState(ram=True)
    repl.turn("поиграй", state)
    expect("оборот: модель знает слова мира после реплики",
           state.embed.knows("игра:ягода") and state.embed.knows("игра:лаз"),
           "игра:ягода={}, игра:лаз={}".format(
               state.embed.knows("игра:ягода"),
               state.embed.knows("игра:лаз")))
    # Четвёртая проба resolve (этап 216): спрос «ягода» находит
    # изолированное «игра:ягода» — единое восприятие живо.
    expect("оборот: спрос «ягода» достаёт изолированное слово",
           state.embed.resolve("ягода") == "игра:ягода",
           str(state.embed.resolve("ягода")))
    # Пещера — тоже мир: слова пещеры входят тем же кирпичиком.
    repl.turn("поиграй в пещере", state)
    expect("оборот: слова пещеры входят тоже",
           state.embed.knows("игра:кристалл"),
           "игра:кристалл={}".format(
               state.embed.knows("игра:кристалл")))


def run_all() -> None:
    """Прогоняет проверки этапа 212 (игра кормит смысл)."""
    check_feed()
    check_clean()
    check_dedup()
    check_voice()
    check_series_contract()
    check_live_turn()
