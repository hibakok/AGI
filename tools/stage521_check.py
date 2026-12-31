# -*- coding: utf-8 -*-
"""Проверки этапа 521 — ПОЛИТИКА ГОЛОСА: кто отвечает, решает бандит на исходе оборота (сессия 303).

Что доказывает (секунды, профиль TINY):
1. БАНДИТ (agi/stream/bandit.py): сглаженная доля удач (без проб 0,5, одна неудача 0,33,
   не 0); бонус конечен и падает с числом проб; среднее — точная оценка пары или доля руки;
   файл <-> числа; чужой/чудесный файл — новый бандит; строка «статуса».
2. ПОЛИТИКА (agi/core/voicepolicy.py): негодный кандидат (незаконченный, вырожденный)
   не говорит; повтор ответа учителя не говорит; НЕЗНАКОМЫЙ ответ на фразе, где учитель не
   судим неудачей, не говорит (урок золота: счёт откатывается на чужой ответ — «14 + 6» ->
   «2 × 2 = 4»); когда учитель на этой фразе судим неудачей — ученик говорит (нечего
   терять), причина честно называет руку и неуверенность; судимый ответ звучит, когда
   оценка выше учителя; после ряда неудач рука ученика уступает учителю, судимому удачей;
   когда ученик удачливее — говорит он; чужой ответ с удачным хвостом не считается судимым
   (только точная оценка); числа рук пишутся и читаются; choose: Башня по правилу
   превосходства раньше политики.
3. ЖИВОЙ ПУТЬ (checklib.repl_turn, ОЗУ-состояние): рука по умолчанию — учитель; исход
   учителя входит в его руку; голос по политике показан оборотом, исход оборота входит
   в руку, которая говорила; строка «статуса» живая.
Отрицательные контроли: правила превосходства не тронуты (проверки 510/514/516).
Запуск: python3 tools/stage521_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("AGI_STREAM_TINY", "1")   # малая модель: проверка — секунды

from agi.core import streammind, voicepolicy  # noqa: E402
from agi.core.apprentice import words  # noqa: E402
from agi.core.streamtalk import (ARMS, ARM_OUTCOME, ARM_TEACHER, ARM_TOWER, BAD, StreamTalk,  # noqa: E402
                                 VOICE_FILE)
from agi.stream.bandit import Bandit  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402
from agi.stream import towermix  # noqa: E402

FAILED = []
ASK, NEXT, HIT = "что такое кит", "а где живёт кит", "кит это зверь"
CAND = (["кит", "это", "зверь"], [0.9, 0.45, 0.4], True)   # слова ниже пола 0,55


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
        self.apprentice = _Spoke()


class _Spoke:
    """Склад ученика: choose зовёт apprentice.tower_voice, а тот считает голос."""

    def spoke(self) -> None:
        """Голос ученика посчитан."""


def close(talk, arm: int, reply: str, reaction: str) -> None:
    """Оборот рукой arm: ответ показан, реакция человека закрывает его (повтор = «неудачен»)."""
    talk.arm = arm
    talk.shown(ASK, reply)
    talk.arrive(reaction)


def bandit_checks() -> None:
    """1. Бандит: числа оценки без Потока."""
    bandit = Bandit(ARMS)
    check("без проб: доля None, сглаженная 0,5, бонус конечен",
          bandit.rate(ARM_TOWER) is None and bandit.prior(ARM_TOWER) == 0.5 and bandit.bonus(ARM_TOWER) == 0.0)
    bandit.note(ARM_TEACHER, False)
    check("одна неудача — сглаженная доля 0,33, не 0 (одна проба не приговор)",
          abs(bandit.prior(ARM_TEACHER) - 1 / 3) < 1e-9 and bandit.rate(ARM_TEACHER) == 0.0)
    check("бонус: у пробованной руки меньше, чем у неиспытанной",
          bandit.bonus(ARM_TEACHER) < bandit.bonus(ARM_OUTCOME))
    for _ in range(30):
        bandit.note(ARM_OUTCOME, False)
    first = bandit.mean(ARM_OUTCOME, None) + bandit.bonus(ARM_OUTCOME)
    bandit.note(ARM_OUTCOME, False)
    check("неудачи понижают оценку руки (бонус редкости тает)",
          bandit.mean(ARM_OUTCOME, None) + bandit.bonus(ARM_OUTCOME) < first)
    check("среднее: точная оценка пары важнее доли руки",
          bandit.mean(ARM_OUTCOME, 0.9) == 0.9 and abs(bandit.mean(ARM_OUTCOME, None) - bandit.prior(ARM_OUTCOME)) < 1e-9)
    fresh = Bandit(ARMS)
    fresh.note(ARM_OUTCOME, True)
    fresh.note(ARM_TOWER, False)
    check("удачливая рука оценивается выше неудачливой при равном числе проб",
          fresh.mean(ARM_OUTCOME, None) + fresh.bonus(ARM_OUTCOME) > fresh.mean(ARM_TOWER, None) + fresh.bonus(ARM_TOWER))
    back = Bandit.from_json(bandit.to_json(), ARMS)
    check("файл <-> числа: попытки, удачи и итог сохраняются",
          (back.tries, back.wins, back.total) == (bandit.tries, bandit.wins, bandit.total))
    check("чужой состав рук — новый бандит", Bandit.from_json({"names": ["иное"]}, ARMS).total == 0)
    check("чудеса в файле (удач больше проб) — новый бандит",
          Bandit.from_json({"names": list(ARMS), "tries": [1, 0, 0], "wins": [2, 0, 0]}, ARMS).total == 0)
    check("строка «статуса» называет руку и её пробы", "учитель: проб 1" in bandit.line())


def policy_checks() -> None:
    """2. Политика голоса на Потоке TINY."""
    talk = StreamTalk(Stream(TINY))
    state = _State(talk)
    check("незаконченный кандидат не годен", not voicepolicy.ready((["кит", "это"], [0.9, 0.5], False)))
    check("вырожденный кандидат не годен", not voicepolicy.ready((["кит"] * 3, [0.9] * 3, True)))
    check("законченный простой кандидат годен", voicepolicy.ready(CAND))
    check("нет кандидатов — говорит учитель (None)", voicepolicy.speak(ASK, state, None, None, "не знаю") is None)
    check("повтор ответа учителя не говорит (учитель скажет сам)",
          voicepolicy.speak(ASK, state, None, (["кит", "это", "зверь"], [0.9] * 3, True), "Кит — это зверь.") is None)
    check("учитель ещё не судим: незнакомый ответ не говорит (ничьи — учителю)",
          voicepolicy.speak(ASK, state, None, CAND, "не знаю") is None and talk.arms.total == 0)
    talk.shown(ASK, "кит это рыба")
    talk.arrive(NEXT)
    check("учитель судим удачей: незнакомый ответ ученика на этой фразе не говорит (урок золота)",
          voicepolicy.speak(ASK, state, None, CAND, "кит это рыба") is None and talk.explored == 0)
    check("строка «статуса» без проб политикой",
          talk.lines()[-1].startswith("Политика голоса") and "проб политикой 0" in talk.lines()[-1])
    judged = StreamTalk(Stream(TINY))
    close(judged, ARM_TEACHER, HIT, NEXT)               # пара «кит это зверь» на этой фразе судима удачей
    voice = voicepolicy.speak(ASK, _State(judged), None, CAND, "не знаю")
    check("судимый ответ ученика звучит, когда оценка выше учителя (учитель здесь не судим)",
          voice is not None and words(voice[0]) == words(HIT) and "оценка пары 100%" in voice[1],
          voice[1] if voice else "None")
    lucky = StreamTalk(Stream(TINY))
    for _ in range(3):
        close(lucky, ARM_TEACHER, "не знаю", NEXT)
    for _ in range(2):
        close(lucky, ARM_OUTCOME, HIT, NEXT)
    check("когда ученик удачливее учителя — говорит он",
          voicepolicy.speak(ASK, _State(lucky), None, CAND, "не знаю") is not None, lucky.arms.line())
    check("чужой ответ с удачным хвостом не считается судимым (только точная оценка)",
          voicepolicy._value(lucky, ASK, "я вычислил 2") is None)
    failing = StreamTalk(Stream(TINY))
    for _ in range(40):
        close(failing, ARM_OUTCOME, HIT, ASK)
    close(failing, ARM_TEACHER, "кит это рыба", NEXT)
    check("рука с рядом неудач уступает учителю, судимому удачей",
          voicepolicy.speak(ASK, _State(failing), None, CAND, "кит это рыба") is None, failing.arms.line())
    check("строка «статуса»: доля голоса модели и её удачи против учителя",
          "голос модели 98% судимых оборотов" in failing.lines()[-1] and "против учителя 100%" in failing.lines()[-1],
          failing.lines()[-1])
    check("доля руки: без проб 0, после проб — часть итога",
          Bandit(ARMS).share(ARM_TOWER) == 0.0 and abs(failing.arms.share(ARM_OUTCOME) - 40 / 41) < 0.01)
    failing.stream.folder = Path(tempfile.mkdtemp())
    failing.store()
    saved = (failing.arms.tries, failing.arms.wins)
    failing.arms = Bandit(ARMS)
    check("числа рук живут между встречами (файл, чтение после записи)",
          failing.restore() and (failing.arms.tries, failing.arms.wins) == saved
          and (failing.stream.folder / VOICE_FILE).exists())
    losing = StreamTalk(Stream(TINY))
    close(losing, ARM_TEACHER, "не знаю", ASK)          # переспрос: «не знаю» не помогло
    voice = voicepolicy.speak(ASK, _State(losing), None, CAND, "не знаю")
    check("учитель на фразе судим неудачей — незнакомый ответ ученика говорит (нечего терять)",
          voice is not None and words(voice[0]) == words(HIT) and voice[2] == "не уверен" and "по исходу" in voice[1],
          voice[1] if voice else "None")
    check("проба политикой посчитана и рука оборота поставлена", losing.arm == ARM_OUTCOME and losing.explored == 1)
    sure = (["кит", "это", "зверь"], [0.9] * 4, True)
    check("choose: голос Башни по правилу превосходства раньше политики",
          voicepolicy.choose(ASK, _State(StreamTalk(Stream(TINY))), sure, None, "не знаю") is not None)
    check("choose: рука по умолчанию — учитель", talk.arm == ARM_TEACHER)


def live_checks() -> None:
    """3. Живой путь: оборот repl.turn (ОЗУ-состояние)."""
    from checklib import repl_turn
    from agi.core.state import AppState
    state = AppState(ram=True)
    talk = state.streamtalk
    repl_turn("привет", state)
    check("живой оборот: рука по умолчанию — учитель",
          talk.arm == ARM_TEACHER and talk.waiting is not None and talk.waiting[3] == ARM_TEACHER)
    repl_turn("привет", state)
    check("живой путь: повтор фразы судит учителя «неудачен» — вход в его руку",
          talk.arms.tries[ARM_TEACHER] == 1 and talk.arms.wins[ARM_TEACHER] == 0, talk.arms.line())
    teacher = talk.waiting[1] if talk.waiting else ""
    voice = voicepolicy.speak("привет", state, None, CAND, teacher)
    check("живой путь: на переспрошенной фразе (учитель судим неудачей) ученик готов говорить",
          voice is not None, voice[1] if voice else "None")
    check("живой путь: на новой фразе, где учитель не судим неудачей, незнакомый ответ не говорит",
          voicepolicy.speak(ASK, state, None, CAND, "не знаю") is None)
    real = voicepolicy.speak
    voicepolicy.speak = lambda phrase, st, tower, acting, teacher: (
        st.streamtalk.__setattr__("arm", ARM_TOWER), ("кит это зверь", "голос тестовый", "не уверен"))[1]
    try:
        repl_turn(ASK, state)   # новая реплика закрывает оборот «привет» удачей учителя
    finally:
        voicepolicy.speak = real
    check("живой путь: голос по политике показан, рука оборота — башня",
          talk.arm == ARM_TOWER and talk.waiting is not None and talk.waiting[3] == ARM_TOWER
          and talk.waiting[1] == "кит это зверь", str(talk.waiting))
    check("живой путь: удача учителя вошла в его руку (2 пробы, 1 удача)",
          talk.arms.tries[ARM_TEACHER] == 2 and talk.arms.wins[ARM_TEACHER] == 1, talk.arms.line())
    repl_turn(NEXT, state)
    check("живой путь: удача руки «башня» посчитана", talk.arms.wins[ARM_TOWER] == 1, talk.arms.line())
    check("живой путь: строка политики в «статусе»", any(line.startswith("Политика голоса") for line in talk.lines()))


def tower_checks() -> None:
    """4. Живой оборот — первым в круг учёбы Башни (очередь tlive, слот LIVE)."""
    from agi.stream.stream import turn_ids
    stream = Stream(TINY)
    ctx = stream.config.tower.ctx
    stream.text("кит это зверь и дышит лёгкими в океане всю жизнь")
    ids = turn_ids(stream.vocab, ASK, HIT)
    check("живой оборот встаёт в очередь Башни окнами",
          stream._tower_live(ids) >= 1 and len(stream.tlive) >= 1 and all(slot == towermix.LIVE for _, slot in stream.tlive))
    jobs, slots = stream._tower_jobs(4)
    check("очередь живого оборота подана первой в круге (работникам или одной нити)",
          slots and slots[0] and slots[0][0] == towermix.LIVE and not stream.tlive, str(slots))
    stream._tower_live(ids)
    steps, retention = stream.tower.t, stream.tretention
    stream._tower_sleep(1.0, 1.0)
    check("шаг по живому обороту сделан, мера свежести не тронута, резервуар не кормится",
          stream.tower.t == steps + 1 and stream.tretention == retention and not stream.tlive,
          "шагов {}, потеря сна {}".format(stream.tower.t, stream.tretention))
    empty = Stream(TINY)
    check("очередь ограничена: старшие окна уходят при переполнении",
          all(empty._tower_live(ids) >= 1 for _ in range(8)) and len(empty.tlive) <= towermix.LIVE_MAX,
          "в очереди {}".format(len(empty.tlive)))


def run_all() -> int:
    """Все проверки этапа; возврат — число провалов (0 — зелёный)."""
    del FAILED[:]
    began = time.monotonic()
    bandit_checks()
    policy_checks()
    live_checks()
    tower_checks()
    print("время: {:.1f} с".format(time.monotonic() - began))
    return len(FAILED)


if __name__ == "__main__":
    sys.exit(1 if run_all() else 0)
