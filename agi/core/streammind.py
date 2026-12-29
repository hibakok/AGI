# -*- coding: utf-8 -*-
"""Поток в мышлении: шов учёбы оборота, ответ предсказанием, старт и прощание.

Место единственного обучаемого субстрата в живом диалоге. Каждый оборот
слышится моделью целиком (реплика + ответ) — без команд и режимов.
Ветвь «по предсказанию» отвечает, только когда вся остальная система
молчит, опыт достаточен и модель уверена в каждом слове; ответ честно
назван предсказанием, а не знанием (слепая зона фразы живёт).

Кирпичики: learn_turn (оборот -> потеря), recall_reply (фраза -> ответ по
памяти эпизодов), hear_material (текст файла
опыта -> счёт без замера), startup (журнал -> обороты в поток),
background_resume/background_pause (паузы диалога обращаются в «сон»
модели: удержание и обрезка памяти), farewell (остановка фона и запись),
reply (фраза -> ответ предсказанием или None), novelty (фраза ->
новизна по модели), speak (слова -> текст).
"""
from __future__ import annotations

import os
from typing import List, Optional, Tuple

from ..stream import recall
from ..stream.stream import turns_of
READY_STEPS = 12      # шагов обучения до первого ответа предсказанием
READY_TOKENS = 100    # услышанных токенов до первого ответа
MIN_PROB = 0.55      # нижний порог вероятности каждого порождённого слова
SURE_PROB = 0.85     # средняя вероятность, с которой ответ «скорее уверен»
MAX_WORDS = 24        # потолок порождения
CONSOLIDATE_SECONDS = 2.0   # бюджет учёбы журнала при старте (полная модель)
TEST_BUDGET = 0.0     # в проверках мастерской (AGI_STREAM_TINY) старт без консолидации
REASON = "по предсказанию потока"
KIND = "поток"
KIND_MEMORY = "память"
TIGHT = frozenset(".,!?;:")   # знаки, прилипающие к предыдущему слову


def learn_turn(user_text: str, reply_text: str, state) -> None:
    """Шов учёбы: услышать оборот диалога (живой путь и проверки — одна точка).

    Численная авария модели не рвёт диалог: оборот просто не научит.
    """
    try:
        state.stream.turn(user_text, reply_text)
    except (FloatingPointError, OverflowError, ZeroDivisionError, ValueError):
        pass


def hear_material(state, text: str) -> None:
    """Шов файла опыта: текст книги/файла слышит счёт (быстро, без замера).

    Авария модели не рвёт чтение файла: опыт просто не сосчитан.
    """
    if not text:
        return
    try:
        state.stream.text(text)
    except (MemoryError, OverflowError, ValueError):
        pass


def hear_event(state, words: List[str]) -> None:
    """Шов чувств: слова признаков картинки/звука -> поток с маркером `<с>`.

    Одна модель видит и речь, и то, что увидено/услышано; аварийa модели
    не рвёт восприятие — событие просто не сосчитано.
    """
    if words:
        try:
            state.stream.event(" ".join(words))
        except (MemoryError, OverflowError, ValueError):
            pass


def novelty(phrase: str, state) -> Optional[float]:
    """Новизна фразы: средняя потеря её слов после живого контекста.

    None — опыта ещё нет. Большое число — модель такого не слышала
    (ценный пробел), малое — фраза предсказуема (уже усвоено).
    """
    try:
        return state.stream.surprise(phrase)
    except (OverflowError, ValueError):
        return None


def startup(state, skip=frozenset()) -> int:
    """Консолидация при старте: НОВЫЕ строки журнала -> шаги в бюджет секунд.

    Уже перечитанные строки (heard_lines) не повторяются: каждая строка
    журнала учит модель один раз при стартах. Бюжет кончился на хвосте —
    хвост ждёт следующего старта. Счёт усваивает оборот за один проход,
    поэтому бюджет не успевает кончиться. skip — слова-команды (их
    обороты не речь — вывод команды модель не учит).
    """
    budget = (TEST_BUDGET if os.environ.get("AGI_STREAM_TINY")
               else CONSOLIDATE_SECONDS)
    stream = state.stream
    lines = state.journal.lines()
    if len(lines) <= stream.heard_lines:
        return 0
    turns = turns_of(lines[stream.heard_lines:], skip)
    try:
        done, fed = stream.consolidate(turns, budget)
    except (FloatingPointError, OverflowError, ZeroDivisionError, ValueError):
        return 0
    if fed and fed == len(turns):
        stream.heard_lines = len(lines)
        stream.dirty = True
    return done


def background_resume(state) -> None:
    """Пауза диалога (человек печатает): поток учится в фоне."""
    state.stream.background.resume()


def background_pause(state) -> None:
    """Реплика получена: фоновая учёба остановлена, модель свободна."""
    state.stream.background.pause()


def farewell(state) -> None:
    """Прощание: фоновая учёба завершена, модель записывается на диск."""
    state.stream.background.stop()
    state.stream.flush()


def speak(words: List[str]) -> str:
    """Слова в текст: знак препинания прилипает к предыдущему слову."""
    out = ""
    for word in words:
        if out and not (len(word) == 1 and word in TIGHT):
            out += " "
        out += word
    return out


def reply(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Ответ предсказанием: (текст, причина, уверенность, вид) или None.

    Молчит без опыта, без уверенности в каждом слове, без конца реплики
    и при вырожденном повторе одного слова.
    """
    stream = state.stream
    if stream.steps < READY_STEPS or stream.tokens < READY_TOKENS:
        return None
    found = stream.forecast(stream.context(phrase))
    if found is None:
        return None
    ids, probs, ended = found
    if not ended or not ids or len(probs) > MAX_WORDS:
        return None
    if min(probs) < MIN_PROB or (len(ids) >= 3 and len(set(ids)) == 1):
        return None
    words = [stream.vocab.word_of(one) for one in ids]
    if any(word is None for word in words):
        return None
    sure = sum(probs) / len(probs)
    confidence = "скорее уверен" if sure >= SURE_PROB else "не уверен"
    return (speak(words),
            "{} (уверенность {:.0%}; выучено из опыта — не факт)".format(
                REASON, sure),
            confidence, KIND)


def recall_reply(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Ответ по памяти эпизодов: (текст, причина, уверенность, вид) или None.

    Вопрос согласовывается с услышанными предложениями (agi/stream/recall.py);
    молчит, когда память не находит согласия. Авария памяти не рвёт диалог.
    """
    stream = state.stream
    try:
        found = recall.ask(stream.episodes, phrase, stream.vocab, stream.matcher)
    except (MemoryError, OverflowError, ValueError):
        return None
    if found is None:
        return None
    text = found.text(stream.vocab)
    if not text:
        return None
    return text, found.reason(), found.confidence(), KIND_MEMORY
