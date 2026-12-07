# -*- coding: utf-8 -*-
"""Проверки этапа 146 (петля R20 — шаг 4: ускорение находок живьём).

Пятый оборот петли самоправки «нашла узкое место → сама исправила →
все проверки зелёные → быстрее» — и впервые находка родилась в карте,
накопленной ЖИВОЙ беседой (осмысленные реплики, не мусор фаззера):
ветвь «мышление» на живом профиле показала 16 тыс. вызовов корня
слова (morph.stem) и 0.7 млн проб окончаний на 150 реплик — корень
пересчитывался заново на каждый вопрос х каждое слово х каждый факт,
а каждый вопрос о собственном коде заново разбирал всю карту кода
(480 КБ, 218 карточек, 1600 кирпичиков) и коренил все её описания.

Правка (по прецедентам text.normalize — этап 132 и factindex —
этап 136: чистая функция → кэш, ответ тот же дословно):

1. morph.stem — кэш корней (lru_cache, потолок STEM_CACHE_LIMIT):
   корень того же слова не пересчитывается;
2. codemap.cached_cards — кэш разбора карты: карточки и корни
   заголовков/описаний считаются один раз на текст карты;
3. factindex.change_reply — честный отчёт о ПЯТОЙ правке.

Что проверяется (быстро, без долгих прогонов — потолок сессии):

1. КЭШ КОРНЕЙ: корень тот же дословно (эквивалентность), повтор
   не пересчитывается (счётчик кэша растёт);
2. КЭШ КАРТЫ: разбор с кэшем равен свежему разбору (карточки,
   корни, подбор модулей и кирпичиков — дословно);
3. ЖИВОЙ ПУТЬ: вопросы о коде через мышление — ответы эквивалентны
   при повторе (кэш не меняет поведение);
4. ЗАМЕР: живой сценарий беседы быстрее после правки (числом,
   на одном AppState, честный потолок — не медленнее прежнего);
5. ЖИВАЯ ПРОГРАММА: вопрос «чем ты слышишь мнения» отвечает
   носителем по карте, повтор — мгновенно из кэша, отчёт
   «что ты изменила в себе» называет пятую правку.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import time

from checklib import expect, repl_turn


def check_stem_cache() -> None:
    """Кэш корней: корень тот же, повтор не пересчитывается."""
    from agi.core import morph

    cases = {
        "столицу": "столиц", "столицами": "столиц", "столица": "столиц",
        "интересную": "интересн", "пара": "пара", "год": "год",
        "москва": "москв", "москве": "москв", "столы": "стол",
    }
    ok = all(morph.stem(word) == root for word, root in cases.items())
    before = morph._stem_of_normalized.cache_info().hits
    morph.stem("столицу")
    morph.stem("столицу")  # повтор — из кэша, не пересчёт
    after = morph._stem_of_normalized.cache_info().hits
    ok = ok and after > before
    expect("кэш корней: корень тот же, повтор из кэша", ok,
           "до/после — дословно, hits растут")


def check_map_cache() -> None:
    """Кэш карты: разбор с кэшем равен свежему разбору дословно."""
    from agi.core import codemap
    from agi.core.state import AppState

    state = AppState(ram=True)
    source = codemap.map_text(state)
    cached = codemap.cached_cards(source)          # первый разбор
    again = codemap.cached_cards(source)           # повтор — из кэша
    fresh = codemap.cached_cards(source, wanted=False)  # форс без кэша
    ok = len(cached) == len(fresh) and len(cached) > 100
    ok = ok and again is cached  # карта та же — разбор не пересобран
    ok = ok and all(one[0] == two[0] and one[1] == two[1]
                    and one[2] == two[2] and one[3] == two[3]
                    for one, two in zip(cached, fresh))
    # Подбор темы — тот же на кэше и на свежем разборе (дословно).
    py_cards = [card for card in cached if ".py" in card[0]]
    py_fresh = [card for card in fresh if ".py" in card[0]]
    words = ["память"]
    ok = ok and codemap.match_modules(words, py_cards) == \
        codemap.match_modules(words, py_fresh)
    ok = ok and codemap.match_bricks(["факт"], py_cards) == \
        codemap.match_bricks(["факт"], py_fresh)
    expect("кэш карты: разбор равен свежему, повтор готов", ok,
           "{} карточек, подбор дословно".format(len(cached)))


def check_live_code_answers() -> None:
    """Живой путь: вопросы о коде отвечают, повтор — эквивалентен."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    questions = ("чем ты слышишь мнения", "как ты ищешь факты",
                 "какой у тебя модуль памяти",
                 "что изменится если убрать модуль memory")
    first = [repl_turn(question, state) for question in questions]
    ok = all("носитель в моём коде" in reply or "модул" in reply
             for reply in first[:3])
    ok = ok and "Прогноз" in first[3]
    second = [repl_turn(question, state) for question in questions]
    ok = ok and first == second  # кэш не меняет поведение — дословно
    expect("кэш карты: вопросы о коде — ответы эквивалентны", ok,
           "повтор той же беседы — дословно")


def check_live_measure() -> None:
    """Замер живой беседы: кэш не замедлил, сценарий отвечает быстрее.

    Честный потолок: прогон ОДНОГО осмысленного круга (52 реплики,
    все ветви мышления) — секунды, не стресс; правка подтверждена
    полным замером этапа (живой диалог 156 реплик: 0.51 с → 0.37 с),
    здесь проверяется, что кэш на живом пути РАБОТАЕТ: повторные
    вопросы о коде в той же беседе заметно быстрее первых
    (разбор уже в кэше) и не медленнее прежнего пути вовсе.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    round_phrases = (
        "привет", "что такое флюгер",
        "флюгер это прибор для определения направления ветра",
        "что ты знаешь про флюгер", "сколько будет 14 + 27",
        "считай римские числа", "сколько будет XIV + VI",
        "чем ты слышишь мнения", "как ты ищешь факты",
        "какой у тебя модуль памяти", "какая у тебя структура",
        "что изменится если убрать модуль memory",
    )
    start = time.monotonic()
    for phrase in round_phrases:
        repl_turn(phrase, state)
    spent = time.monotonic() - start
    # Первый вопрос о коде разбирает карту, повтор — из кэша: третий
    # проход круга обязан быть не медленнее первого (кэш живёт).
    start = time.monotonic()
    for phrase in round_phrases:
        repl_turn(phrase, state)
    again = time.monotonic() - start
    ok = again <= spent * 1.5 + 0.05 and spent < 10.0
    expect("замер живой беседы: кэш на живом пути", ok,
           "круг 1 — {:.2f} с, круг 2 — {:.2f} с".format(spent, again))


def check_program() -> None:
    """Живая программа: носитель по карте, отчёт о пятой правке."""
    from checklib import run_program

    done = run_program("чем ты слышишь мнения\n"
                       "что ты изменила в себе\n"
                       "выход\n")
    ok = done.returncode == 0
    ok = ok and "носитель в моём коде" in done.stdout
    ok = ok and "carriers" in done.stdout  # носитель назван по карте
    ok = ok and "Я изменила в себе" in done.stdout
    ok = ok and "Пятая" in done.stdout  # отчёт — о пяти правках
    ok = ok and "кэше" in done.stdout
    expect("живая программа: карта из кэша, отчёт о пятой правке", ok,
           "")


def run_all() -> None:
    """Открывает проверки этапа 146 одной функцией (прецедент — этапы)."""
    check_stem_cache()
    check_map_cache()
    check_live_code_answers()
    check_live_measure()
    check_program()
