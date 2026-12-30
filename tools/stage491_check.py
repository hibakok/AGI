# -*- coding: utf-8 -*-
"""Проверки этапа 491 — Ночная школа: программа сама спрашивает, ученик слышит пары до живого вопроса.

Кирпичики в ОЗУ (секунды): самовопросы — только по определениям памяти
(«что такое X?»), не по услышанным эпизодам; урок пишет пары в Поток
(токены и шаги растут), НЕ трогает эпизоды и счётчик фраз; «не знаю»
уроком не считается; потолок пар работает; копируемость слов («что»
гаснет, предмет растёт) и вентиль «когда копировать» учатся; склад
школы переживает перезапуск; честный замер: до урока ученик не
воспроизводит ответ учителя на первый вопрос, после урока — предложения
завершаются (есть конец) и дословные появляются.

Запуск: selfcheck --stages 491.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from checklib import expect  # noqa: E402

os.environ.setdefault("AGI_STREAM_TINY", "1")

from agi.core import apprentice, mind, school  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from agi.console import repl  # noqa: E402
from agi.stream.stream import Stream  # noqa: E402

FACTS = ["киты это звери", "ворона это птица", "москва — столица россии",
         "тигр это кошка", "окунь это рыба", "берёза это дерево",
         "мёд это еда", "волк это зверь", "дуб это дерево", "сова это птица",
         "лиса это зверь", "сом это рыба"]


def _taught() -> AppState:
    """ОЗУ-состояние с двенадцатью услышанными определениями и одним эпизодом."""
    state = AppState(ram=True)
    for fact in FACTS + ["пчёлы делают мёд"]:
        repl.turn(fact, state)
    return state


def _exact(state, question: str) -> bool:
    """Дословно ли предложение ученика повторяет ответ учителя на вопрос."""
    teacher, _reason, _confidence = mind.think_with_source(question, state)
    proposal = apprentice.propose(question, state)
    if proposal is None:
        return False
    return apprentice.words(" ".join(proposal[0])) == apprentice.words(teacher)


def check_questions() -> None:
    """Самовопросы — по определениям памяти, не по эпизодам."""
    state = _taught()
    asked = school.questions(state)
    expect("школа: вопросы — по каждому определению памяти (12)", len(asked) == 12, str(asked))
    expect("школа: форма вопроса — «что такое X?»", asked[0].startswith("что такое ") and asked[0].endswith("?"))
    expect("школа: услышанный эпизод — не вопрос", not any("пчёлы" in one for one in asked))


def check_quiet() -> None:
    """Урок пишет пары только в Поток: эпизоды и счётчик фраз не тронуты."""
    state = _taught()
    episodes = len(state.stream.episodes)
    phrases = state.counters.value("фразы")
    tokens, steps = state.stream.tokens, state.stream.steps
    done = school.lesson(state)
    expect("школа: вошло столько пар, сколько определений", done == 12, str(done))
    expect("школа: пары услышаны Потоком (токены и шаги растут)",
           state.stream.tokens > tokens and state.stream.steps > steps)
    expect("школа: эпизодическая память урока не видит", len(state.stream.episodes) == episodes)
    expect("школа: счётчик живых фраз не тронут", state.counters.value("фразы") == phrases)
    expect("школа: потолок пар работает", school.lesson(state, pairs=3) <= 3)


def check_unknown() -> None:
    """Ответ учителя «не знаю» уроком не считается."""
    state = AppState(ram=True)
    expect("школа: без знаний — нет вопросов", school.questions(state) == [])
    expect("школа: без вопросов урок пуст", school.lesson(state) == 0)


def check_copy() -> None:
    """Копируемость и вентиль учатся на парах; склад переживает перезапуск."""
    state = _taught()
    expect("школа: до урока взгляд повтора выключен", state.stream.cshare == 0.0)
    school.lesson(state)
    stream = state.stream
    word = stream.vocab.word_of
    copyable = {word(one): value for one, value in stream.copyable.items()}
    expect("школа: доля повтора выучена", stream.cshare > 0.5, str(stream.cshare))
    expect("школа: вопросные слова гаснут, предмет растёт",
           copyable.get("что", 1.0) < 0.2 and copyable.get("киты", 0.0) > 0.5, str(copyable))
    expect("школа: вентиль «когда копировать» выучен", len(stream.copygate) >= 2)
    with tempfile.TemporaryDirectory() as folder:
        stream.folder = Path(folder)
        stream.save()
        again = Stream(stream.config, Path(folder))
        expect("школа: доля, копируемость и вентиль переживают перезапуск",
               again.cshare == stream.cshare and again.copyable == stream.copyable
               and again.copygate == stream.copygate)


def check_measure() -> None:
    """Честный замер: до урока — ни одного дословного, после — завершённые предложения и дословные."""
    state = _taught()
    asked = school.questions(state)
    before = sum(_exact(state, one) for one in asked)
    expect("школа: до урока первый вопрос ученик не повторяет", before == 0, str(before))
    school.lesson(state)
    after = sum(_exact(state, one) for one in asked)
    ended = 0
    for one in asked:
        proposal = apprentice.propose(one, state)
        ended += int(proposal is not None and proposal[2])
    expect("школа: после урока предложения ученика завершаются (есть конец) не реже 10 из 12",
           ended >= 10, str(ended))
    expect("школа: после урока появились дословные ответы на ПЕРВЫЙ вопрос",
           after >= 1 and after > before, "до {} / после {}".format(before, after))


def run_all() -> None:
    check_questions()
    check_quiet()
    check_unknown()
    check_copy()
    check_measure()


if __name__ == "__main__":
    run_all()
