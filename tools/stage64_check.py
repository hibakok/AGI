# -*- coding: utf-8 -*-
"""Проверки этапа 64 (вопрос о значении: «назови столицу россии»).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage63_check.py. Способность этапа (ступень R4 — шаг 2): вопрос
о ЗНАЧЕНИИ — кусок фразы похож на значение факта, ответ называет ключ:
«назови столицу россии» услышит «москва = столица россии». Глагол
значения «назови» меняет порядок путей (значение раньше субъекта);
слово — часть многословного значения остаётся обратной цепочке (этап
10 жив). Сюда же: равенство из лестницы («что такое столица» =
«столицу мне назови»), честность (два факта с одним значением —
не угадать), вывод через значение помечен, скорость и живой запуск.
Запускается всё вместе: python tools/selfcheck.py
"""
from __future__ import annotations

import time

from checklib import expect, repl_learn, run_program


def _state_triples():
    """Состояние примера: факт-тройка (значение — тоже вопрос)."""
    from agi.core import triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "москва", "столица россии")
    return state


def _state_pairs():
    """Состояние примера: факт-пара (лестница: «москва = столица»)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица")
    return state


def check_alike_words_brick() -> None:
    """Кирпичик alike_words: кусок похож на значение пословно."""
    from agi.core import roles

    expect("значение: формы слов узнаются",
           roles.alike_words(["столицу", "россии"], ["столица", "россии"])
           == [("столицу", "столица")], "")
    expect("значение: точное совпадение — тоже успех",
           roles.alike_words(["столица", "россии"], ["столица", "россии"]) == [],
           "")
    expect("значение: разное число слов — не похоже",
           roles.alike_words(["столица"], ["столица", "россии"]) is None, "")
    expect("значение: чужое слово — не похоже",
           roles.alike_words(["столицу", "франции"], ["столица", "россии"])
           is None, "")


def check_understand_value_brick() -> None:
    """Кирпичик understand_value: кусок — значение, вокруг — маркеры."""
    from agi.core import roles

    values = {"столицу": "москва", "столица россии": "москва это столица россии"}

    def value_key(span: str):
        return values.get(span)

    found = roles.understand_value("столицу мне назови", value_key)
    expect("понимание: кусок-значение с обвесом",
           found is not None and found.span == "столицу"
           and found.key == "москва"
           and found.markers == ("мне", "назови"), str(found))
    found = roles.understand_value("назови столица россии", value_key)
    expect("понимание: кусок после глагола, точное значение",
           found is not None and found.span == "столица россии"
           and found.markers == ("назови",), str(found))
    expect("понимание: чужое слово — не понял",
           roles.understand_value("назови большой город", value_key) is None, "")
    expect("понимание: одно слово — не дело ролей",
           roles.understand_value("столицу", value_key) is None, "")
    expect("порядок: «назови» — глагол значения",
           roles.asks_value("назови столицу")
           and not roles.asks_value("опиши столицу"), "")


def check_value_reply() -> None:
    """Кирпичик value_reply: ответ называет ключ, пометка понимания."""
    from agi.core import roles

    state = _state_triples()
    reply, reason, confidence = roles.reply("назови столицу россии", state)
    expect("ответ: пометка «про значение» перед фактом",
           reply.startswith("«назови столицу россии» — понял как вопрос "
                            "про значение"), reply[:90])
    expect("ответ: факт называет ключ",
           "«москва» — это — «столица россии»" in reply, reply)
    expect("ответ: формы слов честно названы",
           "похоже на формы слов" in reply, reply)
    expect("ответ: причина — факт с пометкой значения",
           reason.startswith("факт из памяти «москва это столица россии»")
           and "про значение" in reason, reason)
    expect("ответ: уверенность не выше «скорее уверен»",
           confidence == "скорее уверен", confidence)
    # Точный именительный падеж — оговорки форм нет.
    reply, _reason, _confidence = roles.reply("назови столица россии", state)
    expect("ответ: точное значение — без оговорки форм",
           "про значение «столица россии»:\n" in reply
           and "формы слов" not in reply, reply[:120])
    # Регресс: пары — как пары.
    pairs = _state_pairs()
    reply, reason, _confidence = roles.reply("назови столицу", pairs)
    expect("пары: значение называет ключ",
           "москва = столица" in reply
           and reason.startswith("факт из памяти «москва»"), reply)


def check_ladder_equality() -> None:
    """Равенство лестницы: «что такое столица» = «столицу мне назови»."""
    from agi.core.mind import think_with_source

    for state in (_state_pairs(),):
        first = think_with_source("что такое столица", state)
        second = think_with_source("столицу мне назови", state)
        expect("лестница: оба вопроса дают один факт",
               "москва = столица" in first[0] and "москва = столица" in second[0],
               first[0][:80] + " / " + second[0][:80])
        expect("лестница: оба понимаются по ролям",
               "вопрос понял по ролям" in first[1]
               and "вопрос понял по ролям" in second[1],
               first[1] + " / " + second[1])


def check_priority() -> None:
    """Порядок путей: «назови» — значение раньше субъекта, «опиши» — субъект."""
    from agi.core.mind import think_with_source
    from agi.core.state import AppState

    # Оба пути возможны («столица» и ключ, и значение): глагол решает.
    state = AppState(ram=True)
    state.memory.set_fact("столица", "город")
    state.memory.set_fact("москва", "столица")
    reply, reason, _confidence = think_with_source("столицу мне назови", state)
    expect("порядок: «назови» — значение главнее",
           "москва = столица" in reply and "про значение" in reply, reply[:100])
    reply, reason, _confidence = think_with_source("опиши столицу", state)
    expect("порядок: «опиши» — субъект главнее",
           "столица = город" in reply and "про значение" not in reason,
           reply[:100])
    # Честность: два факта с одним значением — не угадать; обратная
    # цепочка отвечает оглядкой со всеми сторонами (этап 10 жив).
    many = AppState(ram=True)
    many.memory.set_fact("москва", "столица")
    many.memory.set_fact("париж", "столица")
    reply, reason, _confidence = think_with_source("что такое столица", many)
    expect("честность: два значения — обратная цепочка перечисляет",
           "Прямого факта" in reply and "москва = столица" in reply
           and "париж = столица" in reply, reply[:120])


def check_inference_value() -> None:
    """Честность: вывод через значение — помечен, не факт."""
    from agi.core import factkind, roles, triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "берлин", "столица",
                       kind=factkind.INFERENCE)
    reply, reason, _confidence = roles.reply("назови столицу", state)
    expect("вывод: через значение — честная пометка «не факт»",
           "Я вывел это сам (не факт)" in reply, reply[:160])
    expect("вывод: причина — мой вывод",
           reason.startswith("мой вывод по аналогии"), reason)


def check_speed() -> None:
    """Скорость: сотни фактов — вопросы о значении мгновенны."""
    from agi.core import roles, triples
    from agi.core.state import AppState

    # Значения уникальны (как субъекты в stage62/63): вопрос о значении
    # находит один факт по индексу корня первого слова (кэш по версии
    # памяти); повторяющиеся значения — честный отказ «не угадать»,
    # он проверяется отдельной проверкой приоритета.
    state = AppState(ram=True)
    for number in range(100):
        state.memory.set_fact("города {}".format(number),
                              "москва париж берлин{}".format(number))
        triples.set_triple(state.memory,
                           "москва {}".format(number), "столиц{}".format(number))
        triples.set_triple(state.memory,
                           "париж {}".format(number), "главногород{}".format(number))
    started = time.monotonic()
    for number in range(20):
        roles.reply("назови столиц{}".format(number), state)
    elapsed = time.monotonic() - started
    expect("скорость: 20 вопросов о значении по 300 фактам — быстрее 0.5 с",
           elapsed < 0.5, "{:.3f} с".format(elapsed))


def check_e2e() -> None:
    """Сквозная проверка (этап 64): вопросы о значении живым запуском."""
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage64_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "запомни москва это столица россии\n"
            "назови столицу россии\n"
            "столицу мне назови\n"
            "почему\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: «назови» называет ключ вживую",
               "понял как вопрос про значение" in live.stdout
               and "«москва» — это — «столица россии»" in live.stdout,
               live.stdout[-600:])
        expect("сквозная: «почему» объясняет понимание значения",
               "про значение" in live.stdout, live.stdout[-600:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 64 — одной строкой для tools/selfcheck.py."""
    check_alike_words_brick()
    check_understand_value_brick()
    check_value_reply()
    check_ladder_equality()
    check_priority()
    check_inference_value()
    check_speed()
    check_e2e()
