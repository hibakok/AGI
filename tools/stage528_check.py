# -*- coding: utf-8 -*-
"""Проверки этапов 528–529 — ОПРОВЕРЖЕНИЕ уверенно неверной пробы и ВОПРОС САМОШКОЛЫ в политике голоса (сессия 305).

Что доказывает (секунды, профиль TINY, ОЗУ):
1. Уверенная неверная проба (порог пробы политики) -> пара «вопрос + неверный ответ» судима «неудачен» точно;
   исходы диалога (good/bad) не считаются; ответ учителя при этом — по-прежнему судим «удачен» лишь доказательством.
2. Неуверенная неверная проба — без записи (политика её и так не допустит); потолок REFUTE_MAX — записи нет.
3. ЗАЩИТА ПОЛИТИКИ: без опровержения уверенный неверный ответ модели допускается пробой на свежей фразе
   (отрицательный контроль: так и было до этапа); с опровержением — голос не даётся (оценка пары 0).
4. Доказательства судят пару и без всяких исходов диалога (good = bad = 0): заслон _value пропускает судимые пары.
Запуск: python3 tools/stage528_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("AGI_STREAM_TINY", "1")
os.environ.setdefault("AGI_NONET", "1")

from agi.core import apprentice, selfschool, voicepolicy  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from agi.core.streamtalk import ARM_TOWER  # noqa: E402
from checklib import repl_learn  # noqa: E402

FAILED = []
ASK, WRONG = "что такое киты?", "рыбы"


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def fresh(prob: float) -> AppState:
    """Состояние с фактом «киты это звери»; голос модели подменён уверенным (prob) неверным ответом."""
    state = AppState(ram=True)
    repl_learn("киты это звери", state)
    school = state.selfschool
    school.harvest = lambda state, budget=0.0: 0
    school.pick = lambda questions, want: [ASK]
    apprentice.tower_propose = lambda phrase, st, p=prob: ([WRONG], [p], True)
    state.stream.ttokens = apprentice.TOWER_LIFE
    return state


def refute_checks() -> None:
    """1–2. Запись опровержения и её отсутствия."""
    real = apprentice.tower_propose
    try:
        state = fresh(0.9)
        school, talk = state.selfschool, state.streamtalk
        good, bad = talk.good, talk.bad
        teacher = school.answer(ASK, state)
        school.step(state)
        check("уверенная неверная проба — пара «вопрос + неверный ответ» судима «неудачен» точно",
              school.refuted == 1 and talk.exact(ASK, WRONG) == (0.0, True), "{}, {}".format(school.refuted, talk.exact(ASK, WRONG)))
        check("опровержение — не исход диалога: good/bad не изменились, урок взят", talk.good == good and talk.bad == bad and school.lessons == 1)
        state = fresh(0.1)
        state.selfschool.step(state)          # самошкола именно этого состояния
        check("неуверенная неверная проба — записи нет (только урок)", state.selfschool.refuted == 0
              and state.streamtalk.exact(ASK, WRONG) == (None, False) and state.selfschool.lessons == 1,
              "опровергнуто {}, {}, уроков {}".format(state.selfschool.refuted, state.streamtalk.exact(ASK, WRONG), state.selfschool.lessons))
        state = fresh(0.9)
        state.selfschool.refuted = selfschool.REFUTE_MAX
        state.selfschool.step(state)
        check("потолок опровержений достигнут — записи нет", state.selfschool.refuted == selfschool.REFUTE_MAX)
    finally:
        apprentice.tower_propose = real


def policy_checks() -> None:
    """3–4. Защита политики и заслон без исходов диалога."""
    real = apprentice.tower_propose
    try:
        wrong = ([WRONG], [0.9], True)
        state = fresh(0.9)
        teacher = state.selfschool.answer(ASK, state)
        state.streamtalk.shown("привет", "здравствуй")
        state.streamtalk.arrive("как дела")
        voice = voicepolicy.speak(ASK, state, wrong, None, teacher)
        check("этап 529: на вопросе самошколы уверенный неверный ответ (отличный от учителя) — не голос и без опровержения",
              voice is None and state.selfschool.knows(ASK), str(voice)[:120] if voice else "None")
        sure = (["кит", "это", "зверь", "точно"], [0.9, 0.9, 0.9, 0.9], True)   # уверенный (правило превосходства) иной ответ
        check("этап 529: уверенный отличный от учителя голос не звучит и по правилу превосходства, когда учитель ответил",
              voicepolicy.choose(ASK, state, sure, None, teacher) is None)
        unknown = "что такое кварковый слизень?"
        voice = voicepolicy.speak(unknown, state, wrong, None, "Мне пока нечего ответить на это")
        check("проба жива там, где учителю нечего ответить: на неизвестном вопросе уверенный ответ модели допускается пробой",
              voice is not None and voicepolicy.same(voice[0], WRONG) and not state.selfschool.knows(unknown),
              str(voice)[:120] if voice else "None")
        state = fresh(0.9)
        state.selfschool.step(state)
        state.streamtalk.shown("привет", "здравствуй")
        state.streamtalk.arrive("как дела")
        voice = voicepolicy.speak(ASK, state, wrong, None, teacher)
        check("с опровержением уверенный неверный ответ — не голос модели (оценка пары 0)", voice is None,
              str(voice)[:120] if voice else "None")
        talk = state.streamtalk
        talk.good = talk.bad = 0
        check("доказательство судит пару и без исходов диалога", talk.exact(ASK, WRONG) == (0.0, True) and talk.arms.tries[ARM_TOWER] == 0)
    finally:
        apprentice.tower_propose = real


def run_all() -> int:
    """Все проверки этапа; -> число провалов."""
    refute_checks()
    policy_checks()
    print("итог: {} провалов".format(len(FAILED)))
    return len(FAILED)


if __name__ == "__main__":
    began = time.monotonic()
    failed = run_all()
    print("{:.1f} с".format(time.monotonic() - began))
    sys.exit(1 if failed else 0)
