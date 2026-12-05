# -*- coding: utf-8 -*-
"""Проверки самопознания и роста (этапы 95+97+108–111): отдельный модуль selfcheck.

Требование лестницы (введено ступенью R9, продолжено R10 и R15):
«самопроверка покрывает новую ступень» — не только мастерская
(tools/stage<N>_check.py), но и САМА ПРОГРАММА проверяет свои умения
верхних этажей: R9 — «знать, чего не знаю» (карта незнания, мера
ценности пробела с точным вопросом); R10 — «учиться учиться»
(статистика методов: какой источник как отвечал, где поправляли;
остывание вида — Агни сам перестаёт вписывать поправленные выводы);
R15 — целостность (летопись роста, разница себя между встречами
со ссылкой на рост в диалоге, пределы честности как пределы —
этап 111); этаж 4 — миры (игра из попыток и наблюдения, концепции
игры в общем знании). До этих ступеней встроенная самопроверка
останавливалась на ранних этапах (память, мышление, цепочки).

core/selfcheck.py держит лимит 500 строк — новые проверки живут здесь
(прецедент — checks_think.py этапа 11; этап 114 продолжил деление:
проверки ветви мнений R16 переехали в checks_views.py). Подключение —
одна строка в run_checks core/selfcheck.py: команда «статус» и
tools/selfcheck.py подхватывают их автоматически (проверки быстрые:
AppState(ram=True), без файлов и консоли).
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


def check_bio() -> Check:
    """Летопись роста: события научения и автобиография (R15, этап 108).

    Ступень R15 «Целостность»: система знает, какой была и чем стала.
    Проверка ядра: новое знание из разговора — событие летописи
    (повтор — не новость), вопрос «чему ты научился» отвечает
    по летописи (за последние N встреч — события этих встреч),
    «за последнюю встречу» — одна встреча, пустая летопись честно
    пуста. Проверка быстрая: ОЗУ, без файлов и консоли.
    """
    from . import bio, mind

    state = AppState(ram=True)
    mind.think("вильнюс это столица литвы", state)
    events = state.bio.events()
    ok = len(events) == 1 and events[0][1] == "из разговора" \
        and "вильнюс" in events[0][2]
    # Повтор услышанного — не новость: событие одно.
    mind.think("вильнюс это столица литвы", state)
    ok = ok and len(state.bio.events()) == 1
    # Автобиография: вопрос отвечает по летописи с меткой встречи.
    short = mind.think("чему ты научился", state)
    ok = ok and "летопись роста" in short and "вильнюс" in short
    one = mind.think("чему ты научился за последнюю встречу", state)
    ok = ok and "вильнюс" in one and "за последние 1 встречу" in one
    many = mind.think("чему ты научился за последние 7 встреч", state)
    ok = ok and "встреч в летописи всего 1" in many
    # Пустая летопись честно пуста (и подсказывает путь потока).
    empty = mind.think("чему ты научился", AppState(ram=True))
    ok = ok and "пока пуста" in empty
    return Check("летопись роста", ok,
                 "автобиография научения без потолка выжимки")


def check_growth() -> Check:
    """Разница себя между встречами (R15, этап 109).

    Ступень R15 «Целостность»: система знает, какой была и чем стала.
    Проверка ядра: пустая летопись честно «не с чем сравнивать»
    (с подсказкой пути потока), одна встреча — честное «разница пока
    не выросла» с событием той встречи. Проверка быстрая: ОЗУ, без
    файлов и консоли (разница многих встреч — в проверке этапа
    tools/stage109_check.py).
    """
    from . import growth, mind

    state = AppState(ram=True)
    empty = mind.think("какой ты была", state)
    ok = "не с чем себя сравнивать" in empty \
        and "без всякой команды" in empty
    # Одно знание — одна встреча в летописи: разницы ещё нет.
    mind.think("трал это сетка для ловли рыбы", state)
    one = mind.think("какой ты была", state)
    ok = ok and "разница" in one and "трал" in one
    ok = ok and "не выросла" in one
    # Разбор вопроса: обороты и точка в прошлом.
    ok = ok and growth.asking("как ты изменилась") == 0 \
        and growth.asking("какой ты была 3 встречи назад") == 3 \
        and growth.asking("какой ты была в школе") is None
    # Ссылка на рост (этап 110): былой вопрос + новое знание — строка
    # в ответе (журнал прошлой встречи + летопись текущей).
    state.journal.write_user("что такое трал")
    state.journal.write_note("=== сессия 01.01.2026 10:00:00 ===")
    mind.think("трал это сетка для ловли рыбы", state)
    asked = mind.think("что такое трал", state)
    ok = ok and "тогда я этого не знал" in asked \
        and "теперь знаю" in asked
    return Check("разница себя", ok,
                 "какой была и чем стала; ссылка на рост в диалоге")


def check_limits() -> Check:
    """Пределы честности: граница возможностей из настоящих данных (R15, этап 111).

    Последнее умение ступени R15: «пределы честности осознаются как
    пределы». Проверка ядра: вопрос о пределах узнаётся (обороты,
    хвост-чужбина — честный отказ), ответ называет все три раздела
    (вывод из констант мышления, знание из счётчиков памяти,
    восприятие из реестров форматов), числа совпадают с константами,
    счётчик фактов живой (научили — число выросло).
    """
    from . import analogy, limits, mind

    state = AppState(ram=True)
    # Разбор вопроса: обороты узнаются, хвост не о пределах — отказ.
    ok = limits.asking("что ты не умеешь") \
        and limits.asking("какие у тебя пределы сейчас") \
        and limits.asking("до куда ты можешь вывести") \
        and not limits.asking("что ты не умеешь в шахматы") \
        and not limits.asking("что ты умеешь") \
        and not limits.asking("чему ты научился")
    answer, reason, confidence = mind.think_with_source(
        "что ты не умеешь", state)
    flat = " ".join(answer.split())
    # Три раздела и честные числа из настоящих констант.
    ok = ok and "Вывод (моё мышление):" in answer \
        and "Знание (моя память):" in answer \
        and "Восприятие (папка опыта):" in answer
    ok = ok and "ровно два факта" in flat \
        and "{} соседа".format(analogy.MIN_PEERS) in flat \
        and "только с {}".format(analogy.AUTO_COMMIT_PEERS) in flat
    ok = ok and "0 фактов" in flat and "0 уроков" in flat
    ok = ok and ".wav" in flat and ".txt" in flat
    ok = ok and reason.startswith("пределы честности") \
        and confidence == "уверен"
    # Счётчик живой: научили факт — предел знания вырос числом.
    mind.think("бушприт это рейс на носу судна", state)
    grown = mind.think("что ты не умеешь", state)
    ok = ok and "1 факт" in " ".join(grown.split())
    return Check("пределы честности", ok,
                 "граница возможностей из констант, счётчиков и реестров")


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


def check_cantdo() -> Check:
    """Не-умения: просьба способности — свой вид пробела (R18, этап 122).

    Первый шаг ступени R18 «Программирование: новые способности»:
    система сама распознаёт просьбу способности, которой нет («считай
    римские числа»), и отвечает честным «не умею» С ТОЧНЫМ названием
    пробела — спрос копится в реестре не-умений, из просьб вырастают
    кандидаты на новые кирпичики. Проверка ядра: просьба узнаётся
    (глаголы повелительного наклонения), вычислимая просьба («считай
    2+2») вычисляется, а не копится, живая способность («поиграй»)
    не притворяется пробелом, реестр переживает запись, фраза-зона
    закрывается (пробел умения — не слепая зона знания).
    """
    from . import cantdo, mind, numbers

    state = AppState(ram=True)
    # Разбор просьбы: глаголы зовут способность, предмет — хвост.
    ok = cantdo.asking("считай римские числа") \
        and cantdo.ask_subject("считай римские числа") == "римские числа" \
        and cantdo.asking("переведи из двоичной") \
        and not cantdo.asking("поиграй") \
        and not cantdo.asking("что такое москва") \
        and not cantdo.asking("считай")  # без предмета — не просьба
    # Вычислимая просьба — уже способность (этап 122): числа
    # вычисляются, а не копятся пробелом.
    ok = ok and numbers.expression("считай 2+2") == (2, "+", 2) \
        and numbers.expression("посчитай пять плюс три") == (5, "+", 3) \
        and numbers.expression("сколько будет 2+2") == (2, "+", 2)
    counted = mind.think("считай 2+2", state)
    ok = ok and "2 + 2 = 4" in counted \
        and state.cantdo.count() == 0
    # Честное «не умею»: точное название пробела, спрос записан,
    # уверенность «уверен» (честность о себе — не догадка).
    answer, reason, confidence = mind.think_with_source(
        "считай римские числа", state)
    flat_answer = " ".join(answer.split())
    ok = ok and "римские числа" in flat_answer \
        and "не умею" in flat_answer \
        and reason.startswith("не-умение") \
        and confidence == "уверен"
    # Спрос копится и удваивается повторной просьбой.
    ok = ok and state.cantdo.count() == 1 \
        and state.cantdo.total() == 1
    mind.think("считай римские числа", state)
    ok = ok and state.cantdo.total() == 2 \
        and state.cantdo.top(1)[0] == ("римские числа", 2)
    # Зона не дублируется: просьба способности — не слепая зона знания
    # (включая старую зону от версии до этапа — гигиена честности).
    ok = ok and state.gaps.count() == 0
    stale = AppState(ram=True)
    stale.gaps.note("считай римские числа")
    mind.think("считай римские числа", stale)
    ok = ok and stale.gaps.count() == 0
    # Живая способность не пробел: игра отвечает своей ветвью.
    played = mind.think_with_source("поиграй", state)
    ok = ok and not played[1].startswith("не-умение")
    # Появление способности убирает не-умение (resolve — honesty
    # реестра: он живёт только про то, чего действительно нет).
    ok = ok and state.cantdo.resolve("римские числа") \
        and state.cantdo.count() == 0
    return Check("не-умения", ok,
                 "просьба способности — свой вид пробела, спрос копится")


def run_self_checks() -> List[Check]:
    """Проверки самопознания, статистики и игры для «статуса».

    Этап 111 (живой дефект): в файле жили ДВЕ функции с этим именем —
    вторая (миры) молча перекрывала первую (летопись и разница роста),
    и проверки R15 не работали в «статусе», хотя этапы 108–110 их
    заявляли. Теперь список один и полный: незнание, ценность пробела,
    статистика методов, летопись, разница себя, пределы честности,
    игра и концепции. Страховка от повторения класса дефекта —
    структурная проверка мастерской (tools/selfcheck.py ищет
    переопределения имён по всем модулям программы). Этап 122 (R18 —
    шаг 1): не-умения — новый вид пробела, проверка рядом с игрой
    (этаж 6 открывается; порядок: взгляд на себя, затем действие,
    затем пробелы способностей).
    """
    from .checks_views import run_self_checks_views

    return [check_unknownmap(), check_unknownvalue(),
            check_methodstats(), check_bio(), check_growth(),
            check_limits(), *run_self_checks_views(),
            check_world_playing(), check_game_concept(),
            check_cantdo()]
