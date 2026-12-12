# -*- coding: utf-8 -*-
"""Проверки этапа 192 (порождение в ветвях смысла: сводка о слове
и знание по смыслу достраиваются догадкой).

Шаг 6 столпа «Порождение» (Глобальные планы, уровень 10): этап 191
достроил догадкой ответ по знакомым словам; этап 192 переводит
следующие две ветви смысла — сводку о слове («что ты знаешь про X»
без знания) и знание по смыслу («что такое X» без знания, но сосед
поля со знанием): честное «не знаю»/«рядом встречалось» теперь
дополняется продолжением мысли из нейро-модели. Текст строки догадки
вынесен в общий кирпичик embedspeak.line — одна строка на все ветви.

Что проверяется (живыми пробами по коду):

1. СВОДКА: «что ты знаешь про X» без знания и с материалом модели —
   «Про «X» я пока ничего не знаю» + строка догадки + подсказка
   научить (материал жив, знание — прежнее);
2. ТИШИНА СВОДКИ ЧЕСТНА: материала нет (слова не в модели) — текст
   прежний до буквы, строки догадки нет;
3. ЗНАНИЕ ГЛАВНЕЕ: при живом знании карта собирается БЕЗ догадки —
   достройка живёт только в пробеле, знание догадкой не шумит;
4. ЗНАНИЕ ПО СМЫСЛУ: «что такое X» без знания слова, но сосед поля
   со знанием — сосед делится знанием, догадка дописана; причина
   ветви прежняя, зона живёт (no_answer);
5. ТИШИНА СМЫСЛА ЧЕСТНА: без речи опыта строка догадки не звучит;
6. СЛОВА ДОГАДКИ — только живая речь пользователя (heard_user);
7. ДЕТЕРМИНИЗМ: один опыт — одна достройка (обе ветви);
8. ЖИВАЯ ПРОГРАММА: сводка с догадкой видна в диалоге и переживает
   перезапуск (модель в embed.json).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir, run_program

# Речь опыта: продолжения после «суп» и «кофе» строятся фразовыми
# парами (суп -> вкусно/хлебом, кофе -> утром/крепкий), слова
# шаблонов собственных ответов сюда не входят.
SPEECH = ("мама готовит суп вкусно\n"
          "мы ели суп с хлебом\n")

# Речь для ветви смысла (кофе): слово не ключ и не значение фактов —
# знакомые слова и обратная цепочка молчат, доходит до смысла.
MEAN_SPEECH = ("я пью кофе утром\n"
               "мы пили кофе вечером\n"
               "я люблю кофе крепкий\n")

# Вопросы живых проб.
SUMMARY_PHRASE = "что ты знаешь про суп"
MEANING_PHRASE = "что такое кофе"


def _summary_state():
    """Состояние: речь опыта есть, знания о слове нет."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    for line in SPEECH.strip().split("\n"):
        state.embed.hear(line)
    return state


def _meaning_state():
    """Состояние: слово без факта, сосед поля со знанием, речь жива."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    for line in MEAN_SPEECH.strip().split("\n"):
        state.embed.hear(line)
    # «кофе» встречается в ключе факта (поле связывает слова записи),
    # но НЕ в значениях (обратная цепочка молчит) и НЕ само ключом
    # (знакомые слова молчат); сосед «напиток» — прямой факт.
    state.memory.set_fact("чёрный кофе", "бодрый напиток", "из разговора")
    state.memory.set_fact("напиток", "то что пьют", "из разговора")
    return state


def check_summary_completion() -> None:
    """Сводка без знания: «не знаю» + догадка + подсказка научить."""
    from agi.core import mind

    state = _summary_state()
    reply, reason, confidence = mind.think_with_source(SUMMARY_PHRASE, state)
    expect("сводка: причина — знания нет",
           reason.startswith("сводка о слове «суп»"), reason)
    expect("сводка: честное «не знаю» прозвучало",
           "Про «суп» я пока ничего не знаю." in reply, reply[:160])
    expect("сводка: догадка достроила пробел",
           "нейро-модель опыта подсказывает продолжение" in reply, reply)
    expect("сводка: пометка честности — вывод, не факт",
           "вывод, не факт" in reply, reply)
    expect("сводка: подсказка научить жива",
           "Просто скажите мне" in reply, reply[-160:])
    expect("сводка: уверенность прежняя", confidence == "не уверен",
           confidence)


def check_summary_silence() -> None:
    """Тишина сводки честна: материала нет — текст прежний до буквы."""
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)  # ни речи, ни знаний
    reply, reason, _confidence = mind.think_with_source(SUMMARY_PHRASE, state)
    expect("тишина: причина — знания нет",
           reason.startswith("сводка о слове «суп»"), reason)
    expect("тишина: догадки в ответе нет",
           "нейро-модель опыта подсказывает" not in reply, reply)
    expect("тишина: текст прежний (не знаю + подсказка)",
           reply == "Про «суп» я пока ничего не знаю.\n"
                    "Просто скажите мне: «суп это значение» — "
                    "и я буду знать.", reply)


def check_summary_knowledge_first() -> None:
    """Знание главнее: карта со знанием собирается БЕЗ догадки."""
    from agi.core import mind

    state = _summary_state()
    state.memory.set_fact("суп", "горячее блюдо", "из разговора")
    reply, reason, _confidence = mind.think_with_source(SUMMARY_PHRASE, state)
    expect("знание: причина — сводка с фактами",
           reason.startswith("сводка о слове «суп» (факты)"), reason)
    expect("знание: карта собралась", "Всё, что я знаю про «суп»" in reply,
           reply[:120])
    expect("знание: догадка не шумит в полной карте",
           "нейро-модель опыта подсказывает" not in reply, reply)


def check_meaning_completion() -> None:
    """Знание по смыслу: сосед делится знанием, догадка дописана."""
    from agi.core import answerkind, mind

    state = _meaning_state()
    reply, reason, _confidence = mind.think_with_source(MEANING_PHRASE, state)
    expect("смысл: причина — ассоциация поля",
           reason.startswith("знакомые слова по ассоциации поля"), reason)
    expect("смысл: сосед поделился знанием",
           "про которое я знаю: напиток = то что пьют" in reply, reply)
    expect("смысл: догадка дописана",
           "нейро-модель опыта подсказывает продолжение" in reply, reply)
    expect("смысл: зона живёт (no_answer)", answerkind.no_answer(reason),
           reason)


def check_meaning_silence() -> None:
    """Тишина смысла честна: без речи строки догадки нет."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("чёрный кофе", "бодрый напиток", "из разговора")
    state.memory.set_fact("напиток", "то что пьют", "из разговора")
    from agi.core import mind

    reply, _reason, _confidence = mind.think_with_source(MEANING_PHRASE, state)
    expect("смысл без речи: сосед делится знанием",
           "про которое я знаю: напиток = то что пьют" in reply, reply)
    expect("смысл без речи: строки догадки нет",
           "нейро-модель опыта подсказывает" not in reply, reply)


def check_guess_words_and_determinism() -> None:
    """Слова догадки — речь пользователя; один опыт — одна достройка."""
    from agi.core import embedwords, mind

    state = _summary_state()
    reply, _reason, _confidence = mind.think_with_source(SUMMARY_PHRASE, state)
    # Догадка — кавычки после пометки порождения (не кавычки слова
    # вопроса, которое звучит раньше).
    quoted = reply.split("продолжение: «", 1)[1].split("»", 1)[0].split()
    expect("слова: догадка непустая", len(quoted) >= 2, str(quoted))
    expect("слова: все — живая речь пользователя",
           all(embedwords.heard_user(state.embed, word) for word in quoted),
           str(quoted))
    first = mind.think_with_source(SUMMARY_PHRASE, _summary_state())
    second = mind.think_with_source(SUMMARY_PHRASE, _summary_state())
    expect("детерминизм: сводка одна и та же", first == second)
    third = mind.think_with_source(MEANING_PHRASE, _meaning_state())
    fourth = mind.think_with_source(MEANING_PHRASE, _meaning_state())
    expect("детерминизм: смысл один и тот же", third == fourth)


def check_live_program() -> None:
    """Живая программа: сводка с догадкой переживает перезапуск.

    Этап 234 (столп «Ученик мышления»): повтор ТОЙ ЖЕ фразы после
    ответа с догадкой — исход «прошлый ответ не помог», промах
    переживает перезапуск (склад data/outcome.json), догадка той
    фразы отступает. Суть проверки — живость МОДЕЛИ, а не повтор
    текста: после рестарта спрашивается НОВАЯ формулировка того же
    слова — её догадка свежая (промах не тоталитарен: наказана
    только промахнувшаяся фраза).
    """
    data = isolated_data_dir()
    try:
        first = run_program(SPEECH
                            + SUMMARY_PHRASE + "\nвыход\n").stdout
        ok = ("Про «суп» я пока ничего не знаю" in first
              and "нейро-модель опыта подсказывает продолжение" in first)
        expect("живой запуск: не знаю + догадка в диалоге", ok,
               first[-500:] if not ok else "")
        # Повтор той же фразы — догадка отступила (исход этапа 233/234).
        second = run_program(SUMMARY_PHRASE + "\nвыход\n").stdout
        ok = ("Про «суп» я пока ничего не знаю" in second
              and "нейро-модель опыта подсказывает продолжение"
              not in second)
        expect("живой запуск: повтор — догадка отступила (промах "
               "пережил перезапуск)", ok, second[-500:] if not ok else "")
        # Новая формулировка — свежая догадка: модель жива.
        third = run_program("что ты знаешь о суп\nвыход\n").stdout
        ok = ("Про «суп» я пока ничего не знаю" in third
              and "нейро-модель опыта подсказывает продолжение" in third)
        expect("живой запуск: догадка пережила перезапуск (новая "
               "формулировка — свежая догадка)", ok,
               third[-500:] if not ok else "")
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 192 одной командой."""
    check_summary_completion()
    check_summary_silence()
    check_summary_knowledge_first()
    check_meaning_completion()
    check_meaning_silence()
    check_guess_words_and_determinism()
    check_live_program()


if __name__ == "__main__":
    run_all()
