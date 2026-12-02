"""Цикл диалога: прочитать строку → команда или мышление → напечатать ответ.

Каждая реплика по пути записывается в журнал сессии (core/journal.py)
и считается счётчиками (core/counters.py) — это «самонаблюдение»
(этап 4 docs/ROADMAP.md). Фраза без ответа попадает в слепые зоны
(core/gaps.py, этап 11): Агни учится на том, чего не знает, и после
HINT_AFTER фраз сам предлагает «чему научиться»; фразу, которую
спрашивают повторно, Агни называет прямо в ответе и просит научить
именно её (этап 16, learn.repeated_hint — обучение в момент диалога),
а с этапа 25 — если слово фразы объединяет группу похожих зон,
сам предлагает и готовое правило «когда слово = ответ» (кандидат-
правило из собственного опыта: самоулучшение изнутри, уровень 9
«Глобальных планов»).
Каждый ответ считается по уровню уверенности (этап 19,
note_answer — самооценка надёжности): «статус» и «дневник» показывают,
насколько Агни уверен в ответах этой встречи.
"""
from __future__ import annotations

from ..core import mind
from ..core.state import AppState
from . import commands, learn, reader, ui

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


def note_gap(text: str, reply: str, reason: str, state: AppState) -> str:
    """Запоминает фразу без ответа и дописывает подсказки самообучения.

    Единый путь «фразы без ответа» (этап 11 + этап 16): счётчик,
    слепая зона (data/gaps.json — из таких фраз вырастает самообучение)
    и подсказки. Точная подсказка по горячей зоне (этап 16: фразу
    спрашивают повторно — Агни сам называет её и просит научить именно
    её) важнее общей (learn_hint — про все зоны разом): когда срабатывают
    обе, показывается точная. Ответ по знакомым словам сам просит
    научить («Научи меня целиком») — точная подсказка его не дублирует,
    работает общая. Возвращает ответ с подсказкой (или исходный,
    если подсказок нет).

    Этим же кирпичиком пользуется мастерская (tools/checklib.py,
    repl_learn) — путь живого диалога один на всех.
    """
    state.counters.bump("без ответа")
    asked = state.gaps.note(text)
    hint = learn_hint(state)
    repeated = learn.repeated_hint(state, text, asked)
    if repeated and mind.is_fallback(reason):
        hint = repeated
    if hint:
        return reply + "\n" + hint
    return reply


def note_answer(reason: str, confidence: str, state: AppState) -> None:
    """Помнит последний ответ и считает его качество (этап 19).

    Одно место цикла диалога для «почему» и самооценки надёжности:
    причина и уверенность последнего ответа (их показывает команда
    «почему») плюс счётчик — каждый ответ считается по своему уровню
    уверенности («уверен» / «скорее уверен» / «не уверен»): имя
    счётчика — сам уровень. «Статус» и «дневник» собирают из этих
    счётчиков строку качества ответов встречи. Этим же кирпичиком
    пользуется мастерская (tools/checklib.py, repl_learn) — путь живой
    реплики один на всех (прецедент — note_gap).
    """
    state.last_reason = reason
    state.last_confidence = confidence
    state.counters.bump(confidence)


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
                reply = note_gap(text, reply, reason, state)
        else:
            state.counters.bump("команды")
            reason = "команда «{}»".format(text.split()[0].lower())
            confidence = "уверен"
        # Помним, откуда последний ответ и насколько он уверен: это
        # покажет «почему», а счётчик качества — «статус» и «дневник»
        # (этап 19, самооценка надёжности).
        note_answer(reason, confidence, state)
        # Журнал — данные, а не оформление: пометки статуса не пишем.
        state.journal.write_agent(ui.plain(reply))
        ui.print_reply(reply)
