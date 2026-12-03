# -*- coding: utf-8 -*-
"""Проверки этапа 63 (смысловые роли вопроса: субъект — знакомое слово).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage62_check.py. Способность этапа (ступень R4 — шаг 1): вопрос
понимается БЕЗ вопросных оборотов — субъект ищется знанием (ключ,
субъект тройки, синоним), вокруг — только маркеры, где бы они ни
стояли: «москву опиши», «москва это что», «расскажи мне про москву»
отвечают фактом. Сюда же: единый взгляд формы слова (form_key видит
субъекты троек), сценарий R4 (три перефразировки без общих корней
с оборотом «что такое» — все получают факт), честность (чужое слово —
не понял, два субъекта — не угадал, вывод помечен) и сквозная проверка
живым запуском. Запускается всё вместе: python tools/selfcheck.py
"""
from __future__ import annotations

import time

from checklib import expect, repl_learn, run_program


def _state_triples():
    """Состояние примера: факт-тройка (сценарий R4 на тройках)."""
    from agi.core import triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "москва", "столица россии")
    return state


def _state_pairs():
    """Состояние примера: факт-пара (регресс: пары работают тоже)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    return state


def check_understand_brick() -> None:
    """Кирпичик understand: субъект — знакомый кусок, вокруг — маркеры.

    Чистая проверка понимания на поддельных словарях знания (без
    состояния): knows знает «москва» и «париж», knows_form знает
    форму «москву». Правила честности: чужое слово — не понял, два
    субъекта — не угадал, голое слово — дело прямого пути.
    """
    from agi.core import roles

    knows = frozenset(("москва", "париж")).__contains__
    knows_form = frozenset(("москву",)).__contains__

    found = roles.understand("москва это что", knows)
    expect("понимание: маркеры после субъекта",
           found is not None and found.subject == "москва"
           and found.markers == ("это", "что") and not found.by_form,
           str(found))
    found = roles.understand("опиши москва", knows)
    expect("понимание: маркеры до субъекта",
           found is not None and found.subject == "москва"
           and found.markers == ("опиши",), str(found))
    found = roles.understand("москву опиши", knows, knows_form)
    expect("понимание: форма — догадка, честно помечена",
           found is not None and found.subject == "москву"
           and found.by_form, str(found))
    expect("понимание: чужое слово — не понял",
           roles.understand("что за город москва", knows) is None, "")
    expect("понимание: два субъекта — не угадал",
           roles.understand("покажи москва париж", knows) is None, "")
    expect("понимание: голое слово — не дело ролей",
           roles.understand("москва", knows) is None, "")
    expect("понимание: одни маркеры — субъекта нет",
           roles.understand("что такое", knows) is None, "")


def check_lookup_reply() -> None:
    """Кирпичики lookup и reply: факт через понимание, с пометкой."""
    from agi.core import answerkind, roles

    state = _state_triples()
    found = roles.lookup("москва это что", state)
    expect("поиск: субъект — субъект тройки",
           found is not None and found[0] == "москва это столица россии"
           and found[1] == "столица россии", str(found))
    reply, reason, confidence = roles.reply("москва это что", state)
    expect("ответ: пометка понимания перед фактом",
           reply.startswith("«москва это что» — понял как вопрос "
                            "про «москва»:"), reply[:80])
    expect("ответ: сам факт — тройка названа",
           "«москва» — это — «столица россии»" in reply, reply)
    expect("ответ: причина — факт с пометкой ролей",
           reason.startswith("факт из памяти «москва это столица россии»")
           and reason.endswith("(вопрос понял по ролям)"), reason)
    expect("ответ: уверенность понижена — понимание выведено",
           confidence == "скорее уверен", confidence)
    expect("ответ: фраза закрывается — это полный ответ",
           not answerkind.no_answer(reason), reason)
    # Форма субъекта-тройки (единый взгляд form_key, этап 63):
    reply, reason, _confidence = roles.reply("москву опиши", state)
    expect("форма: субъект тройки виден по корню",
           "похоже на форму слова «москва»" in reply
           and "«москва» — это — «столица россии»" in reply, reply)
    # Регресс: пары — как пары.
    pairs = _state_pairs()
    reply, reason, _confidence = roles.reply("москва это что", pairs)
    expect("пары: факт через роли — как раньше, форма пары",
           "москва = столица россии" in reply
           and reason.startswith("факт из памяти «москва»"), reply)
    # Честность: непонятная фраза — None, выдумывать нельзя.
    expect("честность: «что за город москва» — не понял",
           roles.reply("что за город москва", state) is None, "")


def check_form_unified() -> None:
    """Единый взгляд формы: form_key видит субъекты троек (этап 63)."""
    from agi.core import facts
    from agi.core.state import AppState

    state = _state_triples()
    expect("форма: субъект тройки — тот же ключ для формы",
           facts.form_key(state.memory, "москве")
           == "москва это столица россии",
           str(facts.form_key(state.memory, "москве")))
    by_form = facts.form_lookup("что такое москве", state)
    expect("форма: прямой вопрос формой находит тройку",
           by_form is not None and by_form[0] == "москва это столица россии",
           str(by_form))
    reply, _reason, _confidence = facts.form_reply(*by_form, state)
    expect("форма: показ честен — назван субъект, не весь ключ",
           "похоже на форму слова «москва»" in reply, reply[:120])
    # Честность: два кандидата (пара и тройка об одном слове) — None.
    both = AppState(ram=True)
    both.memory.set_fact("москва", "столица россии")
    from agi.core import triples
    triples.set_triple(both.memory, "москва", "город")
    expect("форма: два кандидата — не угадывает",
           facts.form_key(both.memory, "москве") is None, "")


def check_priority_regression() -> None:
    """Регресс приоритета: канонический вопрос — прежний путь, без ролей."""
    from agi.core.mind import think_with_source

    state = _state_triples()
    reply, reason, confidence = think_with_source("что такое москва", state)
    expect("приоритет: канон — прямая причина без пометки ролей",
           reason == "факт из памяти «москва это столица россии»",
           reason)
    expect("приоритет: канон — уверенность «уверен»",
           confidence == "уверен", confidence)


def check_scenario_r4() -> None:
    """Сценарий R4 — шаг 1: три перефразировки без общих корней — факт."""
    from agi.core.mind import think_with_source

    # Перефразировки без общих корней с оборотом «что такое»:
    # «опиши», «покажи», «это что» — ни «что такое», ни его корней.
    for question in ("москва это что", "опиши москву", "москву мне покажи"):
        for state in (_state_pairs(), _state_triples()):
            reply, reason, confidence = think_with_source(question, state)
            expect("сценарий: {} — факт в ответе".format(question),
                   "столица россии" in reply
                   and reason.startswith("факт из памяти"),
                   reply[:120])
            expect("сценарий: {} — понял по ролям, не уверен выше"
                   .format(question),
                   "вопрос понял по ролям" in reason
                   and confidence == "скорее уверен",
                   reason)
    # Живой путь реплики (repl_learn) — «почему» объясняет понимание.
    state = _state_triples()
    _reply, _reason, _confidence = repl_learn("опиши москву", state)
    from agi.console import commands
    why = commands.try_handle("почему", state)
    expect("сценарий: «почему» называет роли",
           "вопрос понял по ролям" in why, why)


def check_inference() -> None:
    """Честность: собственный вывод через роли — помечен, не факт."""
    from agi.core import roles, triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("города", "москва париж берлин рим")
    triples.set_triple(state.memory, "москва", "столица россии")
    triples.set_triple(state.memory, "париж", "столица франции")
    triples.set_triple(state.memory, "рим", "столица италии")
    from agi.core import analogy
    analogy.commit(state.memory, "берлин")
    reply, reason, _confidence = roles.reply("берлин опиши", state)
    expect("вывод: через роли — честная пометка «не факт»",
           "Я вывел это сам (не факт)" in reply, reply[:160])
    expect("вывод: причина — мой вывод, не факт памяти",
           reason.startswith("мой вывод по аналогии"), reason)


def check_speed() -> None:
    """Скорость: сотни фактов — понимание мгновенно."""
    from agi.core import roles, triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    for number in range(100):
        state.memory.set_fact("города {}".format(number),
                              "москва париж берлин{}".format(number))
        triples.set_triple(state.memory,
                           "москва {}".format(number), "столица россии")
        triples.set_triple(state.memory,
                           "париж {}".format(number), "столица франции")
    started = time.monotonic()
    for number in range(20):
        roles.reply("москва {} это что".format(number), state)
    elapsed = time.monotonic() - started
    expect("скорость: 20 вопросов по 300 фактов — быстрее 0.5 с",
           elapsed < 0.5, "{:.3f} с".format(elapsed))


def check_e2e() -> None:
    """Сквозная проверка (этап 63): перефразировки живым запуском."""
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage63_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "запомни москва это столица россии\n"
            "москва это что\n"
            "москву опиши\n"
            "почему\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: перефразировка «это что» — факт вживую",
               "понял как вопрос про «москва»" in live.stdout
               and "«москва» — это — «столица россии»" in live.stdout,
               live.stdout[-600:])
        expect("сквозная: форма живьём — понятие показано",
               "похоже на форму слова «москва»" in live.stdout,
               live.stdout[-600:])
        expect("сквозная: «почему» объясняет понимание по ролям",
               "вопрос понял по ролям" in live.stdout,
               live.stdout[-600:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 63 — одной строкой для tools/selfcheck.py."""
    check_understand_brick()
    check_lookup_reply()
    check_form_unified()
    check_priority_regression()
    check_scenario_r4()
    check_inference()
    check_speed()
    check_e2e()
