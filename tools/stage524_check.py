# -*- coding: utf-8 -*-
"""Проверки этапа 524 — ПРОБА НА СВЕЖЕЙ ФРАЗЕ: ограниченное исследование руки «башня» (сессия 304).

Что доказывает (секунды, профиль TINY):
1. КРУГ РАЗОРВАН: на фразе, где учитель ещё не судим, уверенный голос Башни звучит по политике
   (причина честно называет «проба на новой фразе»; рука оборота — «башня»; счётчик проб растёт).
2. УРОК ЗОЛОТА ЖИВ: незнакомый ответ СЧЁТА (рука «по исходу») на свежей фразе не говорит;
   неуверенный голос Башни (слово ниже пола 0,35) не говорит; тот же текст, что у учителя, не говорит.
3. БЮДЖЕТ: после EXPLORE_TRIES проб руки «башня» (учитель без проб) проба молчит; при сотне проб
   учителя проба молчит, когда проб Башни не меньше EXPLORE_SHARE·100.
4. ДОКАЗАТЕЛЬСТВА СИЛЬНЕЕ ПРОБЫ: учитель на этой фразе судим удачей — проба молчит; пара пробы
   судима исходом — дальше голос идёт по оценке пары (неудачная — молчит, удачная — говорит
   с причиной «оценка пары», а не «проба»).
5. ПЕРВЫЙ ОБОРОТ — УЧИТЕЛЯ (ничья бонусов двух неиспытанных рук); после первой судимой удачи
   учителя проба Башни возможна.
6. ЖИВОЙ ПУТЬ (checklib.repl_turn): уверенный голос Башни ниже правила превосходства показан
   по политике на свежей фразе, рука оборота — «башня», исход оборота входит в её руку.
Запуск: python3 tools/stage524_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("AGI_STREAM_TINY", "1")

from agi.core import apprentice, voicepolicy  # noqa: E402
from agi.core.streamtalk import ARM_OUTCOME, ARM_TEACHER, ARM_TOWER, GOOD, StreamTalk  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402

FAILED = []
ASK, NEXT = "что такое кит", "а где живёт кит"
SURE = (["кит", "это", "зверь"], [0.9, 0.45, 0.45], True)    # слова после первого >= 0,35 и < 0,55: политика, не правило превосходства
WEAK = (["кит", "это", "зверь"], [0.9, 0.2, 0.2], True)      # ниже пола пробы


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


class _State:
    """ОЗУ-кусок состояния: политике нужен только streamtalk."""

    def __init__(self, talk) -> None:
        self.streamtalk = talk


def fresh():
    """Свежий Поток и его контур действия;.teacher_wins(n) — n удачных оборотов учителя."""
    talk = StreamTalk(Stream(TINY))
    return _State(talk), talk


def teacher_win(talk, phrase: str = "привет") -> None:
    """Закрыть оборот учителя удачей: исход пишется в его руку."""
    talk.arm = ARM_TEACHER
    talk.shown(phrase, "здравствуй")
    talk.arrive(NEXT)


def probe_checks() -> None:
    """1–2. Круг разорван для Башни; урок золота жив для счёта и неуверенных."""
    state, talk = fresh()
    check("первый оборот — учителя: ничья бонусов неиспытанных рук",
          voicepolicy.speak(ASK, state, None, None, "не знаю", asked=SURE) is None, talk.arms.line())
    teacher_win(talk)
    voice = voicepolicy.speak(ASK, state, None, None, "не знаю", asked=SURE)
    check("свежая фраза: уверенный голос Башни звучит по политике — проба на новой фразе, рука «башня»",
          voice is not None and "проба на новой фразе" in voice[1] and "по исходу" in voice[1]
          and talk.arm == ARM_TOWER and talk.explored == 1 and talk.probes == 1 and talk.probe, voice[1] if voice else "None")
    talk.shown(ASK, "Кит это зверь")
    talk.arrive(NEXT)
    check("мера исследования: удача пробы посчитана и названа в строке политики",
          talk.probe_wins == 1 and not talk.probe and any("проб на новых фразах 1 (удачи 1)" in line for line in talk.lines()),
          " / ".join(talk.lines()))
    state, talk = fresh()
    teacher_win(talk)
    check("урок золота жив: незнакомый ответ СЧЁТА (рука «по исходу») на свежей фразе не говорит",
          voicepolicy.speak(ASK, state, None, SURE, "не знаю") is None and talk.explored == 0)
    check("неуверенный голос Башни (слово ниже пола 0,35) на свежей фразе не говорит",
          voicepolicy.speak(ASK, state, None, None, "не знаю", asked=WEAK) is None)
    check("голос Башни тем же текстом, что у учителя, не говорит",
          voicepolicy.speak(ASK, state, None, None, "Кит это зверь.", asked=SURE) is None)


def budget_checks() -> None:
    """3. Бюджет проб."""
    phrases = ["фраза номер %d" % i for i in range(40)]     # каждая проба — на своей свежей фразе
    for teacher_tries, rounds, name in ((1, voicepolicy.EXPLORE_TRIES + 3, "бюджет: у учителя одна проба — одна проба Башни (равные бонусы, ничья — учителю)"),
                                        (10, 20, "бюджет: у учителя десять проб — EXPLORE_TRIES + EXPLORE_SHARE·10 проб Башни"),
                                        (100, 40, "бюджет: у учителя сто проб — EXPLORE_TRIES + EXPLORE_SHARE·100 проб Башни, затем молчит")):
        state, talk = fresh()
        for _ in range(teacher_tries):
            teacher_win(talk)
        shots = 0
        for phrase in phrases[:rounds]:
            if voicepolicy.speak(phrase, state, None, None, "не знаю", asked=SURE) is not None:
                shots += 1
                talk.shown(phrase, "Кит это зверь")
                talk.arrive(NEXT)      # исход пробы входит в руку «башня»
        limit = min(teacher_tries, voicepolicy.EXPLORE_TRIES + int(voicepolicy.EXPLORE_SHARE * teacher_tries))
        check(name, shots == limit, "проб {} из {} (ожидалось {})".format(shots, rounds, limit))


def proof_checks() -> None:
    """4. Доказательства сильнее пробы."""
    state, talk = fresh()
    for _ in range(3):
        teacher_win(talk)
    talk.shown(ASK, "не знаю")
    talk.arrive(NEXT)          # учитель на ASK судим удачей
    check("учитель на этой фразе судим удачей — проба молчит",
          voicepolicy.speak(ASK, state, None, None, "не знаю", asked=SURE) is None)
    state, talk = fresh()
    teacher_win(talk)
    first = voicepolicy.speak(ASK, state, None, None, "не знаю", asked=SURE)
    talk.shown(ASK, "Кит это зверь")
    talk.arrive(ASK)           # человек переспросил: пара пробы судима «неудачен»
    again = voicepolicy.speak(ASK, state, None, None, "не знаю", asked=SURE)
    check("пара пробы судима неудачей — голос Башни молчит (оценка пары 0 ниже учителя), неудача пробы не в удачах",
          first is not None and again is None and talk.probe_wins == 0 and talk.probes == 1, again[1] if again else "None")
    state, talk = fresh()
    teacher_win(talk)
    voicepolicy.speak(ASK, state, None, None, "не знаю", asked=SURE)
    talk.shown(ASK, "Кит это зверь")
    talk.arrive(NEXT)          # после пробы не переспросили: пара судима удачей
    voice = voicepolicy.speak(ASK, state, None, None, "не знаю", asked=SURE)
    check("пара пробы судима удачей — голос идёт по оценке пары (не «проба»)",
          voice is not None and "оценка пары" in voice[1] and "проба" not in voice[1], voice[1] if voice else "None")


def live_checks() -> None:
    """6. Живой путь: проба показана оборотом реплики."""
    from checklib import repl_turn
    from agi.core.state import AppState
    state = AppState(ram=True)
    real = apprentice.tower_propose
    apprentice.tower_propose = lambda phrase, st: SURE
    try:
        repl_turn("привет", state)
        repl_turn("как дела", state)
    finally:
        apprentice.tower_propose = real
    talk = state.streamtalk
    check("живой путь: проба Башни показана на свежей фразе по политике, рука оборота — «башня»",
          talk.arm == ARM_TOWER and talk.waiting is not None and talk.waiting[1].lower().startswith("кит это зверь")
          and talk.explored == 1, str(talk.waiting))
    repl_turn("расскажи про китов", state)
    check("живой путь: исход оборота пробы вошёл в руку «башня»", talk.arms.tries[ARM_TOWER] == 1, talk.arms.line())


def run_all() -> int:
    """Все проверки этапа; возврат — число провалов (0 — зелёный)."""
    del FAILED[:]
    began = time.monotonic()
    probe_checks()
    budget_checks()
    proof_checks()
    live_checks()
    print("время: {:.1f} с".format(time.monotonic() - began))
    return len(FAILED)


if __name__ == "__main__":
    sys.exit(1 if run_all() else 0)
