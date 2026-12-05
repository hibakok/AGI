# -*- coding: utf-8 -*-
"""Проверки ветви кирпичиков (этапы 122–123, ступень R18): checks_self стал тесен.

Требование лестницы «самопроверка покрывает новую ступень» продолжено
на этаж 6 «Собственный код»: не-умения и написанные самой системой
кирпичики проверяет САМА ПРОГРАММА (команда «статус»). Этап 122
(честное «не умею» перед кирпичиком) жил в checks_self.py; этап 123
(песочница новичка) переполнил файл за лимит 500 строк — по методике
«файл растёт — делим» ветвь кирпичиков переезжает сюда целиком
(прецедент — checks_views.py этапа 114, разделённый из checks_self.py;
там же прецедент подключения одной строкой).

Проверяются: реестр не-умений (разбор просьбы, спрос копится, зоны
не дублируются, resolve честен) и петля песочницы (вопрос рождает
кирпичик и вычисляет, просьба закрывает накопленный спрос, принятие
пишется в летопись, родная арифметика и выслушивание не тронуты).
"""
from __future__ import annotations

from collections import namedtuple
from typing import List

from .state import AppState

# Результат проверки — тот же формат, что в core/selfcheck.py.
Check = namedtuple("Check", ["name", "ok", "detail"])


def check_cantdo() -> Check:
    """Не-умения: просьба способности — свой вид пробела (R18, этап 122).

    Первый шаг ступени R18 «Программирование: новые способности»:
    система сама распознаёт просьбу способности, которой нет, и отвечает
    честным «не умею» С ТОЧНЫМ названием пробела — спрос копится
    в реестре не-умений, из просьб вырастают кандидаты на новые
    кирпичики. Проверка ядра: просьба узнаётся (глаголы повелительного
    наклонения), вычислимая просьба («считай 2+2») вычисляется,
    а не копится, живая способность («поиграй») не притворяется
    пробелом, реестр переживает запись, фраза-зона закрывается
    (пробел умения — не слепая зона знания). Тема проверки — «фрустум»:
    с этапа 123 (песочница новичка) просьба «считай римские числа»
    закрывает петлю — пишет кирпичик сама (это проверяет check_sandbox
    ниже и stage123_check.py), а реестр честен только про то, чего
    ДЕЙСТВИТЕЛЬНО нет.
    """
    from . import cantdo, mind, numbers

    state = AppState(ram=True)
    # Разбор просьбы: глаголы зовут способность, предмет — хвост.
    ok = cantdo.asking("считай фрустум") \
        and cantdo.ask_subject("считай фрустум") == "фрустум" \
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
        "считай фрустум", state)
    flat_answer = " ".join(answer.split())
    ok = ok and "фрустум" in flat_answer \
        and "не умею" in flat_answer \
        and reason.startswith("не-умение") \
        and confidence == "уверен"
    # Спрос копится и удваивается повторной просьбой.
    ok = ok and state.cantdo.count() == 1 \
        and state.cantdo.total() == 1
    mind.think("считай фрустум", state)
    ok = ok and state.cantdo.total() == 2 \
        and state.cantdo.top(1)[0] == ("фрустум", 2)
    # Зона не дублируется: просьба способности — не слепая зона знания
    # (включая старую зону от версии до этапа — гигиена честности).
    ok = ok and state.gaps.count() == 0
    stale = AppState(ram=True)
    stale.gaps.note("считай фрустум")
    mind.think("считай фрустум", stale)
    ok = ok and stale.gaps.count() == 0
    # Живая способность не пробел: игра отвечает своей ветвью.
    played = mind.think_with_source("поиграй", state)
    ok = ok and not played[1].startswith("не-умение")
    # Появление способности убирает не-умение (resolve — honesty
    # реестра: он живёт только про то, чего действительно нет).
    ok = ok and state.cantdo.resolve("фрустум") \
        and state.cantdo.count() == 0
    return Check("не-умения", ok,
                 "просьба способности — свой вид пробела, спрос копится")


def check_sandbox() -> Check:
    """Песочница новичка: пишу кирпичик сама, проверяю, принимаю (R18, этап 123).

    Второй шаг ступени R18: петля «пробел → пишу кирпичик → проверяю
    → принимаю» замыкается. Вопрос «сколько будет XIV + VI» рождает
    кирпичик (генератор по чертежу, таблица проверок на живом модуле,
    все зелёные — принятие), вычисляет с источником «мой новый
    кирпичик, проверен N проверками» и уверенностью «уверен»
    (честной только при зелёных проверках); просьба с накопленным
    спросом снимает не-умение из реестра (resolve), принятие
    пишется в летопись роста («мой кирпичик»). Темы без чертежей
    живут прежним путём «не умею» (проверка рядом — check_cantdo).
    """
    from . import mind
    from .answerkind import kind

    state = AppState(ram=True)
    answer, reason, confidence = mind.think_with_source(
        "сколько будет XIV + VI", state)
    flat_answer = " ".join(answer.split())
    ok = "XIV это 14, VI это 6 — XIV + VI = 20" in flat_answer \
        and "написала кирпичик сама" in flat_answer \
        and reason.startswith("мой новый кирпичик") \
        and confidence == "уверен" \
        and kind(reason) == "кирпичик"
    ok = ok and state.sandbox.mounted_count() == 1 \
        and state.sandbox.subjects() == ["римские числа"]
    # Повторный вопрос — способность уже принята, вычисляет без новизны.
    again = mind.think_with_source("сколько будет XIV + VI", state)
    ok = ok and "XIV + VI = 20" in " ".join(again[0].split()) \
        and "написала кирпичик сама" not in " ".join(again[0].split())
    # Просьба закрывает петлю: накопленный спрос снят, летопись видит.
    with_demand = AppState(ram=True)
    with_demand.cantdo.note("римские числа")
    asked = mind.think_with_source("считай римские числа", with_demand)
    ok = ok and "написала" in " ".join(asked[0].split()) \
        and with_demand.cantdo.count() == 0 \
        and any(one[1] == "мой кирпичик"
                for one in with_demand.bio.events())
    # Родная арифметика и чужие фразы песочницей не тронуты.
    arabic = mind.think_with_source("сколько будет 2+2", AppState(ram=True))
    ok = ok and "2 + 2 = 4" in arabic[0] \
        and arabic[1].startswith("вычислено")
    return Check("песочница новичка", ok,
                 "пишу кирпичик сама, проверки зелёные, принимаю в себя")


def check_catalog_growth() -> Check:
    """Каталог растёт строкой данных: конструктор — не копия (R18, этап 126).

    Проверка прецедента этапа 125 ДЕЛОМ (этап 126): восьмеричная
    способность добавлена ТОЛЬКО данными (таблица проверок + один
    вызов blueprint_base.positional) — без нового кода. Если это
    правда, ядро видит её той же петлёй: чертёж находится в каталоге,
    кирпичик пишется и принимается, все проверки зелёные, слово
    системы обязательно (родная арифметика не тронута), а рядом
    живут прежние предметы. Проверка ядра живая: монтирует все
    чертежи каталога разом — каталог и конструктор честны вместе,
    «статус» показывает рост числа предметов.
    """
    from . import blueprints, sandbox

    box = sandbox.Sandbox()
    ok = len(blueprints.ALL) >= 4  # римские, двоичные, hex, восьмеричная
    subjects = []
    for blueprint in blueprints.ALL:
        made = box.make(blueprint)
        if made is None:
            ok = False
            break
        module, green, _fresh = made
        if green != len(blueprint.checks):
            ok = False
            break
        subjects.append(blueprint.subject)
    ok = ok and box.mounted_count() == len(blueprints.ALL) \
        and "восьмеричные числа" in subjects
    # Восьмеричная способность жива: перевод и вычисление принятым
    # кирпичиком, родная арифметика — без слова системы не тронута.
    if "восьмеричные числа" in subjects:
        module = dict(zip(subjects, [pair[0] for pair in
                                     box._mounted.values()]))[
            "восьмеричные числа"]
        ok = ok and module.expression(
            "переведи из восьмеричной 17") == (15, None, None) \
            and module.expression(
                "сколько будет 17 восьмеричное + 11") == (15, "+", 9) \
            and module.expression("сколько будет 17 + 11") is None
    return Check("каталог чертежей", ok,
                 "новая позиционная система — строка данных, петля её принимает")


def run_self_checks_bricks() -> List[Check]:
    """Проверки ветви кирпичиков для «статуса»: не-умения и песочница.

    Этап 123 (гигиена лимита строк): пара «точка отсчёта — петля»
    (cantdo + sandbox) живёт одним модулем — как ветвь мнений
    в checks_views.py; подключение — одной строкой в checks_self.
    Этап 126: третья проверка — рост каталога строкой данных.
    """
    return [check_cantdo(), check_sandbox(), check_catalog_growth()]
