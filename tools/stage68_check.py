# -*- coding: utf-8 -*-
"""Проверки этапа 68 (тире как связь определения: ступень R5 — шаг 3).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage67_check.py. Способность этапа: сценарий R5 записан дословно
— «москва — столица россии», с тире, — и теперь разбирается так же,
как «москва это столица россии»: отдельно стоящее длинное тире «—» —
та же связь определения, в живой речи и в энциклопедическом тексте.
Тире рядом со словом «это» («москва — это столица») — пунктуация,
а не вторая связь; дефис «-» — не связь (живёт внутри слов и между
числами). Границы прежние: «X — что» — вопрос, не определение; тире
в начале фразы — не связь. Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect


def check_dash_brick() -> None:
    """Кирпичик statement: тире — связь, границы прежние."""
    from agi.core import stated

    expect("тире: «москва — столица россии» — определение",
           stated.statement("москва — столица россии")
           == ("москва", "столица россии"), "")
    expect("тире: регистр и знаки не мешают",
           stated.statement("Москва — столица России!")
           == ("москва", "столица россии"), "")
    expect("тире: рядом со «это» — пунктуация, не вторая связь",
           stated.statement("москва — это столица россии")
           == ("москва", "столица россии"), "")
    expect("тире: «это» рядом с тире — тоже одна связь",
           stated.statement("москва это — столица россии")
           == ("москва", "столица россии"), "")
    expect("тире: дефис — не связь",
           stated.statement("москва - столица россии") is None, "")
    expect("тире: «X — что» — вопрос, не определение",
           stated.statement("москва — что") is None, "")
    expect("тире: тире в начале — не связь",
           stated.statement("— это город") is None, "")


def check_hearing_dash() -> None:
    """Выслушивание: тире-высказывание — знание «из разговора»."""
    from agi.core import mind, stated
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply, reason, confidence = mind.think_with_source(
        "москва — столица россии", state)
    expect("выслушал тире: знание без команды",
           "Услышал и запомнил" in reply, reply[:120])
    expect("выслушал тире: вид «из разговора»",
           state.memory.kind("москва это столица россии") == "из разговора",
           str(state.memory.items()))
    expect("выслушал тире: причина называет источник",
           reason.startswith("из разговора"), reason)
    answer = mind.think("что такое москва", state)
    expect("выслушал тире: вопрос отвечает знанием",
           "столица россии" in answer, answer[:100])


def check_text_dash() -> None:
    """Абзац: энциклопедический текст с тире — опыт (этап 67 жив)."""
    from agi.core import mind, passage
    from agi.core.state import AppState

    state = AppState(ram=True)
    material = ("Москва — столица России. Санкт-Петербург — второй "
                 "по величине город страны.")
    expect("абзац с тире: узнаётся как материал",
           passage.is_material(material), "")
    reply, reason, _confidence = mind.think_with_source(material, state)
    expect("абзац с тире: определения извлечены",
           state.memory.get_fact("москва это столица россии") == "столица россии"
           and state.memory.get_fact(
               "санкт петербург это второй по величине город страны")
           == "второй по величине город страны",
           str(state.memory.items()))
    expect("абзац с тире: отчёт честен",
           "Прочитал ваш текст как опыт" in reply
           and reason.startswith("из вашего текста"), reply[:120])


def run_all() -> None:
    """Все проверки этапа 68 — одной строкой для tools/selfcheck.py."""
    check_dash_brick()
    check_hearing_dash()
    check_text_dash()
