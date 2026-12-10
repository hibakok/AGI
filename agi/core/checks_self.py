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
проверки ветви мнений R16 переехали в checks_views.py; гигиена
этапа 200 — этаж миров R13–R14 в checks_worlds.py). Подключение —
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
    # Этап 161: предел вывода — цепочка до chainthink.MAX_DEPTH фактов
    # поиском пути (было «ровно два факта» — потолок снят разрывом 6).
    ok = ok and "цепочку до" in flat \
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


def check_slowmap() -> Check:
    """Свой замер: часы живого пути и узкое место (этап 135, R19 — шаг 1).

    Петля самоправки начинается с находки, а находка — с замера:
    ветви меряются своими часами (slowmap.timed), узкое место —
    ветвь с самой большой суммой, пустая карта молчит. Вопрос «что
    у тебя медленно» отвечает находкой с числами часов; живой оборот
    (repl.turn меряет настоящие ветви) проверяет мастерская —
    tools/stage135_check.py, ядро не импортирует консоль.
    """
    from . import mind, slowmap
    from .slowmap import SlowMap

    # Пустая карта молчит: ни узкого места, ни строк «статуса».
    empty = SlowMap()
    ok = empty.slowest() is None and empty.lines() == []
    # Часы: результат ветви возвращается, время падает в карту.
    state = AppState(ram=True)
    result = slowmap.timed("ветвь примера", state, lambda: 42)
    ok = ok and result == 42
    found = state.slowmap.slowest()
    ok = ok and found is not None and found[0] == "ветвь примера" \
        and found[2] == 1
    # Узкое место — сумма: «мышление» (2 раза) дороже одного «урока».
    card = SlowMap()
    card.note("мышление", 0.10)
    card.note("мышление", 0.10)
    card.note("урок", 0.15)
    ok = ok and card.slowest()[0] == "мышление" and card.slowest()[2] == 2
    ok = ok and 0.34 < card.total_seconds() < 0.36
    lines = "\n".join(card.lines())
    ok = ok and "мышление" in lines and "мои часы" in lines
    # Вопрос о себе: пустая карта честна, заполненная называет ветвь.
    bare = AppState(ram=True)
    answer, reason, _confidence = mind.think_with_source(
        "что у тебя медленно", bare)
    ok = ok and "не мерила" in answer and "свой замер" in reason
    state.slowmap.note("мышление", 0.10)
    state.slowmap.note("мышление", 0.10)
    answer, reason, _confidence = mind.think_with_source(
        "а что у тебя медленно сейчас", state)
    ok = ok and "«мышление»" in answer and "узкое место" in answer
    ok = ok and "свой замер" in reason
    # Счёт ветвей: замерена — число, не замерена — честный ноль.
    ok = ok and state.slowmap.count("мышление") == 2
    ok = ok and state.slowmap.count("нет такой ветви") == 0
    # Указатель петли живого роста (этап 147, R20 — шаг 5): свежие
    # замеры видят правку — починенная ветвь перестаёт быть
    # указателем, следующая медленная занимает её место.
    live = SlowMap()
    live.note("ветвь", 0.30)
    ok = ok and live.pointer() == ("ветвь", 0.30, 1)
    for _ in range(30):  # правка: свежие замеры вытеснили медленные
        live.note("ветвь", 0.001)
    live.note("другая", 0.05)
    ok = ok and live.pointer()[0] == "другая"
    ok = ok and live.slowest()[0] == "ветвь"  # вся жизнь — прежняя
    return Check("свой замер", ok,
                 "часы живого пути сами находят узкое место")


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
    (этаж 6 открывается). Этап 123 (R18 — шаг 2): песочница новичка
    — кирпичик пишется самой системой; гигиена лимита строк: пара
    «не-умения + песочница» переехала в checks_bricks.py целиком
    (прецедент — ветвь мнений в checks_views.py этапа 114).
    """
    from .checks_bricks import run_self_checks_bricks
    from .checks_views import run_self_checks_views
    from .checks_worlds import run_self_checks_worlds

    return [check_unknownmap(), check_unknownvalue(),
            check_methodstats(), check_bio(), check_growth(),
            check_limits(), check_slowmap(), *run_self_checks_views(),
            *run_self_checks_worlds(), *run_self_checks_bricks()]
