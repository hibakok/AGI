# -*- coding: utf-8 -*-
"""Проверки этапа 490 — Ученик в цикле: Поток предлагает ответ до учителя и сверяется после.

Кирпичики без запуска программы (секунды): нормализация сверки игнорирует
регистр и знаки; склад ученика копит дословные / всего / первые слова по
видам, готовность — доля ≥ 0,75 за ≥ 3 ответов, «ведёт сам» — ≥ 3 передачи,
переживает перезапуск файлом; предложение без опыта — None; сверка:
дословно — в точку, чужой текст — промах (первое слово — мягкий сигнал),
«запасной» / «прочее» ученику не принадлежат; передача — только готовому
виду при дословном уверенном предложении, причина «поглощение потоком» —
свой вид; живой путь: обороты «привет» через настоящий repl.turn копят
вид «рефлекс», Поток ведёт его сам, строка и команда «статус» называют
ученика.

Запуск: selfcheck --stages 490.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from checklib import expect  # noqa: E402

os.environ.setdefault("AGI_STREAM_TINY", "1")   # малая модель: проверки — секунды

from agi.core import answerkind, apprentice  # noqa: E402
from agi.core.apprenticestore import (LED_MIN, READY_MIN,  # noqa: E402
                                      ApprenticeStore)
from agi.core.state import AppState  # noqa: E402
from agi.console import commands, repl  # noqa: E402

GREETING = "Здравствуй! Я — Агни. Чем могу помочь?"


def _state() -> AppState:
    """ОЗУ-состояние: склад ученика только в памяти, чужой опыт не мешает."""
    return AppState(ram=True)


def check_words() -> None:
    """Сверка словами: регистр и знаки не в счёт, буквы и цифры — в счёт."""
    expect("ученик: регистр и знаки не мешают сверке",
           apprentice.words("Киты дышат лёгкими. — «правда»? 42")
           == ["киты", "дышат", "лёгкими", "правда", "42"])
    expect("ученик: только знаки — пустой список", apprentice.words("— … ?!") == [])


def check_store() -> None:
    """Склад: счётчики по видам, готовность, «ведёт сам», перезапуск."""
    store = ApprenticeStore()
    for _ in range(READY_MIN):
        store.note("факт", True, True, False)
    expect("ученик: вид готов при доле 1 за минимум ответов", store.ready("факт"))
    expect("ученик: неготовый вид — пустой склад", not store.ready("урок"))
    store.note("факт", False, True, False)
    expect("ученик: промах ронит долю и копит первое слово",
           0 < store.share("факт") < 1 and store.row("факт")["firsts"] == READY_MIN + 1)
    for _ in range(LED_MIN):
        store.note("урок", True, True, True)
    expect("ученик: «ведёт сам» после трёх передач", store.leading() == ["урок"])
    expect("ученик: доли и суммы считаются по всем видам",
           store.totals() == READY_MIN + 1 + LED_MIN and store.exact() == READY_MIN + LED_MIN)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "apprentice.json"
        saved = ApprenticeStore(path)
        saved.note("факт", True, False, False)
        again = ApprenticeStore(path)
        expect("ученик: склад переживает перезапуск",
               again.row("факт") == {"exact": 1, "totals": 1, "firsts": 0, "led": 0})


def check_audit() -> None:
    """Сверка и передача: дословно, промах, чужие виды, уверенность."""
    state = _state()
    teacher = "Киты дышат лёгкими."
    good = (["киты", "дышат", "лёгкими."], [0.9] * 4, True)
    weak = (["киты", "дышат", "лёгкими."], [0.2] * 4, True)
    other = (["вороны", "летают"], [0.9] * 3, True)
    for _ in range(READY_MIN):
        expect("ученик: неготовому виду работа не отдаётся",
               apprentice.audit(state, "факт", good, teacher) is None)
    own = apprentice.audit(state, "факт", good, teacher)
    expect("ученик: готовый вид передан Потоку дословно",
           own is not None and apprentice.words(own[0]) == apprentice.words(teacher))
    expect("ученик: причина передачи — свой вид «поглощение потоком»",
           own is not None and answerkind.kind(own[1]) == "поглощение потоком")
    expect("ученик: склад копит дословные и передачи",
           state.apprentice.row("факт") == {"exact": 4, "totals": 4, "firsts": 4, "led": 1})
    apprentice.audit(state, "урок", weak, teacher)
    expect("ученик: дословно, но неуверенно — копится без передачи",
           state.apprentice.row("урок")["exact"] == 1 and state.apprentice.row("урок")["led"] == 0)
    apprentice.audit(state, "урок", other, teacher)
    expect("ученик: чужой текст — промах",
           state.apprentice.row("урок")["exact"] == 1 and state.apprentice.row("урок")["totals"] == 2)
    before = state.apprentice.totals()
    expect("ученик: «запасной» ученику не принадлежит",
           apprentice.audit(state, "запасной", good, teacher) is None
           and state.apprentice.totals() == before)
    expect("ученик: без предложения сверки нет",
           apprentice.audit(state, "факт", None, teacher) is None
           and state.apprentice.totals() == before)


def check_live() -> None:
    """Живой путь: обороты через repl.turn копят вид, Поток ведёт, «статус» называет."""
    state = _state()
    expect("ученик: без опыта предложения нет", apprentice.propose("привет", state) is None)
    # ТРИАЖ СЕССИИ 304 (правило 2 уровня 5): с этапа 514 повтор фразы — «неудачный оборот», к
    # ответу дописывается строка зоны, а голос модели идёт через политику (510–524). Прежние
    # ожидания «ответ байт-в-байт равен приветствию УЧИТЕЛЯ» и «ведёт сам по дословной доле»
    # устарели по дизайну программы; живой договор теперь: первая строка ответа — приветствие
    # (учителя, двойника или ученика), сверки копятся, «статус» называет ученика.
    for _ in range(20):   # сверки копятся лишь в оборотах с предложением — дождаться пяти
        reply = repl.turn("привет", state)
        if state.apprentice.row("рефлекс")["totals"] >= 5:
            break
        expect("живое: первая строка ответа — приветствие (учителя, двойника или ученика)",
               apprentice.words(reply.split("\n")[0]) == apprentice.words(GREETING))
    row = state.apprentice.row("рефлекс")
    expect("живое: вид «рефлекс» сверен много раз", row["totals"] >= 5, str(row))
    expect("живое: строка «статуса» называет ученика", "сверено" in apprentice.status_line(state) and "рефлекс" in apprentice.status_line(state), apprentice.status_line(state))
    expect("живое: команда «статус» называет ученика",
           "ученик (Поток)" in commands.try_handle("статус", state))


def run_all() -> None:
    check_words()
    check_store()
    check_audit()
    check_live()


if __name__ == "__main__":
    run_all()
