# -*- coding: utf-8 -*-
"""Проверки этапа 526 — САМОШКОЛА: во сне модель тренируется отвечать, проба судится учителем, урок — синхронный шаг (сессия 305).

Что доказывает (секунды, профиль TINY, ОЗУ):
1. СВЕРКА (judge): дословное совпадение слов — зачёт; совпадение с ядром ответа (до скобки) — зачёт;
   другой текст — не зачёт; нет пробы / пустая — None.
2. ОТБОР (pick): вопросов мало — все; неспрошенные первыми; затем слабейшие; случайный путь — столько, сколько просили.
3. ЭТАЛОН (answer): ответ учителя на известный факт; неизвестный вопрос — None (урока нет); кэш не зовёт мышление дважды.
4. МОЛОДАЯ БАШНЯ: только уроки — шаг практики сделан (tpractice_steps растёт), мера диалога (tlive_steps) не тронута.
5. УЧЕБА БЕЗ ЧЕЛОВЕКА: зрелой (по счётчику жизни) крошечной Башне уроки самошколы дают дословный ответ своим голосом;
   ДОКАЗАТЕЛЬСТВО: пара судима «удачен» точно (запись исхода, один раз; рука бандита не тронута);
   ПОЛИТИКА: доказанный дословный ответ — голос модели (рука «башня»); без доказательств дословный ответ — не голос.
6. НЕЗНАКОЕ УЧИТЕЛЮ — НЕ УРОК; бюджет секунд; крючок сна зовёт и искатель, и самошколу; живой оборот не рвётся.
Запуск: python3 tools/stage526_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("AGI_STREAM_TINY", "1")
os.environ.setdefault("AGI_NONET", "1")

from agi.core import apprentice, mind, selfschool, voicepolicy  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from agi.core.streamtalk import ARM_TEACHER, ARM_TOWER  # noqa: E402
from agi.stream.transformer import Tower  # noqa: E402
from agi.stream.transformer.config import TowerConfig  # noqa: E402
from checklib import repl_learn, repl_turn  # noqa: E402

FAILED = []
ASK = "что такое киты?"


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def fresh() -> AppState:
    """Состояние в ОЗУ с одним фактом памяти («киты это звери»)."""
    state = AppState(ram=True)
    repl_learn("киты это звери", state)
    return state


def wider(state, d: int = 32, ctx: int = 64) -> None:
    """Тестовая Башня пошире: окно профиля TINY (16 токенов) не вмещает ответ учителя (15 токенов)
    — начало ответа не попадает в окно урока; живая Башня имеет окно 128."""
    cfg = TowerConfig(d=d, dff=d * 4, layers=2, heads=4, ctx=ctx, warmup=2, wscale=0.2)
    state.stream.config = state.stream.config._replace(tower=cfg)
    state.stream.tower = Tower(state.stream._tower_span(), cfg, state.stream._tower_priors())


def judge_checks() -> None:
    """1. Сверка пробы с ответом учителя."""
    full = (["киты", "это", "звери"], [0.9, 0.9, 0.9], True)
    check("сверка: дословно с ответом — зачёт", selfschool.SelfSchool.judge(full, "Киты — это звери.") is True)
    check("сверка: дословно с ядром ответа (до примечания) — зачёт",
          selfschool.SelfSchool.judge(full, "Киты — это звери. (по факту из памяти)") is True)
    check("сверка: другой текст — не зачёт", selfschool.SelfSchool.judge((["рыбы"], [0.9], True), "Киты — это звери.") is False)
    check("сверка: нет пробы — None", selfschool.SelfSchool.judge(None, "Киты — это звери.") is None)
    check("сверка: проба без слов — None", selfschool.SelfSchool.judge(([], [], True), "Киты — это звери.") is None)


def pick_checks() -> None:
    """2. Отбор вопросов по учебному прогрессу."""
    school = selfschool.SelfSchool()
    questions = ["в1", "в2", "в3", "в4"]
    check("отбор: вопросов не больше запроса — все", school.pick(questions, 4) == questions and school.pick(questions, 9) == questions)
    school.mastery = {"в1": [3, 3], "в2": [2, 0], "в3": [5, 4]}
    school.rng.random = lambda: 0.9          # не случайный путь
    got = school.pick(questions, 2)
    check("отбор: неспрошенный вопрос первым, затем слабейший (меньше доля зачётов)",
          got[0] == "в4" and got[1] == "в2", str(got))
    school.rng.random = lambda: 0.0          # случайный путь
    got = school.pick(questions, 3)
    check("отбор: случайный путь — столько разных вопросов, сколько просили", len(got) == 3 and len(set(got)) == 3, str(got))


def answer_checks() -> None:
    """3. Эталон учителя с кэшем."""
    state = fresh()
    school = selfschool.SelfSchool()
    asked = school.questions(state)
    check("вопросы: по определению памяти — «что такое киты?»", ASK in asked, str(asked))
    known = school.answer(ASK, state)
    check("эталон: на известный факт учитель отвечает", bool(known) and "звери" in known.lower(), str(known))
    calls = []
    real = mind.think_with_source

    def counted(question, state):
        calls.append(question)
        return real(question, state)

    mind.think_with_source = counted
    try:
        school.answer(ASK, state)
        school.answer(ASK, state)
    finally:
        mind.think_with_source = real
    check("эталон: кэш не зовёт мышление дважды", not calls, str(calls))
    check("эталон: неизвестный учителю вопрос — None (урока нет)", school.answer("что такое кварковый слизень?", state) is None)


def young_checks() -> None:
    """4. Молодая Башня: только уроки, шаг практики сделан, мера диалога не тронута."""
    state = fresh()
    school = state.selfschool
    state.stream.ttokens = 0
    live = state.stream.tlive_steps
    taught = school.step(state)
    check("молодая: уроки идут, проб модели нет", taught >= 1 and school.lessons == taught and school.asked == 0,
          "уроков {}, проб {}".format(school.lessons, school.asked))
    check("молодая: шаг практики Башни сделан синхронно, живые шаги диалога не считаются",
          state.stream.tpractice_steps >= 1 and state.stream.tlive_steps == live,
          "практики {}, живых {}".format(state.stream.tpractice_steps, state.stream.tlive_steps))
    check("молодая: школьная пара вошла в историю Потока", state.stream.tokens > 0)


def learning_checks() -> None:
    """5. Учеба без человека, доказательство и голос политики (с отрицательными контролями)."""
    state = fresh()
    wider(state)
    school = state.selfschool
    school.harvest = lambda state, budget=0.0: 0   # жатву судит этап 527; здесь — механизм самошколы
    state.stream.ttokens = apprentice.TOWER_LIFE          # Башня зрелая по счётчику жизни (голос есть)
    teacher = school.answer(ASK, state)
    words = apprentice.words(teacher)
    parrot = (words, [0.9] * len(words), True)              # дословный ответ учителя руками
    check("отрицательный контроль: без доказательств дословный ответ — не голос модели (учитель скажет сам)",
          voicepolicy.speak(ASK, state, parrot, None, teacher) is None)
    proposal = apprentice.tower_propose(ASK, state)
    check("отрицательный контроль: до уроков модель не отвечает дословно", school.judge(proposal, teacher) is not True,
          str(apprentice.words(apprentice.streammind.speak(proposal[0])) if proposal else None))
    good_before = state.streamtalk.good                      # доказательство — не исход диалога (этап 528)
    began = time.monotonic()
    rounds = 0
    while school.right < 3 and rounds < 600:        # устойчивое владение: три зачёта (не один lucky)
        school.step(state)
        rounds += 1
    spent = time.monotonic() - began
    proposal = apprentice.tower_propose(ASK, state)
    said = apprentice.words(apprentice.streammind.speak(proposal[0])) if proposal else None
    check("учеба: после уроков самошколы модель отвечает дословно своим голосом",
          school.right > 0 and school.judge(proposal, teacher) is True,
          "шагов {}, уроков {}, голос {} ({:.1f} с)".format(school.steps, school.lessons, said, spent))
    check("доказательство: пара «вопрос + ответ» судима «удачен» точно (запись исхода один раз)",
          state.streamtalk.exact(ASK, teacher) == (1.0, True) and school.proven == 1 and state.streamtalk.good == good_before,
          "{}, доказано {}".format(state.streamtalk.exact(ASK, teacher), school.proven))
    check("доказательство — не оборот с человеком: рука бандита не получила попыток",
          state.streamtalk.arms.tries[ARM_TOWER] == 0 and state.streamtalk.arms.tries[ARM_TEACHER] >= 0)
    state.streamtalk.shown("привет", "здравствуй")     # учитель уже говорил в диалоге — его рука имеет опыт (как в живой встрече)
    state.streamtalk.arrive("как дела")
    voice = voicepolicy.speak(ASK, state, proposal, None, teacher)
    check("политика: доказанный дословный ответ — голос модели (рука «башня»), в причине названо совпадение с учителем",
          voice is not None and voicepolicy.same(voice[0], teacher) and state.streamtalk.arm == ARM_TOWER
          and "как учитель" in voice[1], "руки {} / {}".format(state.streamtalk.arms.tries, state.streamtalk.arms.wins)
          + " " + (str(voice)[:160] if voice else "None"))
    state.streamtalk.shown(ASK, voice[0] if voice else "")   # оборот с голосом модели закрыт реакцией человека
    state.streamtalk.arrive("спасибо")
    check("политика: голос модели закрыт оборотом — рука «башня» получила попытку и удачу (опыт копится)",
          state.streamtalk.arms.tries[ARM_TOWER] == 1 and state.streamtalk.arms.wins[ARM_TOWER] == 1,
          "попытки {} / удачи {}".format(state.streamtalk.arms.tries, state.streamtalk.arms.wins))


def hook_checks() -> None:
    """6. Крючок сна, бюджет, чужой вопрос, живой оборот."""
    state = fresh()
    school = state.selfschool
    calls = []
    state.seeker.drain = lambda: calls.append(1)
    state._sleep_hook()
    check("крючок сна: искатель и самошкола вызваны оба", len(calls) == 1 and school.steps == 1)
    state.stream.ttokens = 0
    lessons = school.lessons
    school.step(state, budget=0.0)
    check("бюджет: при нулевом бюджете — не больше одного урока за шаг", school.lessons - lessons <= 1)
    unknown = school.lessons
    school.cache[ASK] = (None, school.steps)   # учитель «не знает» — урока быть не должно
    school.pick = lambda questions, want: [ASK]
    school.step(state)
    check("учитель не знает — урока нет", school.lessons == unknown)
    check("строка статуса", school.line().startswith("вопросов 0") and "уроков {}".format(school.lessons) in school.line(), school.line())
    try:
        reply = repl_turn(ASK, state)
        ok = isinstance(reply, str)
    except Exception as error:  # noqa: BLE001
        reply, ok = repr(error), False
    check("живой оборот после самошколы не рвётся", ok, str(reply)[:80])


def run_all() -> int:
    """Все проверки этапа; -> число провалов."""
    for part in (judge_checks, pick_checks, answer_checks, young_checks, learning_checks, hook_checks):
        part()
    print("итог: {} провалов".format(len(FAILED)))
    return len(FAILED)


if __name__ == "__main__":
    began = time.monotonic()
    failed = run_all()
    print("{:.1f} с".format(time.monotonic() - began))
    sys.exit(1 if failed else 0)
