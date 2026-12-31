# -*- coding: utf-8 -*-
"""Проверки этапа 527 — ЖАТВА ВОПРОСОВ ИЗ УСЛЫШАННОГО: пул вопросов самошколы растёт с опытом (сессия 305).

Что доказывает (секунды, профиль TINY, ОЗУ):
1. Услышанное утверждение («пчёлы делают мёд») -> вопросы «вопросное слово + предложение без одного
   значимого слова»; в пуле — вопросы, на которые отвечает учитель, и ответ учителя — по теме предложения.
2. Отрицательные контроли: бессмысленное предложение не даёт вопросов; вопрос человека не разбирается;
   повторная жатва тех же предложений ничего не добавляет; при нулевом бюджете — ничего.
3. Пул кормит самошколу: после жатвы step() даёт уроки по вопросам из услышанного (mastery содержит их).
4. Строка «статуса» называет число вопросов из услышанного.
Запуск: python3 tools/stage527_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("AGI_STREAM_TINY", "1")
os.environ.setdefault("AGI_NONET", "1")

from agi.core import apprentice, roleparse, selfschool  # noqa: E402
from agi.stream.transformer import Tower  # noqa: E402
from agi.stream.transformer.config import TowerConfig  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from checklib import repl_learn  # noqa: E402

FAILED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def fresh(*phrases: str) -> AppState:
    """Состояние в ОЗУ, где услышаны фразы; смесь Потока уже шагала (у модели есть правдоподобие)."""
    state = AppState(ram=True)
    for phrase in phrases:
        repl_learn(phrase, state)
    for _ in range(3):
        state.stream.replay_step()
    return state


def harvest_checks() -> None:
    """1–2. Жатва и её отрицательные контроли."""
    state = fresh("пчёлы делают мёд")
    school = state.selfschool
    began = time.monotonic()
    added = school.harvest(state, budget=30.0)
    spent = time.monotonic() - began
    specific = {question: school.answer(question, state) for question in school.pool}
    check("жатва: из услышанного «пчёлы делают мёд» родились вопросы, на которые учитель отвечает по теме",
          added > 0 and specific, "{} вопросов за {:.2f} с; ответы: {}".format(added, spent, specific))
    check("жатва: каждый вопрос — вопросное слово + предложение без одного слова",
          all(question.endswith("?") and (question.split()[0] in roleparse.QUESTION_WORDS
              or question.split()[-1][:-1] in roleparse.QUESTION_WORDS)
              and sum(word in question for word in ("пчёлы", "делают", "мёд")) == 2
              and selfschool.SelfSchool.missing(school.answer(question, state),
                                                [w for w in ("пчёлы", "делают", "мёд") if w not in question][0])
              for question in school.pool), str(school.pool))
    again = school.harvest(state, budget=30.0)
    check("жатва: повторно те же предложений ничего не добавляет", again == 0 and school.harvested == 1)
    state = fresh("да")
    added = state.selfschool.harvest(state, budget=30.0)
    check("отрицательный контроль: предложение из одного слова вопросов не даёт", added == 0 and not state.selfschool.pool, str(state.selfschool.pool))
    state = fresh("пчёлы делают мёд")
    state.stream.episodes.items = lambda: []
    added = state.selfschool.harvest(state, budget=30.0)
    check("отрицательный контроль: нечего было слышать — жатва пуста", added == 0 and state.selfschool.harvested == 0)
    state = fresh("что делают пчёлы?")
    added = state.selfschool.harvest(state, budget=30.0)
    check("отрицательный контроль: вопрос человека не разбирается жатвой", added == 0 and not state.selfschool.pool, str(state.selfschool.pool))
    state = fresh("пчёлы делают мёд")
    added = state.selfschool.harvest(state, budget=0.0)
    check("отрицательный контроль: нулевой бюджет — ни одного разобранного предложения", added == 0 and state.selfschool.harvested == 0)


def feed_checks() -> None:
    """3–4. Пул кормит самошколу; строка статуса."""
    state = fresh("пчёлы делают мёд", "киты это звери")
    school = state.selfschool
    school.harvest(state, budget=30.0)
    lessons = school.lessons
    cfg = TowerConfig(d=32, dff=128, layers=2, heads=4, ctx=64, warmup=2, wscale=0.2)   # окно TINY (16) не вмещает урок
    state.stream.config = state.stream.config._replace(tower=cfg)
    state.stream.tower = Tower(state.stream._tower_span(), cfg, state.stream._tower_priors())
    state.stream.ttokens = apprentice.TOWER_LIFE
    taught = []
    real = state.stream.practice
    state.stream.practice = lambda question, answer: (taught.append(question), real(question, answer))[1]
    for _ in range(6):
        school.step(state)
    check("пул кормит самошколу: уроки идут по вопросам из услышанного",
          school.lessons > lessons and any("пчёлы" in question or "мёд" in question for question in taught), str(taught[:6]))
    check("строка статуса называет вопросы из услышанного", "из услышанного {}".format(len(school.pool)) in school.line(), school.line())


def run_all() -> int:
    """Все проверки этапа; -> число провалов."""
    harvest_checks()
    feed_checks()
    print("итог: {} провалов".format(len(FAILED)))
    return len(FAILED)


if __name__ == "__main__":
    began = time.monotonic()
    failed = run_all()
    print("{:.1f} с".format(time.monotonic() - began))
    sys.exit(1 if failed else 0)
