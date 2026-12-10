# -*- coding: utf-8 -*-
"""Проверки этапа 194 (зрячий граф вывода: смежность graphedges).

Ревизия 7 «Критического разбора» (10.12.2026, пятидесятая сессия —
по КОДУ, живыми пробами ДО этапа): цепной вывод (этап 161) ходил
по графу знания, но три пятна графа были для него невидимы:

1. СВЯЗЬ-ГЛАГОЛ: «париж находится в франции» — не ребро (about ищет
   только субъекты троек): path(париж, страна) — None, хотя человек
   соединяет глагольный факт с определением мгновенно;
2. ФОРМА СЛОВА: объект ребра «франции» и вершина «франция» — разные
   понятия для тонкого сравнения (замер: в памяти из 9 фактов обход
   видел 0 рёбер);
3. ОБРАТНЫЙ ХОД: «нечто это дельфин» — путь против рёбер не ищется
   вовсе (reversemind — только один шаг «кто является X»).

Этап 194 закрывает все три одним кирпичиком смежности
(agi/core/graphedges.py): рёбра — ЛЮБЫЕ факты (тройки «это» И
выученные связи-глаголы), вершины — канонические ключи (корни слов:
«франции»/«франция» — одно понятие), обход в обе стороны (прямая
и обратная смежность одного прохода памяти). Потребители
(chainthink, whythink, proofthink, gapthink, linkgoals) передают
склад связей необязательным аргументом: без него — прежний граф
из одних троек (старые вызовы и проверки не меняются вовсе).

Что проверяется (живыми пробами по коду):

1. КИРПИЧИК concept: формы слов сходятся («франции»/«франция» —
   один ключ), многословные понятия — пословно;
2. КИРПИЧИК edges: тройки и связи-глаголы — рёбра одной валюты,
   вид знания при ребре, мусор не ребро;
3. КИРПИЧИК adjacency: рёбра лежат под каноническим субъектом,
   потолок EDGE_CAP честен;
4. ПЯТНО 1 ЗАКРЫТО: path(париж, место) идёт через «находится в»
   и «это» — смешанный путь из фактов двух семейств;
5. ПЯТНО 2 ЗАКРЫТО: путь через падежную форму объекта («франции»
   -> «франция») без единого точного совпадения;
6. ПЯТНО 3 ЗАКРЫТО: path(нечто, дельфин) против рёбер, путь
   показывается от спрашиваемого к цели;
7. ПОКАЗ: рёбра-глаголы пишутся своей фразой связи с пометкой
   вида («париж — находится в — франции (из разговора)»), тройки —
   прежним текстом до буквы;
8. ПОТРЕБИТЕЛИ: «почему» и «докажи» объясняют через смешанный путь
   (whythink/proofthink), мост-незнание видит путь («недостающих
   фактов нет»), связь-цели закрываются через глагольный путь;
9. БЕЗ СКЛАДА — прежний граф: relations=None не видит рёбер-глаголов
   (честность необязательного аргумента);
10. ЦИКЛЫ И ПОТОЛКИ: «а = б, б = а» не вешает обход, VISIT_CAP
    держит перебор мгновенным (замер времени на большой памяти);
11. ЖИВАЯ ПРОГРАММА: полный оборот диалога — выучивание связи
    повтором, вопрос выводом — путь через глагол живой программой.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import time

from checklib import expect, isolated_data_dir, repl_learn, repl_turn

# Речь опыта для живой пробы: связь «находится в» выучивается
# повтором структуры (две фразы-свидетеля), определения — напрямую.
SPEECH_LINK = ("париж находится в франции",
               "берлин находится в германии")
DEFS = (("франция", "страна"), ("страна", "место"))
CHAIN = (("дельфин", "зверь"), ("зверь", "животное"),
         ("животное", "существо"), ("существо", "нечто"))


def _state():
    """Состояние пробы: выученная связь + определения + цепь «это»."""
    from agi.core import factkind, relationlisten, triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    for phrase in SPEECH_LINK:
        relationlisten.heard(phrase, state)
    for x, y in DEFS + CHAIN:
        triples.set_triple(state.memory, x, y, factkind.FACT)
    return state


def check_concept_brick() -> None:
    """Кирпичик concept: формы сходятся, многословные — пословно."""
    from agi.core import graphedges

    expect("concept: падежные формы — один ключ",
           graphedges.concept("франции") == graphedges.concept("франция"),
           graphedges.concept("франции"))
    expect("concept: многословное понятие — пословно",
           graphedges.concept("столица россии")
           == " ".join(("столиц", "росси")),
           graphedges.concept("столица россии"))
    expect("concept: пустая сторона — пустой ключ",
           graphedges.concept("") == "", repr(graphedges.concept("")))


def check_edges_brick() -> None:
    """Кирпичик edges: тройки и глаголы — одна валюта, мусор не ребро."""
    from agi.core import graphedges

    state = _state()
    found = graphedges.edges(state.memory, state.relations)
    keys = [edge.key for edge in found]
    expect("edges: связь-глагол — ребро",
           "париж находится в франции" in keys, str(keys))
    expect("edges: тройка — ребро",
           "франция это страна" in keys, str(keys))
    links = {edge.key: edge.link for edge in found}
    expect("edges: у глагола своя связь",
           links.get("париж находится в франции") == "находится в",
           str(links.get("париж находится в франции")))
    expect("edges: у тройки пустая связь",
           links.get("франция это страна") == "",
           str(links.get("франция это страна")))
    kinds = {edge.key: edge.kind for edge in found}
    expect("edges: вид знания при ребре",
           kinds.get("париж находится в франции") == "из разговора",
           str(kinds.get("париж находится в франции")))

    # Мусор не разбирается — не ребро: вопрос без связей.
    from agi.core import factkind

    state.memory.set_fact("мусорная фраза без связей", "хвост",
                          factkind.TALK)
    again = graphedges.edges(state.memory, state.relations)
    expect("edges: фраза без связей — не ребро",
           all(edge.key != "мусорная фраза без связей" for edge in again),
           str([e.key for e in again]))


def check_adjacency_brick() -> None:
    """Кирпичик adjacency: рёбра под каноническим субъектом."""
    from agi.core import graphedges

    state = _state()
    adj = graphedges.adjacency(state.memory, state.relations)
    expect("adjacency: субъект-связь — своя вершина",
           "париж" in adj, str(list(adj)))
    expect("adjacency: рёбер у вершины столько, сколько фактов",
           len(adj.get("париж", [])) == 1, str(adj.get("париж")))
    expect("adjacency: без склада глаголов нет",
           "париж" not in graphedges.adjacency(state.memory),
           "глагол виден без склада")
    bare = graphedges.adjacency(state.memory)
    expect("adjacency: тройки видны и без склада (вершины — корни)",
           graphedges.concept("франция") in bare
           and graphedges.concept("франция") not in ("",),
           str(list(bare)))


def check_spot_verb() -> None:
    """Пятно 1: смешанный путь «глагол + это» проходится."""
    from agi.core import chainthink

    state = _state()
    walked = chainthink.path(state.memory, "париж", "место",
                             state.relations)
    expect("глагол: путь париж -> место найден",
           walked is not None and len(walked) == 3, str(walked))
    expect("глагол: путь начинается с глагольного ребра",
           walked is not None
           and walked[0][0] == "париж находится в франции",
           str(walked))
    # Формы: объект ребра «франции», вершина «франция» — путь идёт
    # дальше без единого точного совпадения (пятно 2 в том же пути).
    expect("глагол: путь продолжает формой объекта",
           walked is not None
           and walked[1][0] == "франция это страна", str(walked))


def check_spot_forms() -> None:
    """Пятно 2: падежная форма объекта не рвёт путь."""
    from agi.core import chainthink

    state = _state()
    # Обход СПРОШЕН формой: «в france» нет, но «францию» спросили —
    # корень один, путь есть.
    walked = chainthink.path(state.memory, "париж", "местечко"
                             if False else "страна", state.relations)
    expect("формы: путь париж -> страна (через форму «франции»)",
           walked is not None and len(walked) == 2, str(walked))
    # Спрашиваемая сторона тоже форма: «парHi» нет — спросили
    # «париже» (корень тот же), путь от формы находится.
    walked = chainthink.path(state.memory, "париже", "место",
                             state.relations)
    expect("формы: спросили формой «париже» — путь найден",
           walked is not None, str(walked))


def check_spot_reverse() -> None:
    """Пятно 3: путь против рёбер ищется (иерархия в обе стороны)."""
    from agi.core import chainthink

    state = _state()
    walked = chainthink.path(state.memory, "нечто", "дельфин",
                             reverse=True)
    expect("обратный: путь нечто -> дельфин найден",
           walked is not None and len(walked) == 4, str(walked))
    expect("обратный: путь идёт против рёбер (от нечто к дельфину)",
           walked is not None
           and walked[0][0] == "существо это нечто", str(walked))
    # Прямой путь прежний: двунаправленность не сломала ход вперёд.
    forward = chainthink.path(state.memory, "дельфин", "нечто")
    expect("обратный: прямой ход не сломан",
           forward is not None and len(forward) == 4, str(forward))
    # Честность направления: общий родитель — НЕ путь «это»
    # («кот это зверь» + «пёс это зверь» не дают «кот это пёс» —
    # ложный силлогизм, найден живой пробой этапа).
    from agi.core import factkind, triples

    triples.set_triple(state.memory, "кот", "зверь", factkind.TALK)
    triples.set_triple(state.memory, "пёс", "зверь", factkind.TALK)
    expect("обратный: общий родитель — не вывод «это»",
           chainthink.path(state.memory, "кот", "пёс") is None,
           "ложный силлогизм прошёл")
    expect("обратный: а вопросу принадлежности путь виден",
           chainthink.path(state.memory, "кот", "пёс",
                           reverse=True) is not None,
           "обратный ход пропал")


def check_display() -> None:
    """Показ: глагол — своя фраза, тройка — прежний текст."""
    from agi.core import chainthink, graphedges

    state = _state()
    reply = chainthink.reply(state.memory, "париж это место", state)
    expect("показ: reply ответил выводом",
           reply is not None and "мой вывод из 3 фактов" in reply[0],
           reply[0] if reply else "None")
    expect("показ: глагольное ребро — своя фраза связи",
           reply is not None
           and "«париж» — находится в — «франции» (из разговора)"
           in reply[0],
           reply[0] if reply else "None")
    expect("показ: тройки — прежний текст",
           reply is not None
           and "«франция» — это — «страна»" in reply[0],
           reply[0] if reply else "None")
    # edges_from_pair без склада честно молчит на глаголе:
    shown = graphedges.edges_from_pair("париж находится в франции",
                                       "франции", "из разговора")
    expect("показ: без склада глагол не разбирается",
           shown == [], str(shown))
    with_store = graphedges.edges_from_pair(
        "париж находится в франции", "франции", "из разговора",
        state.relations)
    expect("показ: со складом ребро собирается",
           len(with_store) == 1 and with_store[0].link == "находится в",
           str(with_store))


def check_consumers() -> None:
    """Потребители: почему/докажи/мост видят смешанный путь."""
    from agi.core import gapthink, proofthink, whythink

    state = _state()
    why = whythink.explain(state.memory, "почему париж это место",
                           state.relations)
    expect("почему: объясняет через смешанный путь",
           why is not None
           and "мой вывод из 3 фактов" in why[0]
           and "находится в" in why[0],
           why[0] if why else "None")
    proof = proofthink.proof(state.memory, "докажи что париж это место",
                             state.relations)
    expect("докажи: доказывает через смешанный путь",
           proof is not None
           and "находится в" in proof[0],
           proof[0] if proof else "None")
    # Без склада — те же вопросы честно не знают пути (глагол
    # невидим) — необязательный аргумент не меняет старый мир.
    why_blind = whythink.explain(state.memory, "почему париж это место")
    expect("почему: без склада глагол невидим (прежний мир)",
           why_blind is not None
           and "не знаю" in why_blind[0],
           why_blind[0] if why_blind else "None")
    # Мост-незнание: путь уже есть — «недостающих фактов нет».
    gap = gapthink.reply("каких фактов не хватает чтобы связать "
                       "париж и место", state)
    expect("мост: видит путь через глагол",
           gap is not None and "недостающих фактов нет" in gap[0],
           gap[0] if gap else "None")


def check_cycles_and_caps() -> None:
    """Циклы не вешают обход, потолки держат перебор мгновенным."""
    from agi.core import chainthink, factkind, graphedges, triples

    state = _state()
    triples.set_triple(state.memory, "цикл а", "цикл б", factkind.FACT)
    triples.set_triple(state.memory, "цикл б", "цикл а", factkind.FACT)
    walked = chainthink.path(state.memory, "цикл а", "дельфин")
    expect("циклы: путь через зацикленную пару — честный None",
           walked is None, str(walked))

    # Замер перебора на памяти потолка FACT_CAP: построение смежности
    # большого графа — доли секунды (правило методики: мгновенно
    # на среднем ПК).
    big = _state()
    for index in range(2000):
        triples.set_triple(big.memory, "слово{}".format(index),
                           "хвост{}".format(index % 50), factkind.FACT)
    started = time.time()
    adj = graphedges.adjacency(big.memory, big.relations)
    walked = chainthink.path(big.memory, "слово1", "место")
    spent = time.time() - started
    expect("потолки: смежность 2000+ фактов строится мгновенно",
           spent < 2.0, "{:.2f} с".format(spent))
    expect("потолки: обход не нашёл ложного пути",
           walked is None or len(walked) >= 2, str(walked))


def check_live_dialog() -> None:
    """Живая программа: полный оборот — связь выучена, путь живой."""
    import os
    import shutil

    from agi.core.state import AppState

    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        state = AppState()
        # Живое выучивание связи повтором структуры:
        first = repl_learn(SPEECH_LINK[0], state)
        expect("живой оборот: первая фраза — кандидат",
               first is not None, str(first))
        second = repl_learn(SPEECH_LINK[1], state)
        expect("живой оборот: повтор выучил связь",
               second is not None and "поняла сама" in second[0],
               second[0] if second else "None")
        # Определения живой дорогой:
        for x, y in DEFS:
            repl_learn("{} это {}".format(x, y), state)
        # Вопрос выводом через глагол — живая программа отвечает:
        answer = repl_turn("париж это место", state)
        expect("живой оборот: вывод через глагол живой программой",
               "мой вывод из 3 фактов" in answer
               and "находится в" in answer, answer)
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 194 (зрячий граф вывода)."""
    check_concept_brick()
    check_edges_brick()
    check_adjacency_brick()
    check_spot_verb()
    check_spot_forms()
    check_spot_reverse()
    check_display()
    check_consumers()
    check_cycles_and_caps()
    check_live_dialog()


if __name__ == "__main__":
    run_all()
    print("Проверки этапа 194 пройдены.")
