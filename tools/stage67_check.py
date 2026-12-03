# -*- coding: utf-8 -*-
"""Проверки этапа 67 (абзац как опыт: ступень R5 — шаг 2).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage57_check.py. Способность этапа: большой вставленный текст
(абзац из нескольких предложений с определениями) — не команда,
а опыт: определения извлекаются сами, знание пишется видом «из текста»,
источник честно называется в ответе («Из вашего текста») и в «почему»
(«из вашего текста»), уверенность не выше «скорее уверен»; известное
не перезаписывается (факт команды главнее), вывод подтверждается
текстом (становится фактом), спор называется спором и спрашивает,
непонятое честно перечисляется. Границы: одно предложение — живая речь
(этап 57, «из разговора»), вопросы с точками — не материал, составной
вопрос не превращается в текст. Сюда же: скорость большого текста,
«статус», сквозной запуск с перезапуском. Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
import time

from checklib import expect, run_program

# Сценарный абзац проверки: 3 верных определения + 1 непонятное
# предложение (без связи — тире и «это» теперь связи, этап 68). N (число
# верных фактов) фиксируется здесь — сценарий R5 требует «≥ N верно,
# ложных — ноль» (см. проверку сценария).
SCENARIO_TEXT = ("Токио — это столица Японии. Токио очень красив. "
                 "Париж — это столица Франции. Рим — это столица Италии.")


def check_sentences_brick() -> None:
    """Кирпичик sentences: разбор сырого текста на предложения."""
    from agi.core import passage

    expect("предложения: точка делит текст",
           passage.sentences("Токио — это столица. Токио — огромный город.")
           == ["Токио — это столица", "Токио — огромный город"], "")
    expect("предложения: вопрос и восклицание делят так же",
           passage.sentences("Кто здесь? Токио! Рим;")
           == ["Кто здесь", "Токио", "Рим"], "")
    expect("предложения: многоточие — один разрыв",
           passage.sentences("Токио… город") == ["Токио", "город"], "")
    expect("предложения: без знаков — одно предложение",
           passage.sentences("токио это столица японии")
           == ["токио это столица японии"], "")
    expect("предложения: пустой текст — пустой список",
           passage.sentences("") == [] and passage.sentences("…") == [], "")


def check_material_brick() -> None:
    """Кирпичик is_material: текст и не-текст без ключевых слов."""
    from agi.core import passage

    expect("материал: несколько предложений с определениями",
           passage.is_material("Токио — это столица. Париж — это столица."),
           "")
    expect("материал: одно предложение — живая речь, не текст",
           not passage.is_material("Токио — это столица Японии."), "")
    expect("материал: вопросы с точками — не материал",
           not passage.is_material("что такое москва. что такое париж."), "")
    expect("материал: болтовня без определений — не материал",
           not passage.is_material("Привет. Как дела. Пока."), "")
    expect("материал: смешанный текст с одним определением — материал",
           passage.is_material("Токио очень красив. "
                              "Париж — это столица Франции."), "")


def check_extract_brick() -> None:
    """Извлечение: определения из текста — знание, непонятое — в отчёт."""
    from agi.core import passage
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply = passage.reply(SCENARIO_TEXT, state)
    expect("извлечение: текст прочитан как опыт",
           reply is not None and "Прочитал ваш текст как опыт" in reply[0],
           str(reply)[:150])
    expect("извлечение: все 3 определения выучены",
           state.memory.get_fact("токио это столица японии") == "столица японии"
           and state.memory.get_fact("париж это столица франции") == "столица франции"
           and state.memory.get_fact("рим это столица италии") == "столица италии",
           str(state.memory.items()))
    expect("извлечение: знание написано видом «из текста»",
           state.memory.kind("токио это столица японии") == "из текста", "")
    expect("извлечение: ложных фактов — ноль",
           len([key for key, _value in state.memory.items()
                if key not in ("токио это столица японии",
                               "париж это столица франции",
                               "рим это столица италии")]) == 0,
           str(state.memory.items()))
    expect("извлечение: заголовок честно считает предложения",
           "4 предложения" in reply[0] and "выучил 3 новых знания" in reply[0],
           reply[0][:120])
    expect("извлечение: непонятое предложение названо",
           "Не понял" in reply[0] and "Токио очень красив" in reply[0],
           reply[0][:300])
    expect("извлечение: причина называет источник",
           reply[1].startswith("из вашего текста"), reply[1])
    expect("извлечение: уверенность не выше «скорее уверен»",
           reply[2] == "скорее уверен", reply[2])
    expect("извлечение: не текст — None",
           passage.reply("что такое москва. что такое париж.",
                         AppState(ram=True)) is None, "")


def check_priority_fact() -> None:
    """Приоритет: факт команды и разговор главнее извлечённого."""
    from agi.core import passage, stated, triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "кит", "млекопитающее")
    stated.reply("кит это рыба", state)  # знание «из разговора» (этап 57)
    reply = passage.reply("Кит — это рыба. Окунь — это рыба.", state)
    expect("приоритет: факт команды не перезаписан",
           state.memory.kind("кит это млекопитающее") == "факт", "")
    expect("приоритет: разговор не перезаписан извлечённым",
           state.memory.kind("кит это рыба") == "из разговора",
           str(state.memory.items()))
    expect("приоритет: известное показано как знакомое",
           reply is not None and "Уже знал" in reply[0], reply[0][:200])
    expect("приоритет: новое извлечено рядом со знакомым",
           state.memory.kind("окунь это рыба") == "из текста", "")


def check_confirming_inference() -> None:
    """Текст подтверждает вывод: знание становится фактом."""
    from agi.core import passage, triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "берлин", "столица", kind="вывод")
    reply = passage.reply(
        "Берлин — это столица. Берлин — это большой город.", state)
    expect("подтверждение: вывод стал фактом от текста",
           state.memory.kind("берлин это столица") == "факт"
           and reply is not None and "подтвердил 1 вывод" in reply[0],
           str(reply)[:250])


def check_dispute_honesty() -> None:
    """Спор: текст против знания и спор внутри текста — назван и спрошен."""
    from agi.core import passage, triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "кит", "млекопитающее")
    reply = passage.reply("Кит — это рыба. Окунь — это рыба.", state)
    expect("спор: текст против факта — спор назван",
           reply is not None and "Мои факты спорят" in reply[0]
           and "«рыба»" in reply[0] and "«млекопитающее»" in reply[0],
           str(reply)[:250])
    inner_state = AppState(ram=True)
    inner = passage.reply("Москва — это столица. Москва — это деревня.",
                          inner_state)
    expect("спор: спор внутри самого текста — назван и спрошен",
           inner is not None and "Мои факты спорят" in inner[0]
           and "какой из них верен" in inner[0], inner[0][:250])
    expect("спор: обе стороны спора записаны",
           inner_state.memory.get_fact("москва это столица") == "столица"
           and inner_state.memory.get_fact("москва это деревня") == "деревня",
           str(inner_state.memory.items()))


def check_thinking() -> None:
    """Мышление: текст — опыт через живой путь; границы не тронуты."""
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply, reason, confidence = mind.think_with_source(SCENARIO_TEXT, state)
    expect("мышление: текст — опыт, не запасной ответ",
           "Прочитал ваш текст как опыт" in reply, reply[:120])
    expect("мышление: причина — из вашего текста",
           reason.startswith("из вашего текста"), reason)
    expect("мышление: уверенность «скорее уверен»",
           confidence == "скорее уверен", confidence)
    expect("мышление: текст не пишется в слепые зоны",
           state.gaps.count() == 0, str(state.gaps.items()))
    # Вопрос по извлечённому честно называет источник.
    answer, why, _confidence = mind.think_with_source("что такое токио", state)
    expect("мышление: вопрос называет источник «из вашего текста»",
           "Из вашего текста: «токио» — это — «столица японии»" in answer
           and why.startswith("из вашего текста"), answer[:150] + " / " + why[:80])
    # Границы: живая речь и вопросы не стали текстом.
    talk = mind.think_with_source("москва это столица россии", state)
    expect("мышление: одно предложение — разговор, не текст",
           "Услышал и запомнил" in talk[0]
           and state.memory.kind("москва это столица россии") == "из разговора",
           talk[0][:120])
    questions = mind.think_with_source("что такое токио. что такое париж.", state)
    expect("мышление: вопросы с точками — не материал",
           "Прочитал ваш текст" not in questions[0], questions[0][:120])
    # «И» внутри текста — часть опыта: составной вопрос не рвёт материал.
    joined = mind.think_with_source(
        "Токио — это город и столица Японии. Рим — это столица Италии.", state)
    expect("мышление: «и» внутри текста не делит его",
           "Прочитал ваш текст как опыт" in joined[0]
           and state.memory.get_fact("токио это город и столица японии")
           == "город и столица японии", joined[0][:150])
    composite = mind.think_with_source("что такое токио и что такое париж", state)
    expect("мышление: составной вопрос остался составным",
           "столица японии" in composite[0]
           and "столица франции" in composite[0]
           and "Прочитал ваш текст" not in composite[0],
           composite[0][:150])


def check_scenario_r5_step2() -> None:
    """Сценарий R5 — шаг 2: вставить абзац → факты извлечены верно."""
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    mind.think(SCENARIO_TEXT, state)
    # ≥ N (N = 3) фактов извлечено верно — и вопросы отвечаются знанием.
    for word, value in (("токио", "столица японии"),
                        ("париж", "столица франции"),
                        ("рим", "столица италии")):
        answer = mind.think("что такое {}".format(word), state)
        expect("сценарий: «что такое {}» — знанием из текста".format(word),
               "Из вашего текста" in answer and value in answer,
               answer[:120])
    # Ложных фактов — ноль: в памяти только три определения абзаца.
    expect("сценарий: ложных фактов — ноль",
           len(state.memory.items()) == 3, str(state.memory.items()))


def check_speed() -> None:
    """Скорость: большой текст поглощается без задержки диалога."""
    from agi.core import passage
    from agi.core.state import AppState

    state = AppState(ram=True)
    big = " ".join("город{} это страна{}.".format(number, number)
                   for number in range(40))
    started = time.monotonic()
    reply = passage.reply(big, state)
    elapsed = time.monotonic() - started
    expect("скорость: 40 предложений — быстрее 1 с", elapsed < 1.0,
           "{:.3f} с".format(elapsed))
    expect("скорость: все 40 знаний извлечены",
           reply is not None and "выучил 40 новых знаний" in reply[0],
           reply[0][:120] if reply else "")


def check_status() -> None:
    """«Статус» честно показывает знания «из текста» (самонаблюдение)."""
    from agi.console import commands
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    empty = commands.try_handle("статус", state)
    expect("статус: ноль знаний из текста честно виден",
           "из текста: 0" in empty, empty[:300])
    mind.think_with_source(SCENARIO_TEXT, state)
    grown = commands.try_handle("статус", state)
    expect("статус: три знания из текста посчитаны",
           "из текста: 3" in grown, grown[:300])


def check_e2e() -> None:
    """Сквозная проверка (этап 67): абзац живым запуском + перезапуск."""
    folder = tempfile.mkdtemp(prefix="agi_stage67_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            SCENARIO_TEXT + "\n"
            "что такое токио\n"
            "почему\n"
            "статус\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: текст прочитан как опыт без команды",
               "Прочитал ваш текст как опыт" in live.stdout
               and "выучил 3 новых знания" in live.stdout,
               live.stdout[-600:])
        expect("сквозная: непонятое предложение названо",
               "Не понял" in live.stdout and "Токио очень красив"
               in live.stdout, live.stdout[-600:])
        expect("сквозная: вопрос отвечает знанием из текста",
               "Из вашего текста: «токио» — это — «столица японии»."
               in live.stdout, live.stdout[-500:])
        expect("сквозная: «почему» называет источник",
               "из вашего текста" in live.stdout, live.stdout[-500:])
        expect("сквозная: «статус» считает знания из текста",
               "из текста: 3" in live.stdout, live.stdout[-500:])
        # Перезапуск: знание «из текста» живёт в data/memory.json.
        again = run_program("что такое париж\nвыход\n")
        expect("сквозная: знание пережило перезапуск",
               "Из вашего текста: «париж» — это — «столица франции»."
               in again.stdout, again.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 67 — одной строкой для tools/selfcheck.py."""
    check_sentences_brick()
    check_material_brick()
    check_extract_brick()
    check_priority_fact()
    check_confirming_inference()
    check_dispute_honesty()
    check_thinking()
    check_scenario_r5_step2()
    check_speed()
    check_status()
    check_e2e()
