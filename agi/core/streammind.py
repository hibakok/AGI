# -*- coding: utf-8 -*-
"""Поток в мышлении: шов учёбы оборота, ответ предсказанием, старт и прощание.

Место единственного обучаемого субстрата в живом диалоге. Каждый оборот
слышится моделью целиком (реплика + ответ) — без команд и режимов.
Ветвь «по предсказанию» отвечает, только когда вся остальная система
молчит, опыт достаточен и модель уверена в каждом слове; ответ честно
назван предсказанием, а не знанием (слепая зона фразы живёт).

Кирпичики: learn_turn (оборот -> потеря), trunk_reply (фраза -> признание
услышанного или тема по памяти эпизодов), recall_reply (фраза -> ответ по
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

from . import grounding, seeker
from ..perception import envelope, pixels
from ..stream import recall, talkmem, trunk
from ..stream.stream import turns_of
from ..mind import voice as mind_voice  # этап 539: фоновый сон глубины в паузе диалога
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
KIND_TRUNK = "ствол"
TIGHT = frozenset(".,!?;:")   # знаки, прилипающие к предыдущему слову


def learn_turn(user_text: str, reply_text: str, state) -> None:
    """Шов учёбы: услышать оборот диалога (живой путь и проверки — одна точка).

    Численная авария модели не рвёт диалог: оборот просто не научит.
    """
    try:
        state.stream.turn(user_text, reply_text, ground=grounding.facts(user_text, state))   # этап 550
        mind = getattr(state, "mind", None)   # этап 553: тот же живой шаг — Башне ума, окном с фактами впереди
        if mind is not None:
            mind.practise(grounding.fact_text(user_text, state), reply_text)
    except (FloatingPointError, OverflowError, ZeroDivisionError, ValueError):
        pass


def reinforce(phrase: str, reply_text: str, state) -> bool:
    """Урок коры из ПОСЛЕДСТВИЯ (этап 562): голос коры показан, и оборот закрылся удачей
    (человек не переспросил и не поправил) — её собственный ответ шагается тем же живым
    шагом, каким учится ответ учителя (mind.practise: окно «факты, вопрос, ответ», один
    синхронный шаг, без повтора в кольце — анти-самоэхо живёт для всего прочего).
    Так кора учится на собственных удачах, а не только подражая учителю.
    Вход — фраза оборота, показанный ответ, состояние; выход — шагнут ли урок.
    Авария модели не рвёт диалог."""
    mind = getattr(state, "mind", None)
    if mind is None or not reply_text:
        return False
    try:
        return bool(mind.practise(grounding.fact_text(phrase, state), reply_text))
    except (FloatingPointError, OverflowError, ZeroDivisionError, ValueError):
        return False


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


def hear_picture(state, image) -> None:
    """Шов картинки (этап 518): сами пиксели — сетка яркостей словами — событием в поток и в память разговора.

    Сон учится на «пиксели -> описание» из истории; голос модели, отвечая на вопрос
    о картинке, видит само изображение (память разговора). Авария модели не рвёт
    просмотр: картинка просто не услышана.
    """
    words = pixels.words(image)
    try:
        ids = talkmem.picture_ids(state.stream.vocab, words)
        state.stream.picture(ids)
        state.stream.talk.add(ids)
        state.stream.talk.sensed += 1
    except (MemoryError, OverflowError, ValueError):
        pass


def hear_sound(state, levels) -> None:
    """Шов звука (этап 518): огибающая громкости словами — данные чувств в поток и в память разговора."""
    words = envelope.words(levels)
    try:
        ids = talkmem.picture_ids(state.stream.vocab, words)
        state.stream.picture(ids)
        state.stream.talk.add(ids)
        state.stream.talk.sensed += 1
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
    state.streamtalk.restore()   # этап 521: числа рук политики голоса прошлых встреч (журнал рук не знает)
    try:   # этап 514: исходы оборотов прошлых встреч — в Поток (один раз; отметка — в статистике Потока)
        state.streamtalk.replay(lines, skip)
    except (FloatingPointError, OverflowError, ZeroDivisionError, ValueError):
        pass
    try:   # этап 517: память разговора прошлой встречи — из уже услышанных строк, без повторной учёбы
        talkmem.restore(stream, lines, stream.heard_lines, skip)
    except (MemoryError, OverflowError, ValueError):
        pass
    if len(lines) <= stream.heard_lines:
        state.seeker.read_own(seeker.root(), (lambda text: mind_voice.material(text, state),))   # этап 487: новорождённая система читает себя
        return 0
    turns = turns_of(lines[stream.heard_lines:], skip)
    try:
        done, fed = stream.consolidate(turns, budget)
    except (FloatingPointError, OverflowError, ZeroDivisionError, ValueError):
        return 0
    if fed and fed == len(turns):
        stream.heard_lines = len(lines)
        stream.dirty = True
    state.seeker.read_own(seeker.root(), (lambda text: mind_voice.material(text, state),))
    return done


def background_resume(state) -> None:
    """Пауза диалога (человек печатает): поток учится в фоне; искатель опыта добывает."""
    state.stream.background.resume()
    state.seeker.start()
    mind_voice.deep_resume(state)   # этап 539: глубина нового ума учится в паузе диалога


def background_pause(state) -> None:
    """Реплика получена: фоновая учёба остановлена, модель свободна."""
    state.stream.background.pause()
    mind_voice.deep_pause(state)


def farewell(state) -> None:
    """Прощание: искатель остановлен, фоновая учёба завершена, модель записывается на диск;
    этап 521 — числа рук политики голоса тоже (streamtalk.store)."""
    state.seeker.stop()
    state.stream.background.stop()
    state.streamtalk.store()
    state.stream.talk_lines = len(state.journal.lines())   # этап 514: исходы живой встречи уже в Потоке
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


def trunk_reply(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Ответ ствола памяти: (текст, причина, уверенность, вид) или None.

    Этап 483: утверждение и тема слышатся ОБУЧАЕМОЙ памятью раньше
    рукописных слушателей (agi/stream/trunk.py). Формы, которые ствол
    уступает инструментам: вопрос без знака «?» (вопросное слово в любом
    месте — questionspot.question_at: «что такое москва», «сколько стоит
    кофе!» — без ответа такая фраза падает в запасной ответ и честно
    становится пробелом карты незнания), мнение глаголом («я люблю кофе»
    — opinionhear.verb_led), перемена мнения («передумал: …» —
    opinion.rethink), точная оценка последним словом («мёд вкусный» —
    EVAL_WORDS), просьба рассказать («расскажи про …» — LEAD), просьба
    повелительным глаголом (requestform), врождённый рефлекс («до
    свидания», «спасибо» — reflexes) и точная форма определения («x это
    y», «x — y» — stated.statement). Тема отвечает и в уступленных
    формах. Признанное услышанное знанием не отвечает
    (answerkind.heard_only): кандидат связей, записанный выслушиванием,
    остаётся жить, а пробелом карты незнания фраза не становится.
    Авария памяти не рвёт диалог.
    """
    from . import opinionhear, questionspot, requestform, stated, text   # швы ядра: формы, которые ствол уступает инструментам

    stream = state.stream
    asked = (text.asked(phrase)
             or questionspot.question_at(text.normalize(phrase).split()) is not None)
    words = opinionhear.normalize_lead(phrase).split()
    from . import opinion, reflexes   # швы ядра: перемена мнения и врождённые рефлексы — их дороги

    opinion_form = (opinionhear.verb_led(phrase) or opinion.rethink(phrase) is not None
                    or (bool(words) and words[-1] in opinionhear.EVAL_WORDS)
                    or (bool(text.normalize(phrase).split())
                        and text.normalize(phrase).split()[0] in opinionhear.LEAD))
    words_set = set(text.normalize(phrase).split())
    reflex_form = any(reflexes._matches(one, words_set) for one in reflexes.REFLEXES)
    tool_form = (asked or opinion_form or reflex_form
                 or requestform.request_head(phrase) or stated.statement(phrase) is not None)
    try:
        found = trunk.respond(stream.episodes, phrase, stream.vocab, stream.matcher,
                              allow_ack=not tool_form, question_word=stream.question_word,
                              innate=stream.link_words)
    except (MemoryError, OverflowError, ValueError):
        return None
    if found is None:
        return None
    text = found.text(stream.vocab)
    if not text:
        return None
    return text, found.reason(), found.confidence(), KIND_TRUNK


def recall_reply(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Ответ по памяти эпизодов: (текст, причина, уверенность, вид) или None.

    Вопрос ведёт ствол памяти (agi/stream/trunk.question): наследование по
    классу, тема, затем заполнение/подтверждение/поправка (recall.py);
    молчит, когда память не находит согласия. Авария памяти не рвёт диалог.
    """
    stream = state.stream
    try:
        found = trunk.question(stream.episodes, phrase, stream.vocab, stream.matcher,
                               stream.question_word, stream.link_words)
    except (MemoryError, OverflowError, ValueError):
        return None
    if found is None:
        return None
    text = found.text(stream.vocab)
    if not text:
        return None
    return text, found.reason(), found.confidence(), KIND_MEMORY
