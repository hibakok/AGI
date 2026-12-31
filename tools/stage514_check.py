# -*- coding: utf-8 -*-
"""Проверка этапа 514 — ПОТОК ДЕЙСТВУЕТ В ДИАЛОГЕ (agi/core/streamtalk.py):
реакция человека судит оборот, исход пишется в Поток, модель предлагает ответ при
условии «удачен» и оценкой перекрывает учителя, повторяющего неудачный ответ.

Быстрая (секунды, профиль TINY). Что доказывает:
0. БЕЗ ОПЫТА модель молчит и не судит; первая реплика ничего не закрывает.
1. ИСХОД — структурный факт: повтор фразы = «неудачен», новая реплика = «удачен».
2. УЧИТСЯ НА ИСХОДЕ: при условии «удачен» модель предлагает ответ БЕЗ переспроса.
3. ОЦЕНКА: ответ, после которого переспрашивали, ниже ответа, после которого нет.
4. ГОЛОС: модель перекрывает учителя, повторяющего неудачный ответ; тот же текст — не перекрывает.
5. ОТРИЦАТЕЛЬНЫЙ КОНТРОЛЬ: Поток, слышавший только неудачные обороты, хорошего
   предложения не даёт (оценка любого ниже 0,3 или пуста) — знание хорошего ответа
   рождается из исхода. Этап 516: оценка ответа может приходить из другой фразы.
6. ЖУРНАЛ: исходы оборотов прошлых встреч повторяются в Поток один раз; поправка судит «неудачен».
7. ЖИВОЙ ПУТЬ: обороты repl.turn закрываются реакцией (checklib.repl_turn, ОЗУ-состояние).
Запуск: python3 tools/stage514_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("AGI_STREAM_TINY", "1")   # малая модель: проверка — секунды

from agi.core import apprentice, streammind  # noqa: E402
from agi.core.apprentice import words  # noqa: E402
from agi.core.streamtalk import BAD, GOOD, REASON, StreamTalk  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream.tokens import EVENT_ID  # noqa: E402

FAILED = []
ASK, NEXT = "что такое кит", "а где живёт кит"      # фраза и новая реплика после неё
MISS, HIT = "не знаю", "кит это зверь"              # ответ с переспросом и ответ без переспроса


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def said(talk: StreamTalk, phrase: str):
    """Предложение модели текстом и наименьшая вероятность слова (или None)."""
    found = talk.propose(phrase)
    if found is None or not found[0]:
        return None, None
    return streammind.speak(found[0]), (min(found[1][1:] or found[1]) if found[1] else 0.0)


def run_all() -> int:
    """Все проверки этапа; возврат — число провалов (0 — зелёный)."""
    del FAILED[:]
    began = time.monotonic()
    stream = Stream(TINY)
    talk = StreamTalk(stream)

    # 0. Без опыта
    check("без опыта модель молчит", talk.propose(ASK) is None)
    check("без опыта модель не судит", talk.value(ASK, HIT) is None)
    check("первая реплика ничего не закрывает", talk.arrive(ASK) is None)
    check("пока нет судимых оборотов — строк «статуса» нет", talk.lines() == [])

    # 1. Исход — факт повтора или новизны
    talk.shown(ASK, MISS)
    check("повтор фразы судит прошлый оборот: «неудачен»", talk.arrive("Что такое кит?") == BAD)
    talk.shown(ASK, HIT)
    check("новая реплика судит прошлый оборот: «удачен»", talk.arrive(NEXT) == GOOD)
    check("пустой ответ не ждёт реакции", (talk.shown(NEXT, "— …"), talk.waiting is None)[1])
    check("запись дошла до Потока каналом событий", stream.history.count(EVENT_ID) >= 2,
          "событий в истории: {}".format(stream.history.count(EVENT_ID)))

    # 2. Учится на исходе
    text, floor = said(talk, ASK)
    check("учится на исходе: при условии «удачен» предлагает ответ без переспроса",
          text is not None and text.split() == HIT.split(), "предложение: {}".format(text))

    # 3. Оценка пары
    low, high = talk.value(ASK, MISS), talk.value(ASK, HIT)
    check("оценка: ответ с переспросом ниже 0,3", low is not None and low < 0.3, "{:.2f}".format(low))
    check("оценка: ответ без переспроса выше 0,7", high is not None and high > 0.7, "{:.2f}".format(high))

    # 4. Голос по исходу
    voice = talk.voice(ASK, talk.propose(ASK), MISS)
    check("голос: модель перекрывает учителя, повторяющего неудачный ответ",
          voice is not None and words(voice[0]) == words(HIT) and REASON in voice[1],
          "причина: {}".format(voice[1] if voice else None))
    check("голос: тот же текст — звучит учитель", talk.voice(ASK, talk.propose(ASK), HIT) is None)
    check("числа «статуса» честны: прозвучало 1, предложено >= прозвучало, строк две (оборот и политика голоса)",
          talk.spoke == 1 and talk.offered >= talk.spoke and len(talk.lines()) == 2   # этап 521: вторая строка — политика
          and talk.lines()[1].startswith("Политика голоса"), talk.lines()[0])
    unsure = talk.voice(ASK, (["кит", "это"], [0.9, 0.2], True), MISS)   # этап 516: звучать может лишь уверенная альтернатива
    check("голос: неуверенный текст сам не звучит", unsure is None or words(unsure[0]) != words("кит это"))

    # 5. Контроль: только неудачные обороты (две фразы — «ответ» после ключа неоднозначен)
    control = StreamTalk(Stream(TINY))
    for phrase, miss in ((ASK, MISS), (NEXT, "не умею")):
        control.shown(phrase, miss)
        control.arrive(phrase)
    text, floor = said(control, ASK)
    checked = None if text is None else control.value(ASK, text)   # этап 516: судья обобщает — «не умею» низко и в другой фразе
    check("контроль: Поток только неудачных оборотов не находит хорошего ответа — оценка предложения ниже 0,3 или пуста",
          checked is None or checked < 0.3,
          "предложение: {}, оценка: {}".format(text, checked))
    check("контроль: там же голос модели не звучит", control.voice(ASK, control.propose(ASK), MISS) is None)

    # 6. Повтор исходов прошлых встреч из журнала — один раз
    book = StreamTalk(Stream(TINY))
    lines = ["[1] П: привет", "[1] А: здравствуй", "[1] П: привет", "[1] А: здравствуй",
             "[1] П: статус", "[1] А: итог", "[1] П: как дела", "[1] А: хорошо"]
    closed = book.replay(lines, frozenset(("статус",)))
    check("журнал: повтор закрывает все обороты, кроме последнего (команда — не реплика)",
          closed == 2 and book.bad == 1 and book.good == 1, "закрыто {}".format(closed))
    check("журнал: повторный запуск ничего не удваивает",
          book.replay(lines, frozenset(("статус",))) == 0 and book.bad == 1 and book.good == 1)
    check("без ответа: оборот «не знаю» судится «неудачен» даже при новой реплике",
          (book.shown("что такое кит", "не знаю", unanswered=True), book.arrive("расскажи про китов")) == (None, BAD))
    check("журнал: поправка человека судит оборот «неудачен»",
          (book.shown("кит это рыба", "да"), book.arrive("нет, кит это зверь", corrected=True)) == (None, BAD))

    # 7. Живой путь
    from checklib import repl_turn
    from agi.core.state import AppState
    state = AppState(ram=True)
    repl_turn("привет", state)
    check("живой оборот: показанный ответ ждёт реакции", state.streamtalk.waiting is not None)
    repl_turn("привет", state)
    check("живой путь: повтор фразы судит оборот «неудачен»", state.streamtalk.bad == 1)
    probe = (["кит", "это", "зверь"], [0.9, 0.45, 0.4], True)   # слова ниже обычного пола 0,55
    check("исследование на провале: обычный голос Башни молчит, на переспросе — пробует иначе",
          apprentice.tower_voice(state, probe) is None and apprentice.tower_voice(state, probe, explore=True) is not None
          and "пробую иначе" in apprentice.tower_voice(state, probe, explore=True)[1])
    check("живой путь: переспрошенная фраза становится слепой зоной",
          state.streamtalk.reasked and state.gaps.count() >= 1, "зон: {}".format(state.gaps.count()))
    repl_turn("как дела", state)
    check("живой путь: новая реплика судит оборот «удачен»", state.streamtalk.good == 1,
          state.streamtalk.lines()[0] if state.streamtalk.lines() else "")
    print("время: {:.1f} с".format(time.monotonic() - began))
    return len(FAILED)


if __name__ == "__main__":
    sys.exit(1 if run_all() else 0)
