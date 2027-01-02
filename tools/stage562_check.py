# -*- coding: utf-8 -*-
"""Проверки этапа 562 — КОРА ГОВОРИТ САМА: учитель — инструмент коры, голос коры судит исход
(agi/core/apprentice.py mind_propose, voicepolicy.py, streamtalk.py, streammind.py reinforce;
agi/console/repl.py turn).

Что доказывает (только ОЗУ; голос коры подменён, чтобы мерить ПРАВИЛА голоса, а не модель):
1. Заземление голоса: ответ учителя приходит в заземление парой «вопрос -> ответ советника»
   (демонстрация); без слов у учителя пары нет. Ответ мимо знания ядра — голос (этап 550
   запрещал согласием ядра); пустой ответ и эхо фразы — не голос.
2. Где учитель МОЛЧИТ — голос коры решает бандит без пола слов и без бюджета проб (круг
   «не говорит → нет исходов → не говорит» разомкнут там, где он был замкнут); где учитель
   ответил и не судим — прежняя осторожная проба этапа 524 (пол 0,35): неуверенный голос не звучит,
   уверенный — проба.
3. Подтверждение: голос коры совпал с ответом учителя — подмены нет, говорит учитель, счётчик
   подтверждений вырос. Отличился — решает бандит: у свежей руки «башня» бонус выше, голос
   коры показан, рука оборота — «башня».
4. Урок из последствия (streammind.reinforce): удачно закрытый оборот руки «башня» шагает
   собственный ответ коры живым шагом (mind.practise с фактами памяти); неудача и чужая
   рука ума не учат.
5. Живой оборот (AppState в ОЗУ, repl.turn): учитель не ответил, готовая кора ответила —
   показан голос коры; следующая реплика не повтор и не поправка — ответ коры стал его
   уроком (счётчик «статуса»).
Запуск: python3 tools/stage562_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["AGI_DATA"] = tempfile.mkdtemp(prefix="agi_stage562_")
os.environ["AGI_PRACTICE"] = "0"

import checklib  # noqa: E402
from agi.core import apprentice, brainvoice, streammind, voicepolicy  # noqa: E402
from agi.core.streamtalk import ARM_TEACHER, ARM_TOWER, GOOD, StreamTalk  # noqa: E402
from agi.mind.deep import AGENT_ROLE, FILE_ROLE, USER_ROLE  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402

FAILED = []
PASSED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    (PASSED if ok else FAILED).append(name)
    return ok


class Facts:
    """Память фактов проверки: items() — ключи фактов; версия меняется при добавлении."""

    def __init__(self, items) -> None:
        self._items = list(items)
        self.version = 1

    def items(self) -> list:
        return list(self._items)


def _state():
    """Состояние политики без AppState: настоящий StreamTalk без потока (его судья без исходов честно
    отвечает «не судима») после одного удачного оборота учителя — свежая рука «башня» получает бонус
    выше (первый оборот жизни всегда за учителем: ничья бонусов в его пользу)."""
    talk = StreamTalk(None)
    talk.arms.note(ARM_TEACHER, True)
    store = type("Store", (), {"spoke": lambda self: None})()
    return type("S", (), {"streamtalk": talk, "selfschool": None, "apprentice": store})()


def check_ground() -> None:
    """1: демонстрация учителя в заземлении; свобода голоса от знания ядра; структурные фильтры."""
    mind = Mind()
    state = type("State", (), {"memory": Facts([("ворона это птица", "птица")]), "mind": mind})()
    seen = []

    def speak(ground):
        seen.append(list(ground))
        return ["ворона", "это", "птица"], [0.9, 0.9, 0.9], True

    mind.deep.speak = speak
    apprentice.mind_propose("что такое ворона?", state, "ворона это птица")
    ground = seen[-1]
    check("ответ учителя приходит в заземление парой «вопрос -> ответ советника»",
          ground[-2:] == [(USER_ROLE, "что такое ворона?"), (AGENT_ROLE, "ворона это птица")], str(ground))
    check("перед демонстрацией — факты памяти по теме", ground[0] == (FILE_ROLE, "ворона это птица"), str(ground[:1]))
    apprentice.mind_propose("что такое ворона?", state, "")
    check("без слов у учителя демонстрации нет", all(mark != AGENT_ROLE for mark, _text in seen[-1]), str(seen[-1]))
    mind.deep.speak = lambda ground: (["ракета", "летит", "в космос"], [0.9, 0.9, 0.9], True)
    check("ответ мимо знания ядра о теме — голос: судит исход оборота, а не согласие ядра (этап 550 запрещал)",
          apprentice.mind_propose("что такое ворона?", state, "") == (["ракета", "летит", "в космос"], [0.9, 0.9, 0.9], True))
    mind.deep.speak = lambda ground: (["…"], [0.9], True)   # ни одного слова — только знак
    check("ответ без единого слова — не голос", apprentice.mind_propose("что такое ворона?", state, "") is None)
    mind.deep.speak = lambda ground: (["агни", "."], [0.9, 0.9], True)   # одно слово-имя: структурно это голос —
    check("ответ одним словом — голос: его качество судит реакция человека, а не согласие ядра (прежде запрещал related)",
          bool(apprentice.mind_propose("что такое ворона?", state, "")))
    mind.deep.speak = lambda ground: (["что", "такое", "ворона"], [0.9, 0.9, 0.9], True)
    check("эхо фразы человека — не голос", apprentice.mind_propose("что такое ворона?", state, "") is None)
    check("состояние без ума — голоса нет", apprentice.mind_propose("что такое ворона?", type("S", (), {})(), "x") is None)


def check_probe() -> None:
    """2: учитель молчит — бандит без пола и бюджета; учитель ответил и не судим — проба этапа 524 (пол 0,35)."""
    low = (["коты", "спят", "много"], [0.3, 0.06, 0.06], True)      # слова чуть выше шума, далеко ниже 0,35
    state = _state()
    got = voicepolicy.speak("что делают коты?", state, low, None, "Мне пока нечего ответить на это", None, teacher_silent=True)
    check("учитель молчит: неуверенный голос коры (слова p 0,06) показан по бандиту — без пола слов и бюджета",
          bool(got) and got[1].startswith(voicepolicy.REASON) and state.streamtalk.arm == ARM_TOWER, str(got))
    check("это решение бандита «терять нечего», а не проба этапа 524 (её бюджет не тратится)",
          bool(got) and "проба на новой фразе" not in got[1] and state.streamtalk.probes == 0, str(got))
    state2 = _state()
    got = voicepolicy.speak("что делают коты?", state2, low, None, "Коты спят по четырнадцать часов в сутки.", None)
    check("учитель ответил и не судим: неуверенный голос коры не звучит (пол пробы 0,35 — осторожность этапа 524 жива)",
          got is None and state2.streamtalk.explored == 0, str(got))
    sure = (["коты", "спят", "много"], [0.9, 0.9, 0.9], True)
    got = voicepolicy.speak("что делают коты?", state2, sure, None, "Коты спят по четырнадцать часов в сутки.", None)
    check("учитель ответил и не судим: уверенный голос коры — проба этапа 524 (пол 0,35 пройден)",
          bool(got) and "проба на новой фразе" in got[1], str(got))


def check_choose() -> None:
    """3: подтверждение учителя корой и проба отличившегося голоса бандитом."""
    state = _state()
    talk = state.streamtalk
    same = (["ворона", "это", "птица"], [0.9, 0.9, 0.9], True)
    got = voicepolicy.choose("что такое ворона?", state, same, None, "Ворона это птица", False, None)
    check("голос коры совпал с ответом учителя — говорит учитель, без подмены", got is None and talk.confirmed == 1,
          "подтверждений {}; голос {}".format(talk.confirmed, got))
    check("подтверждение не тратит пробу руки «башня»", talk.arms.tries[ARM_TOWER] == 0)
    other = (["ракета", "летит", "в космос"], [0.9, 0.9, 0.9], True)
    got = voicepolicy.choose("что такое ворона?", state, other, None, "Ворона это птица", False, None)
    check("отличившийся уверенный голос коры показан (правило превосходства)", bool(got) and "Ракета" in got[0], str(got))
    check("рука оборота — «башня»", talk.arm == ARM_TOWER)
    # Неуверенный, но выше пола: правило превосходства молчит — решает бандит (свежая рука с бонусом)
    state2 = _state()
    talk2 = state2.streamtalk
    low = (["коты", "спят", "много"], [0.3, 0.06, 0.06], True)
    got = voicepolicy.choose("что делают коты?", state2, low, None, "Мне пока нечего ответить на это", False, None,
                             teacher_silent=True)
    check("учитель молчит, голос коры неуверенный: правило превосходства молчит, говорит бандит (рука «башня»)",
          bool(got) and got[1].startswith(voicepolicy.REASON) and talk2.explored == 1 and talk2.arm == ARM_TOWER, str(got))
    check("причина честно называет политику и то, что голос выучен из опыта",
          bool(got) and "башня" in got[1] and "выучено из опыта" in got[1], str(got))


def check_reinforce() -> None:
    """4: урок коры из последствия — только удача руки «башня»."""
    calls = []
    mind = Mind()                                   # настоящий ум: у него есть эпизоды для заземления
    mind.practise = lambda facts, text: calls.append((facts, text)) or True
    state = type("S", (), {"mind": mind, "memory": Facts([("ворона это птица", "птица")])})()
    check("удачный голос коры шагается её живым уроком с фактами памяти",
          streammind.reinforce("что такое ворона?", "Ворона это птица", state)
          and calls == ([("ворона это птица", "Ворона это птица")]), str(calls))
    check("пустой ответ — не урок", not streammind.reinforce("что такое ворона?", "", state) and len(calls) == 1)
    bare = type("S", (), {"mind": None})()
    check("без ума урока нет", not streammind.reinforce("что такое ворона?", "x", bare))


def check_turn() -> None:
    """5: живой оборот — учитель молчал, кора ответила; следующая реплика закрыла оборот удачей — урок коры.
    Повтор фразы — голос коры неудачен, своим ответом ум не учится."""
    from agi.core.state import AppState
    state = AppState(ram=True)
    try:
        lessons = []
        on = {"voice": True}
        real_speak, real_practise = state.mind.deep.speak, state.mind.deep.practise
        state.mind.deep.engine()                      # Башня рождена
        state.mind.deep.steps = state.mind.deep.cfg.warmup + 1   # разгон пройден (готова говорить)
        state.mind.deep.speak = lambda ground: ((["ракета", "летит", "в космос"], [0.9, 0.9, 0.9], True)
                                                if on["voice"] else None)
        state.mind.deep.practise = lambda facts, text: lessons.append((facts, text)) or True
        reply = checklib.repl_turn("кто такой зуг?", state)   # ядро не знает зуга — «не знаю»
        first = reply.splitlines()[0] if reply else ""
        check("учитель не ответил — показан голос коры", "Ракета летит в космос" in first, first[:80])
        check("рука показанного оборота — «башня», оборот не «без ответа» (судит реакция человека)",
              state.streamtalk.waiting is not None and state.streamtalk.waiting[3] == ARM_TOWER
              and state.streamtalk.waiting[2] is False, str(state.streamtalk.waiting))
        check("показан голос коры — урок ума ещё не назначен (анти-самоэхо: не своё эхо)", not lessons, str(lessons))
        on["voice"] = False
        checklib.repl_turn("расскажи про это ещё", state)   # не повтор и не поправка — исход «удачен»; кора молчит
        check("удача голоса коры — её ответ стал её уроком (живой шаг; ответ учителя этого оборота — отдельный урок, как прежде)",
              lessons and lessons[0] == ([], "Ракета летит в космос"), str(lessons)[:160])
        check("счётчик «статуса»: уроков из последствия 1", state.streamtalk.reinforced == 1, str(state.streamtalk.reinforced))
        check("строка политики «статуса» называет подтверждения и уроки коры",
              "кора читает учителя как инструмент (этап 562)" in state.streamtalk.lines()[-1]
              and "подтверждений 0, удачных голосов коры стало её уроками 1" in state.streamtalk.lines()[-1],
              state.streamtalk.lines()[-1][-160:])
        on["voice"] = True
        checklib.repl_turn("кто такой зуг?", state)       # кора снова отвечает — оборот ждёт реакции
        checklib.repl_turn("кто такой зуг?", state)       # повтор — голос коры «неудачен»
        check("повтор фразы — голос коры неудачен, своим ответом ум не учится",
              sum(1 for _f, text in lessons if text.startswith("Ракета")) == 1, str(len(lessons)))
        state.mind.deep.speak, state.mind.deep.practise = real_speak, real_practise
    finally:
        shutil.rmtree(os.environ["AGI_DATA"], ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 562."""
    check_ground()
    check_probe()
    check_choose()
    check_reinforce()
    check_turn()
    print("stage562: проверок {}, провалов {}".format(len(PASSED) + len(FAILED), len(FAILED)))
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
