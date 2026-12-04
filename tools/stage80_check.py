# -*- coding: utf-8 -*-
"""Проверки этапа 80 (изъятие команд обучения из подсказок — шаг 1).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage79_check.py. Способность этапа (уровень 7 «Глобальных
планов», продолжение ступени R5 — конец командного обучения): подсказки
больше не зовут команды «научи»/«запомни» — только путь потока
(«просто скажите мне …», R5: знание из самого разговора). Команды
остаются псевдонимами удобства (до конца изъятия), но подсказки о них
молчат — признак конца шага: НИ ОДНОЙ обучающей команды в подсказках.

Проверяются: все места показа подсказок (подсказка после безответных
фраз, точная по повтору, горячая зона баннера, карта зон «как закрыть»,
ответ по знакомым словам, гипотеза кандидата, собственный вывод,
наследование, вывод из 2 фактов) — ни одной команды, путь потока
зазван; ПОДСКАЗКИ РАБОТАЮТ: гипотеза подтверждается сказанным «X это Y»
(вывод становится фактом), слепая зона закрывается сказанным
определением — без единой команды; и сквозной живой запуск.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from checklib import expect, repl_learn


def _city_memory(state):
    """Память примера: города со схожими значениями и список городов."""
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    state.memory.set_fact("города", "москва париж берлин")
    return state


def _has_teaching_command(hint: str) -> bool:
    """Есть ли в тексте обучающая команда (кирпичик честности этапа 80).

    «чему научиться» — карта пробелов, навигация, не команда обучения:
    она разрешена. Запрещены «запомни», «научите» и «научи» как
    обращение («научи фраза = ответ») — карта вырезается, остальное
    проверяется.
    """
    lowered = hint.lower().replace("чему научиться", "")
    return ("запомни" in lowered or "научите" in lowered
            or "научи" in lowered)


def check_no_commands_in_hints() -> None:
    """Признак конца шага: ни одной обучающей команды в подсказках.

    Все места показа подсказок обходятся одним списком — новое место
    добавляется строкой (прецедент — реестр команд): забыть проверить
    новое место нельзя, список виден весь.
    """
    from agi.console import learn, repl
    from agi.core import analogy, review, triples, wordfacts
    from agi.core.state import AppState

    state = AppState(ram=True)
    _city_memory(state)
    state.gaps.note("сколько стоит кофе")
    state.gaps.note("сколько стоит кофе")
    for _ in range(3):
        state.counters.bump("без ответа")
    candidate_state = AppState(ram=True)
    _city_memory(candidate_state)
    inherit_state = AppState(ram=True)
    inherit_state.memory.set_fact("города", "москва париж берлин")
    triples.set_triple(inherit_state.memory, "москва", "город")
    triples.set_triple(inherit_state.memory, "париж", "город")
    derive_memory = AppState(ram=True).memory
    derive_memory.set_fact("москва", "столица россии")
    derive_memory.set_fact("столица россии", "город")
    words_state = AppState(ram=True)
    words_state.memory.set_fact("планета", "небесное тело")
    hinted = [
        ("подсказка безответных фраз", repl.learn_hint(state)),
        ("точная подсказка повтора", learn.repeated_hint(
            state, "сколько стоит кофе", 2)),
        ("горячая зона баннера", learn.hot_zone_line(state)),
        ("кандидат-факт", review.candidate_text(
            analogy.candidate(candidate_state.memory))),
        ("собственный вывод", review.commit_text(("берлин", "столица", 3))),
        ("наследование", triples.inherit_reply(
            inherit_state.memory, "берлин")[0]),
        ("вывод из 2 фактов", triples.derive_reply(
            derive_memory, "москва это город")[0]),
        ("карта зон «как закрыть»", learn.zones_word(state, "кофе")),
        ("ответ по знакомым словам", wordfacts.word_reply(
            "что такое красная планета", words_state)[0]),
    ]
    for name, text in hinted:
        expect("подсказки: {} — без обучающих команд".format(name),
               not _has_teaching_command(text), text[:150])


def check_stream_confirmation() -> None:
    """Подсказка работает: сказанное «X это Y» подтверждает гипотезу.

    Гипотеза зовёт «просто скажите мне: «берлин это столица»» —
    пользователь так и говорит (БЕЗ команды) — вывод становится
    фактом (этап 57: услышанное подтверждает вывод), следующий вопрос
    отвечает фактом, слепая зона закрывается (этап 69).
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    _city_memory(state)
    reply, _reason, _confidence = repl_learn("что такое берлин", state)
    expect("поток: гипотеза поднята и зовёт путь потока",
           "Возможно, и «берлин» — столица" in reply
           and "просто скажите мне" in reply, reply[:200])
    confirm, _r, _c = repl_learn("берлин это столица", state)
    expect("поток: сказанное подтверждено вживую",
           "Услышал и запомнил" in confirm, confirm[:200])
    expect("поток: зона закрыта сказанным (без команды)",
           state.gaps.count() == 0, str(state.gaps.count()))
    after, after_reason, _ = repl_learn("что такое берлин", state)[0:3]
    expect("поток: следующий вопрос — фактом, не гипотезой",
           "Возможно, и «берлин»" not in after
           and "столица" in after
           and after_reason.startswith("из разговора"), after[:200])


def check_zone_hint_stream() -> None:
    """Зона зовёт «просто скажите мне ответ» — и он закрывает её.

    Слепая зона без ответа, подсказка без команды (третья безответная
    фраза — порог HINT_AFTER); сказанное определение (без всякой
    команды) закрывает зону сразу — тот же кирпичик, что и в живой
    реплике (repl.close_gained).
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    reply = ""
    for phrase in ("что такое жизнь", "фраза два", "фраза три"):
        reply, _reason, _ = repl_learn(phrase, state)
    expect("зона: подсказка зовёт путь потока",
           "просто скажите мне ответы" in reply, reply[-200:])
    learned, _r, _c = repl_learn("жизнь это биологический процесс", state)
    expect("зона: сказанное определение выучено из разговора",
           "Услышал и запомнил" in learned, learned[:200])
    expect("зона: закрыта сказанным, без единой команды",
           "Новое знание закрыло 1 слепую зону" in learned, learned[-200:])


def check_e2e() -> None:
    """Сквозная проверка (этап 80): подсказка ведёт, поток учит.

    Живой запуск: гипотеза поднимается и зовёт «просто скажите» —
    пользователь говорит «X это Y» без команды — следующий вопрос
    отвечает фактом «из разговора». В подсказках живого вывода нет ни
    одной обучающей команды.
    """
    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage80e_"))
    try:
        os.environ["AGI_DATA"] = str(root)
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        talk = ("запомни москва = столица россии\n"
                "запомни париж = столица франции\n"
                "запомни города = москва париж берлин\n"
                "что такое берлин\n"
                "берлин это столица германии\n"
                "что такое берлин\n"
                "выход\n")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agi"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
            cwd=str(Path(__file__).resolve().parent.parent), env=env)
        try:
            for phrase in talk.splitlines():
                proc.stdin.write(phrase + "\n")
                proc.stdin.flush()
                time.sleep(0.1)
            out, err = proc.communicate(timeout=30)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=10)
        expect("сквозная: живой запуск чист",
               proc.returncode == 0, (err or "").strip()[:200])
        expect("сквозная: гипотеза зовёт путь потока, не команду",
               "Возможно, и «берлин» — столица" in out
               and "просто скажите мне" in out, out[:700])
        expect("сквозная: сказанное без команды выучено",
               "Услышал и запомнил" in out
               and "«берлин» — это — «столица германии»" in out,
               out[-700:])
        expect("сквозная: повторный вопрос — фактом из разговора",
               out.count("Возможно, и «берлин»") == 1
               and "Вы сказали в разговоре" in out, out[-400:])
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(root, ignore_errors=True)


def run_all() -> None:
    """Открывает проверки этапа 80 одной функцией (прецедент stage79)."""
    check_no_commands_in_hints()
    check_stream_confirmation()
    check_zone_hint_stream()
    check_e2e()
