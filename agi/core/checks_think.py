"""Проверки мышления (этап 11): отдельный модуль selfcheck.

core/selfcheck.py дорос до лимита 500 строк — новые проверки мышления
живут здесь (как tools/stage_check.py в мастерской). Подключение —
одна строка в списке CHECKS core/selfcheck.py: команда «статус»
и tools/selfcheck.py подхватывают новые проверки автоматически.
"""
from __future__ import annotations

from collections import namedtuple
from typing import List

from . import mind
from .state import AppState

# Результат проверки — тот же формат, что в core/selfcheck.py.
Check = namedtuple("Check", ["name", "ok", "detail"])


def check_fuzzy_lessons() -> Check:
    """Лёгкое обобщение уроков (этап 11): опечатка в 1–2 правки отвечает.

    Урок «доброе утро» должен сработать на «доброе утроо» (одна вставка)
    и «доброо утро» (замена + вставка = две правки), но не превращать
    короткие фразы в чужие уроки («дом» не узнаётся с опечаткой вовсе).
    Прямое совпадение остаётся важнее, «почему» честно называет опечатку.
    Этап 13 проверяет и кирпичик скорости within: точное расстояние
    до потолка, limit+1 дальше него (best_match на нём, гигиена зон
    при старте обязана быть быстрой).
    """
    from . import fuzzy

    # Кирпичики расстояния: правки считаются точно.
    ok = fuzzy.distance("кот", "код") == 1        # замена
    ok = ok and fuzzy.distance("кот", "коты") == 1  # вставка
    ok = ok and fuzzy.distance("коты", "кот") == 1  # удаление
    ok = ok and fuzzy.distance("привет", "пирвет") == 2  # перестановка
    ok = ok and fuzzy.distance("привет", "привет") == 0
    ok = ok and fuzzy.distance("", "абв") == 3 and fuzzy.distance("", "") == 0
    # Кирпичик скорости (этап 13): within даёт точное число до потолка
    # и limit+1 дальше него — best_match на нём экономит, не искажая выбор.
    ok = ok and fuzzy.within("кот", "код", 2) == 1
    ok = ok and fuzzy.within("кот", "коты", 2) == 1
    ok = ok and fuzzy.within("привет", "пирвет", 2) == 2
    ok = ok and fuzzy.within("дом", "дом", 2) == 0
    ok = ok and fuzzy.within("аб", "ба", 5) == 2
    ok = ok and fuzzy.within("привет", "пока", 2) == 3   # дальше потолка
    ok = ok and fuzzy.within("длинная фраза", "фраза", 2) == 3  # разница длин
    ok = ok and fuzzy.within("кот", "код", 0) == 1       # потолок ноль — честен
    # Пороги: короткие фразы не прощают опечаток, длинные — до двух правок.
    ok = ok and fuzzy.allowed_edits(3) == 0
    ok = ok and fuzzy.allowed_edits(5) == 1
    ok = ok and fuzzy.allowed_edits(12) == 2
    # Урок отвечает на фразу с опечаткой, и «почему» это объясняет.
    state = AppState(ram=True)
    state.lessons.teach("доброе утро", "Доброе утро! Чаю?")
    reply, reason, confidence = mind.think_with_source("Доброе утроо!!!", state)
    ok = ok and reply == "Доброе утро! Чаю?"
    ok = ok and "опечатк" in reason or "правк" in reason
    ok = ok and confidence == "скорее уверен"
    # Две правки в длинной фразе тоже узнаваются (замена + вставка).
    reply, reason, _ = mind.think_with_source("даброе утроо", state)
    ok = ok and reply == "Доброе утро! Чаю?" and "2 правки" in reason
    # Короткий урок не срабатывает на похожую чужую фразу.
    short = AppState(ram=True)
    short.lessons.teach("дом", "мой ответ")
    ok = ok and "запасной" in mind.think_with_source("дым", short)[1]
    # Точное совпадение — причина прежняя, без упоминания правок.
    exact = mind.think_with_source("доброе утро", state)
    ok = ok and exact[0] == "Доброе утро! Чаю?" and "правк" not in exact[1]
    ok = ok and exact[2] == "уверен"
    # lookup_similar: лучший урок выбирается по наименьшему числу правок.
    two = AppState(ram=True)
    two.lessons.teach("проверка раз", "первый ответ")
    two.lessons.teach("проверка раз два", "второй ответ")
    similar = two.lessons.lookup_similar("проверка раз дв")
    ok = ok and similar == ("проверка раз два", "второй ответ", 1)
    # Прямой урок важнее нечёткого: lookup через команды не задет.
    ok = ok and two.lessons.lookup("проверка раз") == "первый ответ"
    return Check("опечатки в уроках", ok,
                 "урок отвечает на фразу с 1–2 правками, короткие — честно молчат")


def check_fuzzy_priority() -> Check:
    """Нечёткий урок не главнее правил и фактов (порядок источников).

    Урок с опечаткой — всё ещё урок, но слабее точного знания: точное
    правило и точный факт побеждают, а точный урок побеждает нечёткое
    совпадение с другим уроком. Так обобщение не портит приоритеты.
    """
    # Точное правило (слово «доброе» пережило опечатку) главнее нечёткого урока.
    state = AppState(ram=True)
    state.lessons.teach("доброе утро", "по-урочному")
    state.scripts.add("доброе", "по-правилу")
    reply, reason, _ = mind.think_with_source("доброе утроо", state)
    ok = reply == "по-правилу" and "правило" in reason
    # Точный факт главнее нечёткого урока.
    state.memory.set_fact("доброе утро", "по-факту")
    reply, reason, _ = mind.think_with_source("доброе утроо", state)
    ok = ok and reply == "по-правилу"  # правило по-прежнему первое
    fact_first = AppState(ram=True)
    fact_first.lessons.teach("москва", "по-урочному")
    fact_first.memory.set_fact("москв", "по-факту")
    reply, reason, _ = mind.think_with_source("москв", fact_first)
    ok = ok and "по-факту" in reply and "факт" in reason
    # Точный урок главнее нечёткого совпадения с другим уроком.
    two = AppState(ram=True)
    two.lessons.teach("доброе утро", "первый ответ")
    two.lessons.teach("доброе утроо", "точный урок")
    reply, reason, _ = mind.think_with_source("доброе утроо", two)
    ok = ok and reply == "точный урок" and "правк" not in reason
    # Урок с опечаткой главнее рефлекса и запасного ответа.
    only = AppState(ram=True)
    only.lessons.teach("спасибо большое", "по-урочному")
    reply, reason, confidence = mind.think_with_source("спасибо большее", only)
    ok = ok and reply == "по-урочному" and "урок" in reason
    ok = ok and confidence == "скорее уверен"
    return Check("приоритет опечаток", ok,
                 "нечёткий урок не обходит точные правила и факты")


def check_known_words() -> Check:
    """Знакомые слова фразы (этап 12): факты по словам незнакомой фразы.

    Прямого факта на всю фразу нет — но Агни смотрит, какие слова фразы
    ему знакомы, и честно делится: «про «планета» я знаю…, а про «красная»
    — не знаю». Знакомых слов нет вовсе — прежний запасной ответ (ничего
    не выдумывать). Ответ по словам слабее рефлексов и остаётся слепой
    зоной (no_answer), синоним слова тоже ведёт к факту.
    """
    from . import wordfacts

    state = AppState(ram=True)
    state.memory.set_fact("планета", "небесное тело")
    reply, reason, confidence = mind.think_with_source("что такое красная планета", state)
    ok = "Про «планета» я знаю: планета = небесное тело." in reply
    ok = ok and "А про «красная» — не знаю." in reply
    ok = ok and "научи что такое красная планета = ответ" in reply
    ok = ok and reason == "знакомые слова фразы: планета"
    ok = ok and confidence == "не уверен"
    # Кирпичики wordfacts: подбор слов и поиск по одному слову.
    ok = ok and wordfacts._key_words("Что такое красная планета?!") == ["красная", "планета"]
    ok = ok and wordfacts._key_words("расскажи про уютный дом") == ["уютный"]  # «дом» короткий
    ok = ok and wordfacts.known(state.memory, state.synonyms, "красная планета") \
        == [("планета", "небесное тело", None, None)]
    # Незнакомых слов нет вовсе — фраза целиком из стоп-слов и коротышей:
    # lookup говорит «нечего проверять», мышление даёт запасной ответ.
    ok = ok and wordfacts.lookup(state.memory, state.synonyms, "что такое") is None
    ok = ok and mind.no_answer("ничего не подошло — запасной ответ")
    ok = ok and mind.no_answer("знакомые слова фразы: планета")
    ok = ok and not mind.no_answer("врождённый рефлекс «приветствие»")
    # Ни одного знакомого слова — запасной ответ, а не оглядка по словам.
    empty = AppState(ram=True)
    empty.memory.set_fact("планета", "небесное тело")
    reply, reason, _ = mind.think_with_source("что такое абориген", empty)
    ok = ok and "нечего ответить" in reply and "запасной" in reason
    # Знакомые слова слабее рефлексов: приветствие важнее оглядки
    # (факт про «привет» не заводим — проверяем именно порядок источников).
    hello = AppState(ram=True)
    reply, reason, _ = mind.think_with_source("привет как жизнь", hello)
    ok = ok and "Здравствуй" in reply and "рефлекс" in reason
    # Прямой факт на всю фразу по-прежнему важнее оглядки по словам.
    direct = AppState(ram=True)
    direct.memory.set_fact("красная планета", "марс")
    direct.memory.set_fact("планета", "небесное тело")
    reply, reason, _ = mind.think_with_source("что такое красная планета", direct)
    ok = ok and "марс" in reply and reason.startswith("факт из памяти")
    # Синоним слова ведёт к факту: «жилище» -> пара -> «апартаменты».
    pair = AppState(ram=True)
    pair.synonyms.add("жилище", "апартаменты")
    pair.memory.set_fact("апартаменты", "большое жильё")
    reply, reason, _ = mind.think_with_source("расскажи про уютное жилище", pair)
    ok = ok and "это синоним «апартаменты»" in reply and "большое жильё" in reply
    ok = ok and "знакомые слова фразы" in reason
    # Ответ по словам — слепая зона: фраза целиком так и не отвечает.
    zones = AppState(ram=True)
    zones.memory.set_fact("планета", "небесное тело")
    _, reason, _ = mind.think_with_source("что такое красная планета", zones)
    zones.gaps.note("что такое красная планета")
    ok = ok and zones.gaps.count() == 1 and mind.no_answer(reason)
    return Check("знакомые слова", ok,
                 "незнакомая фраза делится знанием о знакомых словах")


def run_extra_checks() -> List[Check]:
    """Выполняет проверки этого модуля (вызывается из core/selfcheck.py)."""
    results = []
    for one in (check_fuzzy_lessons, check_fuzzy_priority, check_known_words):
        try:
            results.append(one())
        except Exception as error:
            results.append(Check(one.__name__, False, "исключение: {!r}".format(error)))
    return results
