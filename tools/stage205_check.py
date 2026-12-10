# -*- coding: utf-8 -*-
"""Проверки этапа 205 (свои выводы кормят ученика).

Ревизия 16 «Критического разбора» (10.12.2026, пятьдесят девятая
сессия, по КОДУ): все дороги корма нейро-основы были ВНЕШНИМИ —
речь, тексты, таблицы, структуры, восприятие, умения. Собственные
ВЫВОДЫ не кормили ученика никогда: «берлин = столица» (вывод
по аналогии, этап 49) и «дар пары ключ и ягода» (концепция мира,
этап 106) писались в граф знания, а пространство смысла оставалось
глухим к собственной мысли. По закону ревизии 8 («потолок держит
корпус данных») вывод — честная новая дорога корма: СВЯЗЬ двух
слов, которую живая речь никогда не произносила подряд.

Что проверяется (живыми пробами по коду):

1. ГЛАВНОЕ — вписанный вывод кормит модель: слова вывода входят
   в словарь и индекс продолжений, порядок «субъект, значение»
   (как во фразе без связки), событие тихой учёбы считается;
2. ДО ЭТАПА ЭТОГО НЕ БЫЛО: тот же commit без модели (старые
   вызовы) — модель глуха, вывод вписывается как раньше;
3. ЗНАК ПРОИСХОЖДЕНИЯ: слова вывода живут в книге со знаком
   «вывод:» и получают голос порождения (voice_words); слово
   шаблона собственного ответа («запомнил») — по-прежнему немо
   (фильтр шаблонного загрязнения этапа 190 жив);
4. ИГРОВОЙ ПУТЬ: концепция мира, найденная в опыте партий,
   кормит модель тем же кирпичиком;
5. ЖИВОЙ ПУТЬ МЫШЛЕНИЯ: вопрос «что такое берлин» на памяти
   с закономерностью — вывод вписывается И кормит (один оборот
   реплики, без мастерской);
6. ПЕРЕЗАПУСК: выученное выводом живёт вектрами файла embed.json
   (flush -> новая модель читает слова);
7. ДЕТЕРМИНИЗМ: два одинаковых состояния — одинаковый корм;
8. ОТКАТ ФАКТА НЕ ОТКАТЫВАЕТ ВЕКТОРЫ (честная граница): тройка
   ушла из памяти — слово осталось в словаре модели (поправка
   учит будущее, не стирает прошлое; та же честность, что у речи).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile

from checklib import expect, flat, mind_reply

from agi.core import embedvoice, gamemind, triples
from agi.core.state import AppState


def _state() -> AppState:
    """Состояние примера: список и тройки о соседях (сценарий R1)."""
    from agi.core import analogy

    state = AppState(ram=True)
    state.memory.set_fact("города", "москва париж берлин рига")
    triples.set_triple(state.memory, "москва", "столица россии")
    triples.set_triple(state.memory, "париж", "столица франции")
    triples.set_triple(state.memory, "рига", "столица латвии")
    return state


def _human_game(state: AppState, moves) -> None:
    """Совместная партия человека: ходы фразами, как живой игрок."""
    mind_reply(state, "поиграем вместе")
    for one in moves:
        mind_reply(state, one)
        if state.player.game is None:
            break


def _game_state() -> AppState:
    """Состояние, где тайна поляны открыта двумя партиями человека."""
    state = AppState(ram=True)
    _human_game(state, ("вправо", "вправо", "возьми", "вперёд",
                        "вперёд", "вперёд", "вправо", "возьми",
                        "влево", "вправо", "назад"))
    _human_game(state, ("вперёд", "вперёд", "вперёд", "вправо",
                        "вправо", "вправо", "возьми", "влево",
                        "влево", "влево"))
    return state


def check_analogy_feed() -> None:
    """Главное: вписанный вывод кормит модель (аналогия, этап 49)."""
    from agi.core import analogy

    state = _state()
    found = analogy.commit(state.memory, "берлин", embed=state.embed)
    expect("вывод кормит: вывод вписан",
           found == ("берлин", "столица", 3), str(found))
    expect("вывод кормит: слова в словаре модели",
           state.embed.knows("берлин") and state.embed.knows("столица"),
           str(state.embed.all_words()))
    expect("вывод кормит: порядок «субъект, значение» в индексе",
           state.embed.seen("берлин") == 1
           and "столица" in state.embed._follows.get("берлин", {}),
           str(state.embed._follows.get("берлин")))
    expect("вывод кормит: событие тихой учёбы посчитано",
           state.embed.sense_count() == 1,
           str(state.embed.sense_count()))
    # ДО ЭТАПА ЭТОГО НЕ БЫЛО: старый вызов без модели — модель глуха,
    # вывод вписывается как раньше (регресс старых проверок жив).
    other = _state()
    fed = analogy.commit(other.memory, "берлин")
    expect("до этапа: вызов без модели работает как раньше",
           fed == ("берлин", "столица", 3) and not other.embed.knows("берлин"),
           str(fed))


def check_voice_mark() -> None:
    """Знак «вывод:» в книге происхождения: голос собственных мыслей."""
    from agi.core import analogy

    state = _state()
    analogy.commit(state.memory, "берлин", embed=state.embed)
    book = state.embed._user_words
    expect("знак: слова вывода — со знаком «вывод:»",
           "вывод:берлин" in book and "вывод:столица" in book,
           str(sorted(book)))
    expect("знак: слова вывода звучат в догадке",
           embedvoice.voice_words(state.embed, "берлин")
           and embedvoice.voice_words(state.embed, "столица"), "")
    expect("знак: строка голоса видит поток",
           "вывод: 2" in embedvoice.voice_line(state.embed),
           embedvoice.voice_line(state.embed))
    # Фильтр шаблонного загрязнения жив: слово шаблона — немо.
    expect("знак: шаблон собственного ответа по-прежнему нем",
           not embedvoice.voice_words(state.embed, "запомнил"), "")


def check_game_feed() -> None:
    """Игровой путь: концепция мира кормит модель тем же кирпичиком."""
    state = _game_state()
    committed = gamemind.commit(state)
    expect("игра: концепция вписана", bool(committed),
           str(committed))
    concept = committed[0][0] if committed else ""
    words = state.embed.content(concept)
    expect("игра: слова концепции в словаре модели",
           all(state.embed.knows(one) for one in words),
           str(state.embed.all_words()))
    expect("игра: слова концепции — со знаком «вывод:»",
           all("вывод:" + one in state.embed._user_words for one in words),
           str(sorted(state.embed._user_words)))


def check_live_path() -> None:
    """Живой путь: вопрос вписывает вывод и кормит модель одним оборотом."""
    state = _state()
    reply = mind_reply(state, "что такое берлин")
    expect("живой путь: вывод вписан и отвечает",
           "Я вывел это сам" in flat(reply), flat(reply))
    expect("живой путь: вывод скормлен ученику",
           state.embed.knows("берлин") and state.embed.knows("столица"),
           str(state.embed.all_words()))


def check_restart_and_bounds() -> None:
    """Перезапуск, детерминизм и честная граница отката."""
    from agi.core import analogy

    # Перезапуск: векторы переживают flush -> новая модель читает слова.
    folder = tempfile.mkdtemp(prefix="agi205_")
    try:
        from agi.core.embed import Embed

        first = Embed(path=os.path.join(folder, "embed.json"))
        analogy.commit(_state().memory, "берлин", embed=first)
        first.flush()
        again = Embed(path=os.path.join(folder, "embed.json"))
        expect("перезапуск: слова вывода живут в файле",
               again.knows("берлин") and again.knows("столица"),
               str(again.all_words()))
        expect("перезапуск: знак «вывод:» живёт в книге",
               "вывод:берлин" in again._user_words,
               str(sorted(again._user_words)))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    # Детерминизм: два одинаковых состояния — одинаковый корм.
    one, two = _state(), _state()
    analogy.commit(one.memory, "берлин", embed=one.embed)
    analogy.commit(two.memory, "берлин", embed=two.embed)
    expect("детерминизм: одинаковый корм",
           one.embed.all_words() == two.embed.all_words()
           and one.embed.sense_count() == two.embed.sense_count(),
           "{}/{}".format(one.embed.all_words(), two.embed.all_words()))
    # Честная граница: откат факта не откатывает векторы.
    gone = _state()
    analogy.commit(gone.memory, "берлин", embed=gone.embed)
    expect("граница: тройка ушла из памяти",
           gone.memory.forget("берлин"), "")
    expect("граница: откат факта не стирает слово модели",
           gone.embed.knows("берлин"), "")


def run_all() -> None:
    """Прогоняет проверки этапа 205 (свои выводы кормят ученика)."""
    check_analogy_feed()
    check_voice_mark()
    check_game_feed()
    check_live_path()
    check_restart_and_bounds()
