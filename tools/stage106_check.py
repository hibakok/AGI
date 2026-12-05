# -*- coding: utf-8 -*-
"""Проверки этапа 106 (концепция в общем знании — R14: шаг 3).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage104_check.py. Способность ступени R14 (docs/Лестница
AGI.md, этаж 4 «Миры и действие»), шаг 3 — КОНЦЕПЦИЯ В ОБЩЕМ
ЗНАНИИ: сценарий ступени требует, чтобы концепция «жила в общем
знании — применима и в диалоге, и в других мирах». До этапа 106
концепция была кандидатом на показ (строки серии и рассказа);
теперь она вписывается в память тройкой с видом «мой вывод
из игры» (factkind.GAME, прецедент — выводы аналогии этапа 49)
и отвечает в диалоге тем же мышлением, что и любые факты.

1. Вид знания честен: «мой вывод из игры» отличим от факта
   и вывода аналогии; тройка в списке «тройки» несёт пометку
   источника (как «(мой вывод)» у аналогии).
2. Вписывание честно (gamemind.commit): свежий опыт — концепции
   нет; найденная — пишется тройкой с определением; повтор —
   не новость; занятое слово (факт пользователя о концепции) —
   вывод не спорит со знанием.
3. Диалог един: «что такое дар пары ключ и ягода» отвечает
   источником «мой вывод из игры», пометкой «проверяю ещё»
   (кандидат, не факт) и уверенностью «не уверен»; фраза
   остаётся зоной до подтверждения (как выводы аналогии).
4. Знание о фразе ЦЕЛИКОМ главнее деления по «и» (составной
   вопрос): имя концепции содержит «и» и не рвётся на части;
   составные вопросы без точного знания работают как раньше.
5. Статистика методов видит вписывание (вид «мой вывод
   из игры», счётчик «вписал») — прецедент этапа 96.
6. Сказанное человеком определение концепции — спор, а не
   молчание (этап 61): обе стороны показаны, «забудь» решит.
7. Живой запуск (ритуал ступени): две партии с человеком,
   разговор об опыте вписывает концепцию, вопрос отвечает ею,
   «почему» называет источник; перезапуск — знание живёт
   (концепция и есть общее знание, не строка одной встречи).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile

from checklib import expect, flat, mind_reply, run_program

from agi.core import answerkind, factkind, mind, triples
from agi.core.state import AppState
from agi.worlds import concepts
from agi.worlds.player import Player


def _human_game(state: AppState, moves) -> None:
    """Совместная партия человека: ходы фразами, как живой игрок."""
    mind_reply(state, "поиграем вместе")
    for one in moves:
        mind_reply(state, one)
        if state.player.game is None:
            break


def _state_with_concept() -> AppState:
    """Состояние, где тайна поляны открыта двумя партиями человека.

    Преемник проверки этапа 104: тайная партия (ягода -> ключ ->
    прогулка у лаза) + классическая (ключ -> выход) дают опыту
    обе стороны правила — закономерность находится сама.
    """
    state = AppState(ram=True)
    _human_game(state, ("вправо", "вправо", "возьми", "вперёд",
                        "вперёд", "вперёд", "вправо", "возьми",
                        "влево", "вправо", "назад"))
    _human_game(state, ("вперёд", "вперёд", "вперёд", "вправо",
                        "вправо", "вправо", "возьми", "влево",
                        "влево", "влево"))
    return state


def check_fact_kind() -> None:
    """Этап 106: вид знания «мой вывод из игры» отличим и помечен."""
    expect("вид: константа живёт в factkind",
           factkind.GAME == "мой вывод из игры")
    expect("вид: is_game узнаёт свой вид",
           factkind.is_game(factkind.GAME))
    expect("вид: is_game не принимает чужие",
           not factkind.is_game(factkind.INFERENCE)
           and not factkind.is_game(factkind.FACT)
           and not factkind.is_game("")
           and not factkind.is_game("мой вывод"))
    expect("вид: normalize хранит вид в данных",
           factkind.normalize(factkind.GAME) == factkind.GAME)
    # тройка с видом игры несёт пометку источника в списках
    memory_state = AppState(ram=True)
    triples.set_triple(memory_state.memory, "дар пары ключ и ягода",
                       "лаз появляется, когда ключ и ягода вместе",
                       kind=factkind.GAME)
    line = triples.line("дар пары ключ и ягода это лаз появляется "
                        "когда ключ и ягода вместе",
                        "лаз появляется когда ключ и ягода вместе",
                        factkind.GAME)
    expect("вид: тройка в списке помечена источником",
           "(мой вывод из игры)" in line, line)
    mark = triples.line("столица это город", "город", factkind.FACT)
    expect("вид: факт команды пометки не несёт",
           "(мой вывод" not in mark and "(мой вывод из игры)" not in mark,
           mark)


def check_commit_honest() -> None:
    """Этап 106: вписывание концепции честно (прецедент — этап 49)."""
    from agi.core import gamemind

    # свежий опыт — концепции нет, вписывать нечего (этап 107: список)
    fresh = AppState(ram=True)
    expect("вписывание: свежий опыт — концепции нет",
           not gamemind.commit(fresh))
    # найденная закономерность пишется тройкой с определением
    state = _state_with_concept()
    found = concepts.regularity(state.player)
    expect("вписывание: закономерность найдена", found is not None)
    committed = gamemind.commit(state)
    expect("вписывание: концепция вписана", bool(committed))
    if committed:
        concept, definition, _both = committed[0]
        expect("вписывание: имя концепции — от условий",
               concept == concepts.name(found), concept)
        expect("вписывание: значение — определение",
               definition == "лаз появляется когда {} и {} вместе".format(
                   found[1], found[2]), definition)
        key = triples.triple_key(concept, definition)
        expect("вписывание: вид знания — мой вывод из игры",
               state.memory.kind(key) == factkind.GAME,
               str(state.memory.kind(key)))
    # повтор — не новость: знание уже есть, «стала знанием» не звучит
    expect("вписывание: повтор — не новость",
           not gamemind.commit(state))
    # занятое слово (факт пользователя) — вывод не спорит
    busy = _state_with_concept()
    busy.memory.set_fact("дар пары ключ и ягода", "присказка")
    expect("вписывание: слово занято фактом — спора нет",
           not gamemind.commit(busy))
    # занятый субъект (тройка пользователя) — тоже
    busy2 = _state_with_concept()
    triples.set_triple(busy2.memory, "дар пары ключ и ягода",
                       "игра слов")
    expect("вписывание: субъект занят тройкой — спора нет",
           not gamemind.commit(busy2))
    # строка о вписывании зовёт диалог, пустое — молчит
    expect("вписывание: текст зовёт спросить концепцию",
           "что такое дар пары ключ и ягода"
           in gamemind.commit_text(committed)
           and "проверяю ещё" in gamemind.commit_text(committed))
    expect("вписывание: без концепции текст пуст",
           gamemind.commit_text([]) == "")


def check_dialogue_answer() -> None:
    """Этап 106: концепция отвечает в диалоге тем же мышлением."""
    state = _state_with_concept()
    # разговор об опыте — момент вписывания (как в живом диалоге)
    reply = mind_reply(state, "как ты играешь")
    expect("диалог: разговор об опыте вписал знание",
           "Концепция стала моим знанием" in flat(reply),
           flat(reply)[-120:])
    # вопрос о концепции — честный ответ с источником
    answer, reason, confidence = mind.think_with_source(
        "что такое дар пары ключ и ягода", state)
    expect("диалог: ответ — мой вывод из игры",
           answer.startswith("Мой вывод из игры (проверяю ещё):"),
           answer[:80])
    expect("диалог: ответ несёт тройку концепции",
           "«дар пары ключ и ягода» — это — «лаз появляется" in answer,
           answer[:120])
    expect("диалог: причина называет источник",
           reason.startswith("мой вывод из игры"), reason)
    expect("диалог: уверенность кандидата — не уверен",
           confidence == "не уверен", confidence)
    # кандидат не закрывает фразу — зона живёт до подтверждения
    expect("диалог: фраза остаётся зоной (кандидат)",
           answerkind.no_answer(reason))
    # вид ответа для статистики методов — своим видом
    expect("диалог: вид ответа — мой вывод из игры",
           answerkind.kind(reason) == answerkind.GAME_DERIVED,
           answerkind.kind(reason))
    # серия «поиграй» тоже несёт строку о знании
    fresh = _state_with_concept()
    reply = mind_reply(fresh, "поиграй")
    expect("диалог: серия несёт строку о знании",
           "Концепция стала моим знанием" in flat(reply),
           flat(reply)[-120:])
    # до разговора об опыте вопрос честно «не знает» концепции
    silent = _state_with_concept()
    answer, reason, _confidence = mind.think_with_source(
        "что такое дар пары ключ и ягода", silent)
    expect("диалог: до вписывания — честное незнание",
           "вывод из игры" not in answer
           and not answer.startswith("Мой вывод из игры"),
           answer[:60])


def check_whole_phrase() -> None:
    """Этап 106: знание о фразе целиком главнее деления по «и».

    Имя концепции содержит «и» («дар пары ключ И ягода») — до этапа
    106 составной вопрос рвал его на части («что такое дар пары
    ключ» + «что такое ягода»). Правило честности: ТОЧНОЕ знание
    о фразе целиком главнее догадки о составном вопросе — фраза
    с «и», которая целиком знаетсся, отвечает целиком.
    """
    state = AppState(ram=True)
    state.memory.set_fact("кот и пёс", "друзья")
    answer, _reason, _confidence = mind.think_with_source(
        "что такое кот и пёс", state)
    expect("фраза: факт со словом «и» отвечает целиком",
           "кот и пёс = друзья" in flat(answer), flat(answer)[:80])
    # составной вопрос без точного знания — работает как раньше
    composed = AppState(ram=True)
    composed.memory.set_fact("москва", "столица россии")
    composed.memory.set_fact("париж", "столица франции")
    answer, reason, _confidence = mind.think_with_source(
        "что такое москва и что такое париж", composed)
    expect("фраза: составной вопрос работает как раньше",
           "столица россии" in flat(answer)
           and "столица франции" in flat(answer)
           and reason.startswith("составной вопрос"),
           reason)
    # концепция (имя с «и») — отвечает целиком, а не половинами
    concept_state = _state_with_concept()
    mind_reply(concept_state, "как ты играешь")  # вписывает концепцию
    answer, _reason, _confidence = mind.think_with_source(
        "что такое дар пары ключ и ягода", concept_state)
    expect("фраза: имя концепции не рвётся по «и»",
           answer.startswith("Мой вывод из игры"), answer[:60])


def check_stats_and_dispute() -> None:
    """Этап 106: статистика видит вписывание; спор с человеком честен."""
    state = _state_with_concept()
    mind_reply(state, "как ты играешь")  # вписывает концепцию
    expect("статистика: вписывание посчитано",
           state.stats.count(answerkind.GAME_DERIVED, "вписал") == 1,
           str(state.stats.count(answerkind.GAME_DERIVED, "вписал")))
    lines = "\n".join(state.stats.lines())
    expect("статистика: «статус» называет вид",
           "мой вывод из игры" in lines, lines[:120])
    # сказанное человеком определение — спор, а не молчание
    answer, _reason, confidence = mind.think_with_source(
        "дар пары ключ и ягода это игра слов", state)
    expect("спор: своё определение вписано из разговора",
           "Услышал и запомнил" in answer, answer[:80])
    asked, _reason, _confidence = mind.think_with_source(
        "что такое дар пары ключ и ягода", state)
    expect("спор: спор показан по субъекту",
           "спорят" in asked, asked[:120])
    expect("спор: обе стороны в споре",
           "мой вывод" in asked and "из разговора" in asked,
           asked[:160])


def check_live_scenario() -> None:
    """Этап 106: живой запуск — сценарий шага целиком (ритуал ступени).

    Встреча 1: две партии с человеком (учение наблюдением) открывают
    тайну поляны, «как ты играешь» вписывает концепцию в общее знание,
    «что такое дар пары ключ и ягода» отвечает ею, «почему» называет
    источник. Встреча 2 (перезапуск): знание живёт — концепция
    отвечает без новой игры (общее знание, не строка одной встречи).
    """
    saved = os.environ.get("AGI_DATA")
    root = tempfile.mkdtemp(prefix="agi_stage106_")
    os.environ["AGI_DATA"] = root
    try:
        first = run_program(
            "поиграем вместе\n"
            "вправо\nвправо\nвозьми\nвперёд\nвперёд\nвперёд\n"
            "вправо\nвозьми\nвлево\nвправо\nназад\n"
            "поиграем вместе\n"
            "вперёд\nвперёд\nвперёд\nвправо\nвправо\nвправо\n"
            "возьми\nвлево\nвлево\nвлево\n"
            "как ты играешь\n"
            "что такое дар пары ключ и ягода\n"
            "почему\n"
            "выход\n")
        expect("сценарий: встреча 1 чиста",
               first.returncode == 0, first.stderr.strip()[:200])
        out = flat(first.stdout)
        expect("сценарий: разговор об опыте вписал концепцию",
               "Концепция стала моим знанием" in out
               and "что такое дар пары ключ и ягода" in out,
               out[-400:])
        expect("сценарий: вопрос отвечает концепцией",
               "Мой вывод из игры (проверяю ещё): «дар пары ключ и "
               "ягода» — это — «лаз появляется" in out, out[-400:])
        expect("сценарий: «почему» называет источник",
               "мой вывод из игры" in out, out[-300:])
        second = run_program("что такое дар пары ключ и ягода\nвыход\n")
        expect("сценарий: встреча 2 чиста",
               second.returncode == 0, second.stderr.strip()[:200])
        out2 = flat(second.stdout)
        expect("сценарий: концепция пережила перезапуск",
               "Мой вывод из игры (проверяю ещё): «дар пары ключ и "
               "ягода» — это — «лаз появляется" in out2, out2[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 106 одним вызовом (для selfcheck/stages)."""
    check_fact_kind()
    check_commit_honest()
    check_dialogue_answer()
    check_whole_phrase()
    check_stats_and_dispute()
    check_live_scenario()
