"""Цикл диалога: прочитать строку → команда или мышление → напечатать ответ.

Каждая реплика по пути записывается в журнал сессии (core/journal.py)
и считается счётчиками (core/counters.py) — это «самонаблюдение»
(этап 4 docs/ROADMAP.md). Фраза без ответа попадает в слепые зоны
(core/gaps.py, этап 11): Агни учится на том, чего не знает, и после
HINT_AFTER фраз сам предлагает «чему научиться».
"""
from __future__ import annotations

from ..core import mind
from ..core.state import AppState
from . import commands, reader, ui

# После скольких фраз без ответа Агни сам предлагает научить его
# (авто-подсказка этапа 11 docs/ROADMAP.md; 0 — не предлагать).
HINT_AFTER = 3


def learn_hint(state: AppState) -> str:
    """Авто-подсказка самообучения: одна строка после запасного ответа.

    Появляется, когда фраз без ответа накопилось не меньше HINT_AFTER:
    «я не смог ответить на N фраз — научите меня через «научи …»».
    Пустая строка — подсказка не нужна (фраз мало или уже показана).
    """
    total = state.counters.value("без ответа")
    if total < HINT_AFTER or total % HINT_AFTER != 0:
        return ""
    return ("Я не смог ответить на {} фраз — научите меня: «научи фраза = ответ», "
            "а список пробелов — «чему научиться».".format(total))


def run(state: AppState) -> None:
    """Крутит диалог до команды «выход» или конца ввода (Ctrl+D)."""
    reader.enable_history()  # стрелки вверх/вниз повторяют прежние реплики
    state.journal.start_session()
    while True:
        line = reader.read_line()
        if line is None:
            return
        text = line.strip()
        if not text:
            continue
        state.journal.write_user(text)
        reply = commands.try_handle(text, state)
        if reply is commands.EXIT_REPLY:
            state.journal.write_agent("выход")
            return
        if reply is None:
            state.counters.bump("фразы")
            reply, reason, confidence = mind.think_with_source(text, state)
            # Самонаблюдение (этап 11): фраза без источника — «слепая зона»,
            # её считают отдельно и запоминают (data/gaps.json): из таких
            # фраз вырастает самообучение («чему научиться»). Ответ
            # по знакомым словам (этап 12) тоже не закрывает фразу целиком —
            # правило «не ответили» живёт в одном месте: mind.no_answer.
            if mind.no_answer(reason):
                state.counters.bump("без ответа")
                state.gaps.note(text)
                hint = learn_hint(state)
                if hint:
                    reply = reply + "\n" + hint
        else:
            state.counters.bump("команды")
            reason = "команда «{}»".format(text.split()[0].lower())
            confidence = "уверен"
        # Запоминаем, откуда последний ответ: это покажет «почему».
        state.last_reason = reason
        state.last_confidence = confidence
        # Журнал — данные, а не оформление: пометки статуса не пишем.
        state.journal.write_agent(ui.plain(reply))
        ui.print_reply(reply)
