# -*- coding: utf-8 -*-
"""Проверки самопознания (этапы 95+97, ступени R9–R10): отдельный модуль selfcheck.

Требование лестницы (введено ступенью R9, продолжено R10):
«самопроверка покрывает новую ступень» — не только мастерская
(tools/stage92_check.py, stage94_check.py, stage96_check.py), но и САМА
ПРОГРАММА проверяет свои умения этажа «Автономия»: R9 — «знать, чего
не знаю» (карта незнания, мера ценности пробела с точным вопросом);
R10 — «учиться учиться» (статистика методов: какой источник как
отвечал, где поправляли; остывание вида — Агни сам перестаёт
вписывать поправленные выводы). До этих ступеней встроенная
самопроверка останавливалась на ранних этапах (память, мышление,
цепочки) — этаж 3 начинается с того, что программа сама видит своё
незнание и свой опыт, и сама проверяет эти умения.

core/selfcheck.py держит лимит 500 строк — новые проверки живут здесь
(прецедент — checks_think.py этапа 11). Подключение — одна строка
в run_checks core/selfcheck.py: команда «статус» и tools/selfcheck.py
подхватывают их автоматически (проверки быстрые: AppState(ram=True),
без файлов и консоли).
"""
from __future__ import annotations

from collections import namedtuple
from typing import List

from .state import AppState

# Результат проверки — тот же формат, что в core/selfcheck.py.
Check = namedtuple("Check", ["name", "ok", "detail"])


def _state_with_unknowns():
    """Состояние примера: зоны спроса, связи в знании, тройка-обрыв.

    Зоны пишутся живым кирпичиком (gaps.note), тройка — set_triple:
    как в диалоге, только без консоли (это проверка ядра, не e2e).
    «берлин» — 2 зоны и 1 связь (список «города»), «облако» — 1 зона
    без связей; «город» в тройке «москва это город» без факта —
    продолжение оборвано.
    """
    from . import triples

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("города", "москва париж берлин")
    triples.set_triple(state.memory, "москва", "город")
    state.gaps.note("берлин большой")
    state.gaps.note("где находится берлин")
    state.gaps.note("что такое облако")
    return state


def check_unknownmap() -> Check:
    """Карта незнания: разделы, честность, живость (ступень R9, этап 92).

    Ядро умения R9: незнание собирается одним взглядом — зоны со
    счётчиками, слова без фактов (спрашивали, а знания нет), тройки
    без продолжения (знаю «X это Y», а про Y — ничего); стоп-слова
    не пробелы, слово со фактом не пробел, карта живая (факт закрыл
    пробел), пустая карта честно пуста.
    """
    from . import unknownmap

    state = _state_with_unknowns()
    lines = "\n".join(unknownmap.map_lines(state))
    ok = "Слепые зоны (3):" in lines \
        and "«берлин» (спрашивали в 2 зонах)" in lines \
        and "«облако» (спрашивали в 1 зоне)" in lines
    ok = ok and "Тройки без продолжения" in lines \
        and "«город» (1 тройка: «москва это город»)" in lines
    ok = ok and "«москва»" not in lines and "«сколько»" not in lines
    # Карта живая: факт о «город» закрывает оборванное продолжение.
    state.memory.set_fact("город", "крупный населённый пункт")
    ok = ok and "Тройки без продолжения" not in "\n".join(
        unknownmap.map_lines(state))
    # Пустая карта честна: ни зон, ни опыта, ни слов.
    empty = AppState(ram=True)
    ok = ok and unknownmap.map_lines(empty) == []
    return Check("карта незнания", ok,
                 "незнание одним взглядом, честно и живо")


def check_unknownvalue() -> Check:
    """Ценность пробела: мера, выбор, точный вопрос (ступень R9, этап 94).

    Система сама выбирает, что ценнее узнать (спрос × 2 + связи +
    вопросы), и сама задаёт один точный вопрос по делу: гипотеза
    соседей — подтверждение, её нет — прямой вопрос. Контрпримеры
    и поднятое не возвращаются (анти-повтор).
    """
    from . import unknownvalue

    state = _state_with_unknowns()
    # Мера: «берлин» — спрос 2 (× 2 = 4) + 1 связь = 5; «облако» — 2;
    # слово со фактом — не пробел, мера 0.
    ok = unknownvalue.score(state, "берлин") == 5 \
        and unknownvalue.score(state, "облако") == 2 \
        and unknownvalue.score(state, "москва") == 0
    # Выбор и вопрос: самый ценный — берлин, вопрос по делу.
    found = unknownvalue.best(state)
    ok = ok and found is not None and found[0] == "берлин"
    line = unknownvalue.line(state, skip=set())
    ok = ok and line.startswith("Самый важный мой пробел: «берлин»") \
        and "?" in line
    # Точный вопрос без гипотезы — прямой: «что такое X».
    ok = ok and unknownvalue.question(state, "облако").startswith(
        "Что такое «облако»")
    # Анти-повтор: поднятое не поднимается снова.
    again = unknownvalue.line(state, skip=state.insights.words())
    ok = ok and again != "" and "«берлин»" not in again
    return Check("ценность пробела", ok,
                 "самый ценный пробел и один точный вопрос")


def check_methodstats() -> Check:
    """Статистика методов: счётчики и остывание вида (ступень R10, этап 96).

    Система учится учиться: каждый ответ — событие статистики
    (по виду и уверенности), поправки считаются отдельно; вид
    с систематическими поправками (не меньше трёх И не меньше трети
    вписанных) остывает — Агни сам перестаёт вписывать такие выводы,
    строки «статуса» называют числа честно.
    """
    from . import answerkind
    from .methodstats import MethodStats

    stats = MethodStats()
    stats.note_answer("урок", "уверен")
    stats.note_answer("урок", "не уверен")
    ok = stats.count("урок") == 2 and stats.count("урок", "уверен") == 1
    # Остывание: две поправки — мало; три при одном вписанном — остыл;
    # три из двенадцати — не систематические.
    for _ in range(2):
        stats.note_correction(answerkind.SELF_DERIVED)
    ok = ok and not stats.cooled(answerkind.SELF_DERIVED)
    stats.note_correction(answerkind.SELF_DERIVED)
    ok = ok and stats.cooled(answerkind.SELF_DERIVED)
    rare = MethodStats()
    for _ in range(12):
        rare.note_commit(answerkind.SELF_DERIVED)
    for _ in range(3):
        rare.note_correction(answerkind.SELF_DERIVED)
    ok = ok and not rare.cooled(answerkind.SELF_DERIVED)
    # Показ: строки со статистикой и честной строкой об остывании.
    lines = "\n".join(stats.lines())
    ok = ok and "поправляли 3 раз" in lines and "сам не вписываю" in lines
    return Check("статистика методов", ok,
                 "какой источник как отвечал, вид сам остывает")


def run_self_checks() -> List[Check]:
    """Проверки самопознания и статистики для «статуса» (R9–R10)."""
    return [check_unknownmap(), check_unknownvalue(), check_methodstats()]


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


def run_self_checks() -> List[Check]:
    """Проверки самопознания, статистики и игры для «статуса»."""
    return [check_unknownmap(), check_unknownvalue(),
            check_methodstats(), check_world_playing()]
