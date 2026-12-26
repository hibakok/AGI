# -*- coding: utf-8 -*-
"""Проверки этапа 161 (цепной вывод из N фактов — разрыв 6 разбора).

Разрыв, найденный по КОДУ (не по документации): вывод системы
соединял РОВНО ДВА факта (triples.derive — жёстко одна середина M,
один вложенный цикл; потолок написан руками на этапе 55). Человек
из «москва это столица россии» + «столица россии это главный город»
+ «главный город это место» делает трёхшаговый вывод легко — прежняя
система не могла ВОВСЕ: третье ребро графа знания было для неё
невидимым, а «москва это место» честно проваливалось в выслушивание
определений (живой дефект, показанный в проверке узнавания).

Этап 161 снимает потолок поиском пути по графу знания (новый модуль
agi/core/chainthink.py): вершины — понятия, рёбра — факты «X это Y»
(пары и тройки одной валютой, from_pair), обход в ширину от X до Y
(кратчайший путь честно главный), посещённые понятия не повторяются
(циклы памяти не водят поиск по кругу), потолки MAX_DEPTH/VISIT_CAP
держат перебор мгновенным. Ответ помечен «Вывод, не факт», длина
названа честно («мой вывод из 3 фактов»), уверенность «не уверен»,
фраза не закрывается (no_answer) — та же валюта, что у вывода из 2
фактов. Идёт в мышлении сразу после derive_reply (короткий путь —
прямой кирпичик этапа 55, он главнее) и до выслушивания.

Правки этапа: agi/core/chainthink.py (новый модуль: path/reply/
used_facts); agi/core/mind.py (ветвь цепного вывода после derive);
agi/core/answerkind.py (no_answer: «вывод из N фактов» не закрывает
фразу; _KIND_PREFIXES: вид «цепной вывод»); agi/core/limits.py
(пределы честности называют новую границу цепочки — до MAX_DEPTH
фактов поиском, константой модуля); identity — 0.154.0.

Что проверяется:

1. КИРПИЧИК path: цепь из 3 рёбер проходится, кратчайший путь
   главнее длинного, посещённые не повторяются (циклы — None),
   прямой факт сам себя не выводит, путь из 1 ребра — не вывод;
2. ЧЕСТНОСТЬ reply: длина названа, путь показан построчно, пометка
   «Вывод, не факт», уверенность «не уверен», причина называет все
   факты цепочки;
3. ПОРЯДОК мышления: вывод из 2 фактов отвечает раньше цепного
   (короткий путь — прямой кирпичик), после научения прямой факт
   главнее вывода;
4. НЕЗАКРЫТИЕ: цепной вывод не закрывает фразу (no_answer) — зона
   живёт до научения, как у всех выводов;
5. СТАРАЯ ПАМЯТЬ: пары «ключ = значение» — рёбра той же валюты;
6. ПОТОЛКИ: путь длиннее MAX_DEPTH — честный None, VISIT_CAP не
   вешает поиск на большой памяти (замер времени);
7. ГЕНЕРАЦИОННАЯ ЧЕСТНОСТЬ: словарём ДО этапа (grep по triples.py
   прошлой версии) вывода длиннее 2 не существовало — та же просьба
   той же памяти отвечала выслушиванием, не выводом;
8. ЖИВАЯ ПРОГРАММА: трёхшаговый вывод в живом диалоге двойным
   кликом (python -m agi), переживает научение.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
import time

from checklib import expect, isolated_data_dir, repl_turn, run_program


def _chain_state():
    """Состояние-цепь из трёх рёбер: москва → столица россии → главный город → место."""
    from agi.core import triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "москва", "столица россии")
    triples.set_triple(state.memory, "столица россии", "главный город")
    triples.set_triple(state.memory, "главный город", "место")
    return state


def check_path_brick() -> None:
    """Кирпичик path: цепь проходится, кратчайший главный, циклы и границы честны."""
    from agi.core import chainthink, triples

    state = _chain_state()
    walked = chainthink.path(state.memory, "москва", "место")
    expect("цепь: три ребра проходятся",
           walked is not None and len(walked) == 3, str(walked))
    expect("цепь: путь — цепочка фактов в порядке следования",
           walked is not None
           and [one for one, _two, _kind in walked] == [
               "москва это столица россии",
               "столица россии это главный город",
               "главный город это место"], str(walked))
    # Прямой факт и вывод — не конкуренты: прямой факт отвечает
    # раньше (fact_lookup в порядке мышления), путь из 3 рёбер
    # остаётся честным выводом, но мышление выбирает прямое знание
    # (проверяется в check_no_close).
    short = _chain_state()
    triples.set_triple(short.memory, "москва", "место")  # прямой факт
    expect("цепь: прямой факт не отменяет путь (конкурентов нет)",
           chainthink.path(short.memory, "москва", "место") is not None,
           "")
    # Цикл памяти не водит поиск по кругу: а → б → а, цели нет.
    cycled = _chain_state()
    triples.set_triple(cycled.memory, "а", "б")
    triples.set_triple(cycled.memory, "б", "а")
    expect("цепь: цикл не вешает поиск",
           chainthink.path(cycled.memory, "а", "в") is None, "")
    # Прямой факт сам себя не выводит (посещённые не повторяются:
    # «X это Y» + «Y это Y» — не цепочка).
    solo = _chain_state()
    triples.set_triple(solo.memory, "кит", "животное")
    expect("цепь: прямой факт сам себя не выводит",
           chainthink.path(solo.memory, "кит", "животное") is None, "")
    # Путь из одного ребра — не вывод: ответ уже есть (fact_lookup).
    expect("цепь: одно ребро — не вывод",
           chainthink.path(state.memory, "москва", "столица россии")
           is None, "")
    # Пустые стороны — честный None (не выдумывать путь из ничего).
    expect("цепь: пустая сторона — None",
           chainthink.path(state.memory, "", "место") is None, "")
    # Старая пара — ребро той же валюты (from_pair один для всех).
    paired = _chain_state()
    paired.memory.set_fact("москва", "столица россии")  # пара, не тройка
    walked = chainthink.path(paired.memory, "москва", "место")
    expect("цепь: старая пара — тоже ребро",
           walked is not None and len(walked) == 3, str(walked))
    # used_facts — сколько фактов в пути (для текстов).
    expect("цепь: used_facts считает рёбра",
           chainthink.used_facts(walked or []) == len(walked or []), "")


def check_short_first() -> None:
    """Порядок мышления: короткий путь (этап 55) отвечает раньше цепного."""
    from agi.core import mind

    # Цепь из двух рёбер отвечает СТАРЫМ кирпичиком этапа 55.
    two = _chain_state()
    reply, reason, _confidence = mind.think_with_source(
        "москва это место", two)
    # Прямого пути из 2 нет (москва → столица россии → главный город
    # → место — три ребра), но проверим честный порядок на цепи из 2.
    from agi.core import triples
    from agi.core.state import AppState

    pair_state = AppState(ram=True)
    triples.set_triple(pair_state.memory, "кит", "млекопитающее")
    triples.set_triple(pair_state.memory, "млекопитающее", "животное")
    reply, reason, _confidence = mind.think_with_source(
        "кит это животное", pair_state)
    expect("порядок: два факта — прежний вывод этапа 55",
           reason.startswith("вывод из 2 фактов"), reason)
    # Цепь из трёх — новый цепной вывод, старый молчит.
    state = _chain_state()
    reply, reason, _confidence = mind.think_with_source(
        "москва это место", state)
    expect("порядок: три факта — цепной вывод",
           reason.startswith("вывод из 3 фактов"), reason)
    expect("порядок: ответ называет длину пути",
           "мой вывод из 3 фактов" in reply, reply[:120])


def check_reply_honesty() -> None:
    """Честность ответа: путь показан, длина названа, пометки на месте."""
    from agi.core import chainthink

    state = _chain_state()
    reply, reason, confidence = chainthink.reply(state.memory,
                                                 "москва это место")
    expect("ответ: заголовок «мой вывод из 3 фактов»",
           reply.startswith("«москва» — это — «место» — "
                            "мой вывод из 3 фактов"), reply[:100])
    expect("ответ: путь показан построчно",
           "— «москва» — это — «столица россии»" in reply
           and "— «столица россии» — это — «главный город»" in reply
           and "— «главный город» — это — «место»" in reply, reply)
    expect("ответ: пометка вывода и зов научить",
           "Вывод, не факт" in reply
           and "«москва это место»" in reply, reply)
    expect("ответ: причина называет все факты цепочки",
           reason == "вывод из 3 фактов: «москва» — это — "
                     "«столица россии» + «столица россии» — это — "
                     "«главный город» + «главный город» — это — "
                     "«место»", reason)
    expect("ответ: уверенность «не уверен»",
           confidence == "не уверен", confidence)
    # Границы узнавания: не «X это Y» — None.
    expect("ответ: без связи «это» — None",
           chainthink.reply(state.memory, "что такое москва") is None, "")
    expect("ответ: связи нет в середине — None",
           chainthink.reply(state.memory, "это место") is None, "")


def check_no_close() -> None:
    """Цепной вывод не закрывает фразу: зона живёт до научения."""
    from agi.core import mind, triples

    state = _chain_state()
    reply, reason, _confidence = mind.think_with_source(
        "москва это место", state)
    expect("незакрытие: цепной вывод — no_answer",
           mind.no_answer(reason), reason)
    expect("незакрытие: вид ответа — цепной вывод",
           reason.startswith("вывод из"), reason)
    # Научение закрывает: прямой факт отвечает сам, вывод молчит.
    triples.set_triple(state.memory, "москва", "место")
    taught, taught_reason, _confidence = mind.think_with_source(
        "москва это место", state)
    expect("незакрытие: после научения — прямой факт",
           "Я это помню" in taught and "вывод из" not in taught_reason,
           taught_reason)


def check_caps() -> None:
    """Потолки: путь длиннее MAX_DEPTH — None; большой граф — мгновенно."""
    from agi.core import chainthink, triples
    from agi.core.state import AppState

    # Цепь длиннее потолка — честный отказ.
    long_state = AppState(ram=True)
    words = ["в0", "в1", "в2", "в3", "в4", "в5", "в6"]
    for index in range(len(words) - 1):
        triples.set_triple(long_state.memory, words[index], words[index + 1])
    expect("потолок: цепь длиннее MAX_DEPTH — None",
           chainthink.path(long_state.memory, "в0", "в6") is None, "")
    # Цепь ровно потолка — проходит (MAX_DEPTH рёбер допустимо).
    # Этап 446 (перегон за фактом, прецедент 424): потолок вырос
    # 4 -> 5 (ярус 3 экзамена ума показал глубину красной картой
    # слепоты) — цепь «ровно потолка» честно длиннее на одно ребро;
    # смысл проверки прежний: путь РОВНО потолка проходит, длиннее —
    # честный отказ (сцена ниже).
    fit = AppState(ram=True)
    fit_words = ["г0", "г1", "г2", "г3", "г4", "г5"]
    for index in range(len(fit_words) - 1):
        triples.set_triple(fit.memory, fit_words[index], fit_words[index + 1])
    walked = chainthink.path(fit.memory, "г0", "г5")
    expect("потолок: цепь ровно потолка — проходит",
           walked is not None and len(walked) == chainthink.MAX_DEPTH,
           str(walked))
    # Большой граф (400 понятий-цепочек) — поиск не выходит из мгновенного.
    big = AppState(ram=True)
    for number in range(400):
        triples.set_triple(big.memory, "с{}".format(number),
                           "с{}".format(number + 1))
    started = time.monotonic()
    found = chainthink.path(big.memory, "с0", "с399")
    spent = time.monotonic() - started
    expect("потолок: большой граф — путь в глубину потолка не найден",
           found is None, str(found))
    expect("потолок: большой граф — поиск мгновенен",
           spent < 1.0, "{:.3f} с".format(spent))
    # VISIT_CAP срезает перебор честно: даже широкий граф отвечает
    # быстро (замер — не регрессия живого диалога).
    wide = AppState(ram=True)
    for number in range(600):
        wide.memory.set_fact("ш{}".format(number), "цель")
    started = time.monotonic()
    found = chainthink.path(wide.memory, "ш0", "нет такой цели")
    spent = time.monotonic() - started
    expect("потолок: широкий граф — честный None и мгновенно",
           found is None and spent < 1.0,
           "{} — {:.3f} с".format(found, spent))


def check_generation() -> None:
    """Генерационная честность: до этапа вывода длиннее 2 не существовало."""
    from pathlib import Path

    from checklib import ROOT

    # Словарь ДО этапа: в triples.py прошлой версии потолок написан
    # руками — ровно одна середина (git-история этапа 55: «длинные
    # цепочки — следующие шаги ступени»). Живая сверка: той же памяти
    # прошлая версия ответила бы выслушиванием, текущая отвечает
    # выводом (сам прогон — в gencmp.py сверкой двух копий кода;
    # здесь — статическая гарантия: derive не умеет больше двух).
    from agi.core import triples

    source = Path(ROOT, "agi", "core", "triples.py").read_text(
        encoding="utf-8")
    expect("генерация: derive по-прежнему ровно две стороны",
           "for key2, value2, obj in about(memory, middle):" in source
           and "длинные цепочки — следующие шаги" in source, "")
    # Прежний текст ответа этапа 55 не изменился — дословно.
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "кит", "млекопитающее")
    triples.set_triple(state.memory, "млекопитающее", "животное")
    from agi.core import chainthink  # noqa: F401 — новый модуль живёт

    old = triples.derive_reply(state.memory, "кит это животное")
    expect("генерация: прежний вывод из 2 фактов — дословно",
           old is not None and old[0].startswith(
               "«кит» — это — «животное» — мой вывод из 2 фактов:"),
           str(old)[:100])


def check_e2e() -> None:
    """Сквозная проверка (этап 161): трёхшаговый вывод живым запуском."""
    folder = tempfile.mkdtemp(prefix="agi_stage161_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "запомни москва это столица россии\n"
            "запомни столица россии это главный город\n"
            "запомни главный город это место\n"
            "москва это место\n"
            "почему\n"
            "запомни москва это место\n"
            "москва это место\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: цепной вывод из 3 фактов в живом диалоге",
               "мой вывод из 3 фактов" in live.stdout
               and "«москва» — это — «место»" in live.stdout,
               live.stdout[-700:])
        expect("сквозная: «почему» называет путь целиком",
               "вывод из 3 фактов: «москва» — это — «столица россии»"
               in live.stdout, live.stdout[-700:])
        expect("сквозная: после научения — своя тройка",
               live.stdout.count("мой вывод из 3 фактов") == 1
               and "Я это помню: «москва» — это — «место»."
               in live.stdout, live.stdout[-700:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 161 — одной строкой для tools/selfcheck.py."""
    check_path_brick()
    check_short_first()
    check_reply_honesty()
    check_no_close()
    check_caps()
    check_generation()
    check_e2e()
