# -*- coding: utf-8 -*-
"""Проверки этапа 61 (спорные факты и числа словами): ступень R3 — шаг 3.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage56_check.py. Способности этапа: «дважды два» — вычислить
словами без всякого обучения (умножение «дважды»; словесной форме
вопросный оборот не нужен — сценарий ступени R3 требует «4» без
обучения), числа-слова в вопросах («сколько будет два плюс два»),
спорные факты честно называются («мои факты спорят») при записи
и при вопросе о субъекте, а не молчаливо выбираются по алфавиту.
Сюда же — сценарий ступени R3 целиком: все три части лестницы
одним живым состоянием. Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def _state():
    """Состояние примера: факты о ките спорят."""
    from agi.core import triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "кит", "млекопитающее")
    triples.set_triple(state.memory, "кит", "рыба")
    return state


def check_expression_brick() -> None:
    """Кирпичик expression: числа словами и «дважды», честные границы."""
    from agi.core import numbers

    # Числа словами — та же арифметика (этап 61).
    expect("разбор: числа словами",
           numbers.expression("сколько будет два плюс два") == (2, "+", 2), "")
    expect("разбор: вычитание словами",
           numbers.expression("Сколько будет десять минус четыре?")
           == (10, "-", 4), "")
    expect("разбор: числа-слова крупнее десятка",
           numbers.expression("сколько будет двадцать плюс один")
           == (20, "+", 1), "")
    expect("разбор: «дважды два» — умножение словами",
           numbers.expression("дважды два") == (2, "×", 2), "")
    expect("разбор: «дважды» и с вопросным оборотом",
           numbers.expression("Сколько будет дважды два?") == (2, "×", 2), "")
    expect("разбор: словесная форма без оборота",
           numbers.expression("два плюс два") == (2, "+", 2), "")
    # Честные границы: не выдумывать.
    expect("разбор: цифры без оборота — запись, не речь",
           numbers.expression("2+2") is None, "")
    expect("разбор: знак без оборота — запись, не речь",
           numbers.expression("два + два") is None, "")
    expect("разбор: «дважды» без числа — None",
           numbers.expression("дважды") is None, "")
    expect("разбор: «дважды кофе» — None",
           numbers.expression("дважды кофе") is None, "")
    expect("разбор: составное число словами — None (следующие шаги)",
           numbers.expression("сколько будет двадцать один плюс один")
           is None, "")


def check_compute_brick() -> None:
    """Кирпичик compute: умножение «дважды», результат честен."""
    from agi.core import numbers

    expect("вычисление: умножение «дважды»",
           numbers.compute(2, "×", 2) == 4, "")
    expect("вычисление: умножение на ноль честно",
           numbers.compute(5, "×", 0) == 0, "")


def check_reply_brick() -> None:
    """Кирпичик reply: словесная форма вычисляется канонической строкой."""
    from agi.core import numbers

    reply, reason, confidence = numbers.reply("дважды два")
    expect("ответ: «дважды два» вычислено",
           reply == "Я вычислил: 2 × 2 = 4.", reply)
    expect("ответ: причина называет вычисление",
           reason == "вычислено: 2 × 2 = 4", reason)
    expect("ответ: уверенность «уверен»", confidence == "уверен", confidence)
    counted = numbers.reply("сколько будет два плюс два")
    expect("ответ: числа словами в вопросе",
           counted == ("Я вычислил: 2 + 2 = 4.",
                       "вычислено: 2 + 2 = 4", "уверен"), str(counted))
    expect("ответ: не вычисление — None",
           numbers.reply("дважды кофе") is None, "")


def check_disputes_brick() -> None:
    """Кирпичик disputes: спор — разные объекты о субъекте, повтор — не спор."""
    from agi.core import triples
    from agi.core.state import AppState

    state = _state()
    found = triples.disputes(state.memory, "кит")
    expect("спор: разные объекты — оба факта в споре",
           len(found) == 2, str(found))
    expect("спор: порядок устойчив — алфавит ключей",
           [one[0] for one in found]
           == ["кит это млекопитающее", "кит это рыба"], str(found))
    # Повтор — не спор: один объект в двух записях.
    repeated = AppState(ram=True)
    triples.set_triple(repeated.memory, "кит", "рыба")
    repeated.memory.set_fact("кит", "рыба")
    expect("спор: повтор объекта — не спор",
           triples.disputes(repeated.memory, "кит") == [], "")
    # Спор видит и старые пары (взгляд from_pair один для всех записей).
    mixed = AppState(ram=True)
    mixed.memory.set_fact("кит", "рыба")
    triples.set_triple(mixed.memory, "кит", "млекопитающее")
    expect("спор: старая пара спорит с тройкой",
           len(triples.disputes(mixed.memory, "кит")) == 2, "")
    expect("спор: чужой субъект — пусто",
           triples.disputes(state.memory, "париж") == [], "")
    expect("спор: пустой субъект — пусто",
           triples.disputes(state.memory, "  ") == [], "")


def check_dispute_reply_brick() -> None:
    """Кирпичик dispute_reply: стороны построчно, без спора — None."""
    from agi.core import triples
    from agi.core.state import AppState

    state = _state()
    found = triples.dispute_reply(state.memory, "кит это рыба", "рыба")
    expect("ответ-спор: заголовок «Мои факты спорят»",
           found is not None and found[0].startswith("Мои факты спорят:"),
           str(found))
    expect("ответ-спор: обе стороны построчно",
           "— «кит» — это — «млекопитающее»" in found[0]
           and "— «кит» — это — «рыба»" in found[0], found[0])
    expect("ответ-спор: спрашивает, какой верен",
           "Какой из них верен?" in found[0], found[0])
    expect("ответ-спор: причина называет спор и объекты",
           found[1] == "спорные факты: о «кит» — «млекопитающее» / «рыба»",
           found[1])
    expect("ответ-спор: уверенность «не уверен»",
           found[2] == "не уверен", found[2])
    solo = AppState(ram=True)
    triples.set_triple(solo.memory, "кит", "млекопитающее")
    expect("ответ-спор: без спора — None",
           triples.dispute_reply(solo.memory, "кит это млекопитающее",
                                 "млекопитающее") is None, "")


def check_dispute_note_brick() -> None:
    """Кирпичик dispute_note: строка предупреждения для подтверждения."""
    from agi.core import triples
    from agi.core.state import AppState

    state = _state()
    note = triples.dispute_note(state.memory, "кит")
    expect("предупреждение: спор назван одной строкой",
           note == "Мои факты спорят: «кит» — это — «млекопитающее» и "
                   "«кит» — это — «рыба» — какой из них верен?", note)
    solo = AppState(ram=True)
    triples.set_triple(solo.memory, "кит", "млекопитающее")
    expect("предупреждение: без спора — пустая строка",
           triples.dispute_note(solo.memory, "кит") == "", "")


def check_commands() -> None:
    """Команды: подтверждение «запомни» предупреждает о споре (обе ветки записи)."""
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    first = commands.try_handle("запомни кит это млекопитающее", state)
    expect("команда: первое знание — без предупреждения",
           "спорят" not in first, first)
    second = commands.try_handle("запомни кит это рыба", state)
    expect("команда: спорная тройка — предупреждение в подтверждении",
           "Мои факты спорят" in second
           and "«кит» — это — «рыба»" in second
           and "«кит» — это — «млекопитающее»" in second, second)
    # Пара спорит с тройкой — тот же кирпичик предупреждения.
    paired = AppState(ram=True)
    commands.try_handle("запомни кит = рыба", paired)
    warned = commands.try_handle("запомни кит это млекопитающее", paired)
    expect("команда: спор пары и тройки — предупреждение",
           "Мои факты спорят" in warned
           and "«кит» — это — «рыба»" in warned
           and "«кит» — это — «млекопитающее»" in warned, warned)


def check_thinking() -> None:
    """Мышление: словесное вычисление закрывает фразу; спор отвечает о субъекте."""
    from agi.console import commands
    from agi.core import mind
    from agi.core.state import AppState

    # «дважды два» без всякого обучения — сценарий ступени R3.
    state = AppState(ram=True)
    reply, reason, confidence = mind.think_with_source("дважды два", state)
    expect("мышление: «дважды два» вычисляется без обучения",
           reply == "Я вычислил: 2 × 2 = 4.", reply)
    expect("мышление: причина «вычислено»",
           reason == "вычислено: 2 × 2 = 4", reason)
    expect("мышление: уверенность «уверен»",
           confidence == "уверен", confidence)
    expect("мышление: фраза закрыта (не no_answer)",
           not mind.no_answer(reason), reason)
    plain = mind.think_with_source("два плюс два", AppState(ram=True))
    expect("мышление: «два плюс два» без оборота вычисляется",
           plain[0] == "Я вычислил: 2 + 2 = 4.", plain[0])
    # Спор: вопрос о субъекте со спорящими фактами — честный спор.
    disputing = _state()
    reply, reason, confidence = mind.think_with_source(
        "что такое кит", disputing)
    expect("мышление: вопрос о субъекте отвечает спором",
           reply.startswith("Мои факты спорят:"), reply)
    expect("мышление: причина — спорные факты",
           reason.startswith("спорные факты:"), reason)
    expect("мышление: уверенность «не уверен»",
           confidence == "не уверен", confidence)
    # Вопрос-утверждение («кит это рыба») — сам факт, не спор (этап 55
    # жив: научение закрывает вывод своим фактом).
    exact = mind.think_with_source("кит это рыба", disputing)
    expect("мышление: вопрос-утверждение — сам факт, не спор",
           "Я это помню: «кит» — это — «рыба»." in exact[0]
           and "спорят" not in exact[0], exact[0])
    # Сводка о слове — тоже вопрос о субъекте: спор виден и в карте.
    summary = mind.think_with_source("что ты знаешь про кит", disputing)
    expect("мышление: сводка о спорном слове показывает спор",
           "Мои факты спорят" in summary[0], summary[0][:200])
    # «забудь» снимает спор — отвечает оставшийся факт.
    commands.try_handle("забудь кит это рыба", disputing)
    resolved = mind.think_with_source("что такое кит", disputing)
    expect("мышление: после «забудь» спор снят",
           "спорят" not in resolved[0]
           and "«кит» — это — «млекопитающее»" in resolved[0], resolved[0])


def check_scenario_r3() -> None:
    """Сценарий ступени R3 целиком: вычисление + вывод + спор (лестница)."""
    from agi.core import mind, triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Часть 1: «дважды два» без обучения -> «4» (вычислено).
    reply, reason, _ = mind.think_with_source("дважды два", state)
    expect("сценарий R3: «дважды два» -> 4 вычислено",
           reply == "Я вычислил: 2 × 2 = 4."
           and reason.startswith("вычислено:"), reply)
    # Часть 2: два факта, соединённые в ответ на третий вопрос,
    # которому не учили.
    triples.set_triple(state.memory, "москва", "столица россии")
    triples.set_triple(state.memory, "столица россии", "город")
    reply, reason, _ = mind.think_with_source("москва это город", state)
    expect("сценарий R3: вывод из 2 фактов на невыученный вопрос",
           "мой вывод из 2 фактов" in reply, reply)
    # Часть 3: спорные факты — честное сообщение о противоречии.
    triples.set_triple(state.memory, "кит", "млекопитающее")
    triples.set_triple(state.memory, "кит", "рыба")
    reply, reason, _ = mind.think_with_source("что такое кит", state)
    expect("сценарий R3: спорные факты — честное противоречие",
           reply.startswith("Мои факты спорят:")
           and "«рыба»" in reply and "«млекопитающее»" in reply, reply)


def check_e2e() -> None:
    """Сквозная проверка (этап 61): слова и споры живым запуском."""
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage61_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "дважды два\n"
            "почему\n"
            "сколько будет два плюс два\n"
            "запомни кит это млекопитающее\n"
            "запомни кит это рыба\n"
            "что такое кит\n"
            "почему\n"
            "забудь кит это рыба\n"
            "что такое кит\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: «дважды два» вычислено вживую",
               "Я вычислил: 2 × 2 = 4." in live.stdout, live.stdout[-600:])
        expect("сквозная: «почему» называет источник «вычислено»",
               "вычислено: 2 × 2 = 4" in live.stdout, live.stdout[-600:])
        expect("сквозная: числа словами в вопросе",
               "Я вычислил: 2 + 2 = 4." in live.stdout, live.stdout[-600:])
        expect("сквозная: спор предупреждает при записи",
               live.stdout.count("Мои факты спорят") == 2, live.stdout[-600:])
        expect("сквозная: спор спрашивает, какой факт верен",
               "Какой из них верен?" in live.stdout, live.stdout[-600:])
        expect("сквозная: «почему» называет спор",
               "спорные факты: о «кит»" in live.stdout, live.stdout[-600:])
        expect("сквозная: «забудь» снимает спор",
               "Я это помню: «кит» — это — «млекопитающее»."
               in live.stdout, live.stdout[-600:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 61 — одной строкой для tools/selfcheck.py."""
    check_expression_brick()
    check_compute_brick()
    check_reply_brick()
    check_disputes_brick()
    check_dispute_reply_brick()
    check_dispute_note_brick()
    check_commands()
    check_thinking()
    check_scenario_r3()
    check_e2e()
