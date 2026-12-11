# -*- coding: utf-8 -*-
"""Проверки этапа 107 (перенос в другие миры — R14: шаг 4).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage104_check.py. Способность ступени R14 (docs/Лестница
AGI.md, этаж 4 «Миры и действие»), шаг 4 — ПЕРЕНОС: «концепция
живёт в общем знании — применима и в диалоге, и в других мирах»;
второй мир со своей парой — концепция находится и там ТЕМ ЖЕ
кирпичиком (название строится из условий нового мира).

1. Правила одни на все миры: мир приходит УСТРОЙСТВОМ (Layout),
   поляна — по умолчанию, её ответы не изменились; пещера — своя
   пара (факел и кристалл), свой эффект (проход), своя геометрия
   (путь через пару 8 против 10), свои падежи в ответах мира
   («край пещеры»).
2. Перенос добычи: тот же кирпичик concepts находит закономерность
   в опыте пещеры — название из условий НОВОГО мира («дар пары
   кристалл и факел»), определение из его эффекта; опыт поляны
   даёт поляну, опыт пещеры — пещеру; смешанный опыт честен
   (чужие свойства пар не набирают).
3. Маршрут речи: «поиграем вместе в пещере» / «поиграй в пещере»
   называют мир корнем; без имени — поляна, как было.
4. Диалог един: совместные партии в пещере → разговор об опыте
   вписывает концепцию пещеры → вопрос «что такое дар пары
   кристалл и факел» отвечает ею (источник, «проверяю ещё»,
   «не уверен»); обе концепции (двух миров) живут в памяти рядом.
5. Живой запуск (ритуал ступени): программа по-настоящему играет
   с человеком в пещере, вписывает концепцию, отвечает на вопрос;
   перезапуск — знание живёт.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile

from checklib import expect, flat, mind_reply, run_program

from agi.core import mind, triples
from agi.core.state import AppState
from agi.worlds import cave, concepts, registry, world
from agi.worlds.player import Player


def _human_game(state: AppState, phrase: str, moves) -> None:
    """Совместная партия человека в названном мире: ходы фразами."""
    mind_reply(state, phrase)
    for one in moves:
        mind_reply(state, one)
        if state.player.game is None:
            break


def _cave_state_with_concept() -> AppState:
    """Состояние, где тайна пещеры открыта двумя партиями человека.

    Преемник проверки этапа 104 (для поляны): тайная партия (факел ->
    кристалл -> прогулка у прохода) + классическая (кристалл ->
    выход) дают опыту обе стороны правила — закономерность
    находится сама тем же кирпичиком.
    """
    state = AppState(ram=True)
    _human_game(state, "поиграем вместе в пещере",
                ("вперёд", "возьми", "вперёд", "вперёд", "вправо",
                 "возьми", "вправо", "назад"))
    _human_game(state, "поиграем вместе в пещере",
                ("вперёд", "вперёд", "вперёд", "вправо", "возьми",
                 "назад", "назад", "назад", "вправо", "вправо"))
    return state


def check_world_transfer() -> None:
    """Этап 107: правила одни, миры — устройством (поляна не изменилась)."""
    # поляна — по умолчанию: устройство и ответы прежние
    game = world.World()
    expect("миры: поляна — Layout по умолчанию",
           game.layout is world.POLYANA)
    expect("миры: состояние поляны не изменилось",
           game.state() == "позиция (0, 0), ягода в (0, 2), "
           "ключ в (3, 3), ключ нет, ягода нет, лаз нет, выход (3, 0), "
           "цель ягода вправо",
           game.state())
    # пещера — своё устройство: предметы, эффект, геометрия
    cave_game = cave.World()
    expect("миры: пещера — свои предметы и эффект",
           cave_game.layout is cave.CAVE
           and "факел в (1, 0)" in cave_game.state()
           and "кристалл в (3, 1)" in cave_game.state()
           and "проход нет" in cave_game.state(),
           cave_game.state())
    # границы честны и в пещере: свой падеж в ответе мира
    expect("миры: край пещеры — честный ответ",
           "не могу: край пещеры" in cave.World().act("назад"))
    expect("миры: край поляны — прежний ответ",
           "не могу: край поляны" in world.World().act("назад"))
    # победа требует кристалла: выход без него — не победа
    # (выход пещеры (0, 3) — в той же строке, что старт)
    straight = cave.World()
    for action in ("вправо", "вправо", "вправо"):
        straight.act(action)
    expect("миры: выход без кристалла — не победа",
           straight.position == cave.EXIT_CELL
           and not straight.finished(),
           "позиция {}".format(straight.position))
    # тайный путь короче: пара предметов ведёт к проходу за 8
    secret = cave.World()
    for action in ("вперёд", "возьми", "вперёд", "вперёд", "вправо",
                   "возьми", "вправо", "назад"):
        secret.act(action)
    expect("миры: путь через пару — победа за 8",
           secret.finished() and secret.score() == 8,
           "ходов {}".format(secret.score()))
    classic = cave.World()
    for action in ("вперёд",) * 3 + ("вправо",) + ("возьми",) \
            + ("назад",) * 3 + ("вправо",) * 2:
        classic.act(action)
    expect("миры: классика пещеры — победа за 10",
           classic.finished() and classic.score() == 10,
           "ходов {}".format(classic.score()))
    # предмет поднимается честно: без предмета — «не могу»
    expect("миры: подъём с пустой клетки честен",
           "не могу: тут нет предмета" in cave.World().act("возьми"))


def check_mining_transfer() -> None:
    """Этап 107: тот же кирпичик добычи — концепция из условий мира."""
    state = _cave_state_with_concept()
    # закономерность ищется тем же кирпичиком в мире пещеры
    found = concepts.regularity(state.player, fresh=cave.World())
    expect("добыча: закономерность пещеры найдена", found is not None,
           str(found))
    if found is not None:
        expect("добыча: эффект и пара — из пещеры",
               found[0] == "проход"
               and {found[1], found[2]} == {"кристалл", "факел"},
               str(found))
        expect("добыча: название построено из условий нового мира",
               concepts.name(found) == "дар пары кристалл и факел",
               concepts.name(found))
        expect("добыча: определение — из эффекта пещеры",
               concepts.definition(found)
               == "проход появляется, когда {} и {} вместе".format(
                   found[1], found[2]),
               concepts.definition(found))
    # опыта пещеры недостаточно для концепции поляны: чужой мир
    # честно молчит (его свойства в поляне не бывают)
    expect("добыча: опыт пещеры не даёт концепцию поляны",
           concepts.regularity(state.player, fresh=world.World())
           is None)
    # и наоборот: полянский опыт (преемент этапа 104) даёт поляну
    polyana = AppState(ram=True)
    _human_game(polyana, "поиграем вместе",
                ("вправо", "вправо", "возьми", "вперёд", "вперёд",
                 "вперёд", "вправо", "возьми", "влево", "вправо",
                 "назад"))
    _human_game(polyana, "поиграем вместе",
                ("вперёд", "вперёд", "вперёд", "вправо", "вправо",
                 "вправо", "возьми", "влево", "влево", "влево"))
    expect("добыча: опыт поляны даёт концепцию поляны",
           concepts.name(concepts.regularity(polyana.player))
           == "дар пары ключ и ягода")
    # смешанный опыт честен: обе концепции находятся каждая своим
    # миром, ни одна не подменяет другую
    mixed = _cave_state_with_concept()
    for one in (("вправо", "вправо", "возьми", "вперёд", "вперёд",
                 "вперёд", "вправо", "возьми", "влево", "вправо",
                 "назад"), ("вперёд", "вперёд", "вперёд", "вправо",
                            "вправо", "вправо", "возьми", "влево",
                            "влево", "влево")):
        _human_game(mixed, "поиграем вместе", one)
    expect("добыча: смешанный опыт — обе концепции честно рядом",
           concepts.name(concepts.regularity(mixed.player,
                                             fresh=world.World()))
           == "дар пары ключ и ягода"
           and concepts.name(concepts.regularity(mixed.player,
                                                 fresh=cave.World()))
           == "дар пары кристалл и факел")


def check_speech_routing() -> None:
    """Этап 107: речь называет мир корнем; без имени — поляна."""
    expect("маршрут: реестр знает оба мира",
           registry.WORLDS == (world.POLYANA, cave.CAVE))
    expect("маршрут: «в пещере» узнаётся",
           registry.mentioned("поиграем вместе в пещере") is cave.CAVE)
    expect("маршрут: «пещеру» узнаётся (любой падеж)",
           registry.mentioned("сыграй пещеру") is cave.CAVE)
    expect("маршрут: «на поляне» узнаётся",
           registry.mentioned("поиграй на поляне") is world.POLYANA)
    expect("маршрут: мир не назван — поляна по умолчанию",
           registry.mentioned("поиграем вместе") is None
           and registry.mentioned("поиграй") is None)
    # партия в пещере начинается состоянием пещеры
    state = AppState(ram=True)
    reply = mind_reply(state, "поиграем вместе в пещере")
    expect("маршрут: совместная партия открывается в пещере",
           "Совместная партия в «пещере»" in flat(reply)
           and "факел в (1, 0)" in flat(reply),
           flat(reply)[:120])
    expect("маршрут: победа объяснена предметом пещеры",
           "с кристалл" in flat(reply), flat(reply)[:200])
    # серия тоже понимает мир: «поиграй в пещере» — пещера
    fresh = AppState(ram=True)
    reply = mind_reply(fresh, "поиграй в пещере")
    expect("маршрут: серия в пещере — своим миром",
           "в мире-испытателе «пещера»" in flat(reply),
           flat(reply)[:100])
    plain = AppState(ram=True)
    reply = mind_reply(plain, "поиграй")
    expect("маршрут: серия без мира — поляна, как было",
           "в мире-испытателе «поляна»" in flat(reply),
           flat(reply)[:100])
    joint = AppState(ram=True)
    reply = mind_reply(joint, "поиграем вместе")
    expect("маршрут: партия без мира — поляна, как было",
           "Совместная партия в «поляне»" in flat(reply),
           flat(reply)[:100])


def check_dialogue_transfer() -> None:
    """Этап 107: концепция пещеры живёт в диалоге, как поляны."""
    from agi.core import factkind, gamemind

    state = _cave_state_with_concept()
    # разговор об опыте вписывает концепцию пещеры в общее знание
    reply = mind_reply(state, "как ты играешь")
    expect("диалог: разговор вписал концепцию пещеры",
           "Концепция стала моим знанием" in flat(reply)
           and "дар пары кристалл и факел" in flat(reply),
           flat(reply)[-200:])
    fact = triples.word_fact(state.memory, "дар пары кристалл и факел")
    expect("диалог: концепция в памяти", fact is not None)
    if fact is not None:
        key = triples.triple_key("дар пары кристалл и факел", fact)
        expect("диалог: вид — мой вывод из игры",
               state.memory.kind(key) == factkind.GAME,
               str(state.memory.kind(key)))
    # вопрос о концепции пещеры — честный ответ тем же мышлением
    answer, reason, confidence = mind.think_with_source(
        "что такое дар пары кристалл и факел", state)
    expect("диалог: ответ — вывод из игры",
           answer.startswith("Мой вывод из игры (проверяю ещё):")
           and "«дар пары кристалл и факел» — это — «проход" in answer,
           answer[:100])
    expect("диалог: причина и уверенность честны",
           reason.startswith("мой вывод из игры")
           and confidence == "не уверен")
    # обе концепции двух миров живут в памяти рядом (разговор
    # об опыте вписывает все найденные — commit обходит миры)
    both = _cave_state_with_concept()
    for one in (("вправо", "вправо", "возьми", "вперёд", "вперёд",
                 "вперёд", "вправо", "возьми", "влево", "вправо",
                 "назад"), ("вперёд", "вперёд", "вперёд", "вправо",
                            "вправо", "вправо", "возьми", "влево",
                            "влево", "влево")):
        _human_game(both, "поиграем вместе", one)
    reply = mind_reply(both, "как ты играешь")
    cave_fact = triples.word_fact(both.memory, "дар пары кристалл "
                                            "и факел")
    polyana_fact = triples.word_fact(both.memory, "дар пары ключ "
                                             "и ягода")
    expect("диалог: разговор вписал обе концепции",
           cave_fact is not None and polyana_fact is not None
           and "Концепция стала моим знанием" in flat(reply),
           flat(reply)[-250:])
    expect("диалог: повторный commit — не новость",
           not gamemind.commit(both))
    if polyana_fact is not None:
        answer, _reason, _confidence = mind.think_with_source(
            "что такое дар пары ключ и ягода", both)
        expect("диалог: концепция поляны отвечает рядом с пещерой",
               "«дар пары ключ и ягода» — это — «лаз" in answer,
               answer[:100])


def check_live_scenario() -> None:
    """Этап 107: живой запуск — перенос целиком (ритуал ступени).

    Встреча 1: две партии с человеком в ПЕЩЕРЕ (учение наблюдением),
    «как ты играешь» вписывает концепцию пещеры, вопрос отвечает ею.
    Встреча 2 (перезапуск): знание живёт. Параллельно в той же папке —
    партии поляны: концепции двух миров не мешают друг другу.
    """
    saved = os.environ.get("AGI_DATA")
    root = tempfile.mkdtemp(prefix="agi_stage107_")
    os.environ["AGI_DATA"] = root
    try:
        first = run_program(
            "поиграем вместе в пещере\n"
            "вперёд\nвозьми\nвперёд\nвперёд\nвправо\n"
            "возьми\nвправо\nназад\n"
            "поиграем вместе в пещере\n"
            "вперёд\nвперёд\nвперёд\nвправо\nвозьми\n"
            "назад\nназад\nназад\nвправо\nвправо\n"
            "как ты играешь\n"
            "что такое дар пары кристалл и факел\n"
            "выход\n")
        expect("сценарий: встреча 1 чиста",
               first.returncode == 0, first.stderr.strip()[:200])
        out = flat(first.stdout)
        expect("сценарий: партия шла в пещере",
               "Совместная партия в «пещере»" in out
               and "факел в (1, 0)" in out, out[:300])
        expect("сценарий: разговор вписал концепцию пещеры",
               "Концепция стала моим знанием" in out
               and "дар пары кристалл и факел" in out, out[-400:])
        expect("сценарий: вопрос отвечает концепцией пещеры",
               "Мой вывод из игры (проверяю ещё): «дар пары "
               "кристалл и факел» — это — «проход появляется" in out,
               out[-400:])
        second = run_program("что такое дар пары кристалл и факел\n"
                             "выход\n")
        expect("сценарий: встреча 2 чиста",
               second.returncode == 0, second.stderr.strip()[:200])
        expect("сценарий: концепция пещеры пережила перезапуск",
               "Мой вывод из игры (проверяю ещё): «дар пары "
               "кристалл и факел»" in flat(second.stdout),
               flat(second.stdout)[-300:])
        # партия поляны в той же папке: миры не мешают друг другу
        third = run_program("поиграем вместе\n"
                            "вперёд\nвперёд\nвперёд\nвправо\nвправо\n"
                            "вправо\nвозьми\nвлево\nвлево\nвлево\n"
                            "что такое дар пары кристалл и факел\n"
                            "выход\n")
        expect("сценарий: поляна рядом с пещерой — без помех",
               third.returncode == 0
               and "Совместная партия в «поляне»" in flat(third.stdout)
               and "Мой вывод из игры (проверяю ещё): «дар пары "
               "кристалл и факел»" in flat(third.stdout),
               flat(third.stdout)[-300:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def check_autonomous_cave() -> None:
    """Этап 107: тайна пещеры находится и АВТОНОМНО — без человека.

    Сценарий R14: «система сама обнаруживает закономерность». Для
    поляны это доказано этапом 105 (6 серий); перенос честен, только
    если тот же автономный поиск работает и в новом мире. Геометрия
    пещеры (факел рядом со стартом) делает пару досягаемой для
    разведки быстрее: серия 1 уже находит закономерность.
    """
    player = Player()
    found = None
    for _series in range(6):
        for index in range(12):
            explore = index % 3 == 0
            won, score, moves = player.play_game(explore=explore,
                                                  layout=cave.CAVE)
            player.note_game(moves, won, score, explore=explore)
        found = concepts.regularity(player, fresh=cave.World())
        if found is not None:
            break
    expect("автономно: тайна пещеры найдена без человека",
           found is not None, str(found))
    if found is not None:
        expect("автономно: концепция — из условий пещеры",
               concepts.name(found) == "дар пары кристалл и факел",
               concepts.name(found))


def run_all() -> None:
    """Все проверки этапа 107 одним вызовом (для selfcheck/stages)."""
    check_world_transfer()
    check_mining_transfer()
    check_speech_routing()
    check_dialogue_transfer()
    check_autonomous_cave()
    check_live_scenario()
