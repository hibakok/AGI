# -*- coding: utf-8 -*-
"""Проверки этапа 66 (маркеры из речи: словарь растёт сам, ступень R4 — шаг 4).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage65_check.py. Способность этапа: вопрос, не понятый по ролям
из-за ОДНОГО незнакомого слова вокруг знакомого куска, оставляет слову
улику; слово, встреченное в трёх таких вопросах с двумя разными
кусками, само становится маркером — «опиши москва плиз» учит «плиз»,
и дальше «москва плиз что» понимается как вопрос. Обучение без команд
и ключевых слов — последнее, что требовала ступень R4. Сюда же:
честность (спорящие виновники не угадываются, повторы одного куска
не зреют), сохранение между запусками, статус и живой запуск.
Запускается всё вместе: python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
import time

from checklib import expect, run_program


def check_markers_brick() -> None:
    """Кирпичики Markers: улики, порог, разные куски, чистка формата."""
    from agi.core import markers as markers_module
    from agi.core.markers import MARKER_EVIDENCE, MARKER_SUBJECTS, Markers

    store = Markers()
    expect("пороги: три вопроса и два разных куска",
           MARKER_EVIDENCE == 3 and MARKER_SUBJECTS == 2, "")
    expect("улики: первое попадание — не маркер",
           store.note("плиз", "москва") is False
           and store.words() == frozenset(), str(store.items()))
    expect("улики: повтор того же куска не наращивает",
           store.note("плиз", "москва") is False
           and store.items() == [("плиз", 2, ["москва"])],
           str(store.items()))
    # Два разных куска и три вопроса — порог перейдён, слово стало маркером.
    expect("порог: три вопроса с двумя кусками — маркер",
           store.note("плиз", "париж") is True
           and store.words() == frozenset({"плиз"})
           and store.count() == 1, str(store.items()))
    expect("порог: is_learned согласован со словами",
           store.is_learned("плиз") and not store.is_learned("чужое"), "")
    expect("улики: пустое слово не считается",
           store.note("", "москва") is False, "")
    # Битый файл и чужой формат молча отбрасываются.
    folder = tempfile.mkdtemp(prefix="agi_stage66_bricks_")
    try:
        path = os.path.join(folder, "markers.json")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("{битый json")
        broken = markers_module.Markers(path=path)
        expect("файл: битый JSON молча отбрасывается",
               broken.items() == [] and broken.count() == 0, "")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write('{"не список": 1}')
        strange = markers_module.Markers(path=path)
        expect("файл: чужой формат молча отбрасывается",
               strange.items() == [], "")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_markers_persist() -> None:
    """Сохранение: улики и маркеры переживают перезапуск."""
    from agi.core.markers import Markers

    folder = tempfile.mkdtemp(prefix="agi_stage66_persist_")
    try:
        path = os.path.join(folder, "markers.json")
        first = Markers(path=path)
        for subject in ("москва", "париж", "берлин"):
            first.note("плиз", subject)
        expect("сохранение: маркер зрел до записи",
               first.words() == frozenset({"плиз"}), str(first.items()))
        second = Markers(path=path)
        expect("сохранение: маркеры переживают перезапуск",
               second.words() == frozenset({"плиз"})
               and second.items() == [("плиз", 3,
                                       ["москва", "париж", "берлин"])],
               str(second.items()))
        expect("сохранение: улики продолжают расти после перезапуска",
               second.note("плиз", "рен") is True, "")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_near_miss_brick() -> None:
    """Кирпичик near_miss: единственное незнакомое слово вокруг куска."""
    from agi.core import roleparse

    def knows(span: str) -> bool:
        return span in ("москва", "столицу")

    miss = roleparse.near_miss("опиши москва плиз", knows)
    expect("почти: единственное незнакомое слово — виновник",
           miss == ("плиз", "москва"), str(miss))
    expect("почти: два незнакомых слова — не угадать",
           roleparse.near_miss("опиши москва плиз ага", knows) is None, "")
    expect("почти: без куска — нет виновника",
           roleparse.near_miss("опиши незнакомое плиз", knows) is None, "")
    expect("почти: врождённые маркеры не мешают",
           roleparse.near_miss("опиши москва мне", knows) is None, "")
    # Выученный маркер снимает виновника — вопрос теперь понят целиком.
    miss = roleparse.near_miss("опиши москва плиз", knows,
                               learned=frozenset({"плиз"}))
    expect("почти: выученный маркер снимает виновника",
           miss is None, str(miss))


def check_learning_flow() -> None:
    """Обучение вживую: почти понятые вопросы зреют в маркер без команд."""
    from agi.core import roles
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    state.memory.set_fact("берлин", "столица германии")
    # Три почти понятых вопроса с разными субъектами — «плиз» зреет.
    for phrase in ("опиши москва плиз", "опиши париж плиз",
                   "опиши берлин плиз"):
        reply = roles.reply(phrase, state)
        expect("обучение: «{}» честно не понят до порога".format(phrase),
               reply is None, str(reply)[:100])
    expect("обучение: три вопроса — маркер зрел",
           state.markers.words() == frozenset({"плиз"})
           and state.markers.items() == [("плиз", 3,
                                          ["москва", "париж", "берлин"])],
           str(state.markers.items()))
    # Маркер работает во всех путях: субъект, форма, значение, роль.
    reply, reason, _confidence = roles.reply("москва плиз что", state)
    expect("обучение: вопрос с выученным маркером понят",
           reply is not None and "москва = столица россии" in reply
           and "вопрос понял по ролям" in reason, str(reply)[:100])
    reply, _reason, _confidence = roles.reply("где москва плиз", state)
    expect("обучение: маркер живёт и с ролью",
           reply is not None and "«где» про «москва»" in reply,
           str(reply)[:100])
    value = AppState(ram=True)
    value.memory.set_fact("москва", "столица")
    value.memory.set_fact("рен", "длинная река")
    for phrase in ("назови столицу плиз", "опиши рен плиз",
                   "расскажи про рен плиз"):
        roles.reply(phrase, value)
    reply, _reason, _confidence = roles.reply("назови столицу плиз", value)
    expect("обучение: путь значения тоже зреет",
           reply is not None and "москва = столица" in reply
           and "про значение" in reply, str(reply)[:120])
    # Повторы одного куска не зреют: улика — разные куски, не одна фраза.
    stubborn = AppState(ram=True)
    stubborn.memory.set_fact("москва", "столица")
    for _ in range(5):
        roles.reply("опиши москва плиз", stubborn)
    expect("честность: повтор одного субъекта не зреет",
           stubborn.markers.words() == frozenset()
           and stubborn.markers.items() == [("плиз", 5, ["москва"])],
           str(stubborn.markers.items()))


def check_learning_honesty() -> None:
    """Честность: спорящие виновники и известные слова не учат маркеру."""
    from agi.core import roles, roleparse
    from agi.core.state import AppState

    # Два знакомых куска в одной фразе — не угадать, чьё слово виновник.
    def knows(span: str) -> bool:
        return span in ("москва", "париж")

    expect("честность: два куска — виновника нет",
           roleparse.near_miss("опиши москва париж плиз", knows) is None, "")
    # Слово, ставшее знанием, перестаёт быть виновником: фраза теперь
    # не почти понята, а честно двусмысленна (два знакомых куска).
    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица")
    state.memory.set_fact("париж", "столица франции")
    roles.reply("опиши москва париж плиз", state)
    expect("честность: двусмысленный вопрос не оставляет улики",
           state.markers.items() == [], str(state.markers.items()))
    # Через мышление почти понятый вопрос честно уходит прежним путям
    # (знакомые слова) — и всё равно учит маркеру.
    from agi.core import mind
    mind.think_with_source("опиши москва плиз", state)
    expect("честность: мышление тоже учит маркеру (путь один — roles)",
           state.markers.items() == [("плиз", 1, ["москва"])],
           str(state.markers.items()))


def check_scenario_r4_marker() -> None:
    """Сценарий R4 с выученным маркером: перефразировки с «плиз» дают факт."""
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    state.memory.set_fact("берлин", "столица германии")
    for phrase in ("опиши москва плиз", "опиши париж плиз",
                   "опиши берлин плиз"):
        mind.think_with_source(phrase, state)
    expect("сценарий: маркер выучен живым мышлением",
           state.markers.words() == frozenset({"плиз"}),
           str(state.markers.items()))
    for phrase in ("москва плиз что", "опиши москва плиз",
                   "москву плиз покажи", "где москва плиз",
                   "почему москва плиз", "расскажи плиз про москва"):
        reply, reason, _confidence = mind.think_with_source(phrase, state)
        expect("сценарий: «{}» — факт с выученным маркером".format(phrase),
               "москва = столица россии" in reply
               and "вопрос понял по ролям" in reason,
               reply[:80] + " / " + reason[:80])


def check_speed() -> None:
    """Скорость: обучение маркеру не замедляет вопросы (словарь мал)."""
    from agi.core import roles
    from agi.core.state import AppState

    state = AppState(ram=True)
    for number in range(100):
        state.memory.set_fact("город{}".format(number),
                              "страна{}".format(number))
    state.markers.note("плиз", "город1")
    state.markers.note("плиз", "город2")
    state.markers.note("плиз", "город3")
    started = time.monotonic()
    for number in range(20):
        roles.reply("опиши город{} плиз".format(number), state)
    elapsed = time.monotonic() - started
    expect("скорость: 20 почти понятых вопросов по 100 фактам — "
           "быстрее 0.5 с", elapsed < 0.5, "{:.3f} с".format(elapsed))


def check_status() -> None:
    """«Статус» честно показывает выученные маркеры (самонаблюдение)."""
    from agi.console import commands
    from agi.core import mind
    from agi.core.state import AppState

    state = AppState(ram=True)
    empty = commands.try_handle("статус", state)
    expect("статус: ноль маркеров честно виден",
           "выученных маркеров вопроса: 0" in empty, empty[:300])
    state.memory.set_fact("москва", "столица")
    state.memory.set_fact("париж", "столица франции")
    state.memory.set_fact("берлин", "столица германии")
    for phrase in ("опиши москва плиз", "опиши париж плиз",
                   "опиши берлин плиз"):
        mind.think_with_source(phrase, state)
    grown = commands.try_handle("статус", state)
    expect("статус: выученный маркер посчитан",
           "выученных маркеров вопроса: 1" in grown, grown[:400])


def check_e2e() -> None:
    """Сквозная проверка (этап 66): маркер учится и живёт вживую."""
    folder = tempfile.mkdtemp(prefix="agi_stage66_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "запомни москва = столица россии\n"
            "запомни париж = столица франции\n"
            "запомни берлин = столица германии\n"
            "опиши москва плиз\n"
            "опиши париж плиз\n"
            "опиши берлин плиз\n"
            "москва плиз что\n"
            "статус\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        # До порога ни один вопрос не понят ролями: первое «понял
        # как вопрос» не раньше четвёртой фразы (её ответ).
        first = live.stdout.find("понял как вопрос")
        fourth = live.stdout.find("«москва плиз что»")
        expect("сквозная: до порога вопрос честно не понят ролями",
               first >= fourth >= 0, live.stdout[:400])
        expect("сквозная: после порога вопрос понят с маркером",
               "«москва плиз что» — понял как вопрос про «москва»" in live.stdout
               and "москва = столица россии" in live.stdout,
               live.stdout[-400:])
        expect("сквозная: статус называет выученный маркер",
               "выученных маркеров вопроса: 1" in live.stdout,
               live.stdout[-400:])
        # Перезапуск: маркеры живут в data/markers.json.
        again = run_program("москва плиз что\nвыход\n")
        expect("сквозная: маркер переживает перезапуск",
               "понял как вопрос про «москва»" in again.stdout,
               again.stdout[-300:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 66 — одной строкой для tools/selfcheck.py."""
    check_markers_brick()
    check_markers_persist()
    check_near_miss_brick()
    check_learning_flow()
    check_learning_honesty()
    check_scenario_r4_marker()
    check_speed()
    check_status()
    check_e2e()
