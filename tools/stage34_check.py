# -*- coding: utf-8 -*-
"""Проверки этапа 34 (признак из нескольких слов): обобщение знаний — шаг 2.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage33_check.py. Способность этапа (уровень 8 «Глобальных
планов»): признак группы соседей — не только первое слово значения,
а общий префикс значений по словам (кирпичик analogy.shared_prefix):
«марс = красная планета» и «венера = красная планета» дают признак
«красная планета» целиком, а не «красная». Гипотеза с многословным
признаком честно помечена «вывод по аналогии» и зовёт научить.
Пример этапа 33 («столица россии» + «столица франции» -> «столица»)
не меняется — уточнение работает только там, где значений общих слов
больше одного.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def _planet_memory(state):
    """Память примера: планеты со схожими значениями и список планет."""
    state.memory.set_fact("марс", "красная планета")
    state.memory.set_fact("венера", "красная планета")
    state.memory.set_fact("планеты", "марс венера юпитер")
    return state


def check_prefix_brick() -> None:
    """Кирпичик shared_prefix: общий префикс значений по словам.

    Одинаковые значения — весь текст общая, одна общая пара — короткий
    признак, разные начала — общих слов нет, один список — он сам
    себе префикс, пустой список — пустая строка.
    """
    from agi.core import analogy

    expect("префикс: одинаковые значения — общий целиком",
           analogy.shared_prefix(["красная планета", "красная планета"])
           == "красная планета",
           analogy.shared_prefix(["красная планета", "красная планета"]))
    expect("префикс: общее начало — сколько слов, столько признак",
           analogy.shared_prefix(["столица россии", "столица франции"])
           == "столица",
           analogy.shared_prefix(["столица россии", "столица франции"]))
    expect("префикс: общая середина не считается — только начало",
           analogy.shared_prefix(["столица россии", "главный город"]) == "",
           analogy.shared_prefix(["столица россии", "главный город"]))
    expect("префикс: три значения — общее у всех, не у пары",
           analogy.shared_prefix(
               ["красная планета", "красная планета", "красная звезда"])
           == "красная",
           analogy.shared_prefix(
               ["красная планета", "красная планета", "красная звезда"]))
    expect("префикс: одно значение — оно само себе префикс",
           analogy.shared_prefix(["красная планета"]) == "красная планета",
           analogy.shared_prefix(["красная планета"]))
    expect("префикс: пустой список — пустая строка",
           analogy.shared_prefix([]) == "",
           repr(analogy.shared_prefix([])))


def check_hypothesis_brick() -> None:
    """Кирпичик hypothesis: признак группы — общий префикс значений.

    Юпитер без факта стоит в списке с марс и венера (значения обоих —
    «красная планета») — признак «красная планета» целиком. Пример
    этапа 33 не меняется: «столица россии» + «столица франции» —
    общий префикс «столица», одна строка. Соседи длиннее признака —
    признаком остаётся общее начало («красная планета» + «красная
    планета ночного неба» -> «красная планета»).
    """
    from agi.core import analogy
    from agi.core.state import AppState

    state = _planet_memory(AppState(ram=True))
    found = analogy.hypothesis(state.memory, "юпитер")
    expect("гипотеза: признак из двух слов целиком",
           found == ("красная планета", ["марс", "венера"],
                     "планеты", "марс венера юпитер"), str(found))

    city = AppState(ram=True)
    city.memory.set_fact("москва", "столица россии")
    city.memory.set_fact("париж", "столица франции")
    city.memory.set_fact("города", "москва париж берлин")
    expect("гипотеза: пример этапа 33 прежний — «столица»",
           analogy.hypothesis(city.memory, "берлин")
           == ("столица", ["москва", "париж"],
               "города", "москва париж берлин"),
           str(analogy.hypothesis(city.memory, "берлин")))

    longer = AppState(ram=True)
    longer.memory.set_fact("марс", "красная планета")
    longer.memory.set_fact("венера", "красная планета ночного неба")
    longer.memory.set_fact("планеты", "марс венера юпитер")
    expect("гипотеза: общее начало длиннее одного слова",
           analogy.hypothesis(longer.memory, "юпитер")
           == ("красная планета", ["марс", "венера"],
               "планеты", "марс венера юпитер"),
           str(analogy.hypothesis(longer.memory, "юпитер")))

    expect("гипотеза: у слова со своим фактом гипотезы нет",
           analogy.hypothesis(state.memory, "марс") is None,
           str(analogy.hypothesis(state.memory, "марс")))
    expect("гипотеза: пустая память — гипотезы нет",
           analogy.hypothesis(AppState(ram=True).memory, "юпитер") is None,
           "None")


def check_analogy_texts() -> None:
    """Тексты гипотезы с многословным признаком: обе формы показа.

    Дополнение к цепочке и отдельный ответ называют признак целиком
    («красная планета»), помечены «вывод по аналогии, не факт» и зовут
    научить («запомни юпитер = красная планета …»); причина в «почему»
    называет многословный признак.
    """
    from agi.core import analogy
    from agi.core.state import AppState

    state = _planet_memory(AppState(ram=True))
    note = analogy.addition(state.memory, "юпитер")
    expect("тексты: дополнение называет признак целиком",
           "с признаком «красная планета»" in note, note)
    expect("тексты: дополнение зовёт научить с многословным признаком",
           "«запомни юпитер = красная планета …»" in note, note)
    reply, reason, confidence = analogy.reply(state.memory, "юпитер")
    expect("тексты: отдельный ответ помечен выводом",
           "у обоих признак «красная планета»" in reply
           and "Вывод по аналогии, не факт" in reply, reply)
    expect("тексты: причина называет многословный признак",
           reason == "вывод по аналогии: «марс» и «венера» — "
                      "«красная планета» из одного списка с «юпитер»",
           reason)
    expect("тексты: уверенность гипотезы — не уверен",
           confidence == "не уверен", confidence)
    enriched_reply, enriched_reason = analogy.enrich(
        state.memory, "ответ", "причина", "юпитер")
    expect("тексты: причина «почему» называет многословный признак",
           enriched_reason
           == "причина (+ вывод по аналогии: «юпитер» — красная планета)",
           enriched_reason)


def check_analogy_path() -> None:
    """Путь мышления: гипотеза с многословным признаком в обеих формах.

    Однословная фраза — обратная цепочка + гипотеза с признаком
    «красная планета» («почему» называет вывод). Многословная —
    отдельная гипотеза, фразу не закрывает (no_answer): вывод зовёт
    научить, а не подменяет знание.
    """
    from agi.core import mind
    from agi.core.state import AppState

    state = _planet_memory(AppState(ram=True))
    reply, reason, _confidence = mind.think_with_source(
        "что такое юпитер", state)
    expect("путь: обратная цепочка обогащена гипотезой о планете",
           "это слово встречается в памяти" in reply
           and "Возможно, и «юпитер» — красная планета?" in reply, reply)
    expect("путь: «почему» называет многословный вывод",
           "(+ вывод по аналогии: «юпитер» — красная планета)" in reason,
           reason)

    multi = mind.think_with_source("что такое большой юпитер", state)
    reply2, reason2, _ = multi
    expect("путь: многословная фраза — отдельная гипотеза о планете",
           reply2.startswith("Про «юпитер» факта у меня нет")
           and "Возможно, и «юпитер» — красная планета?" in reply2,
           reply2[:150])
    expect("путь: гипотеза фразу не закрывает",
           mind.no_answer(reason2) is True, reason2)


def check_analogy_e2e() -> None:
    """Сквозная проверка (этап 34): многословный признак в живом диалоге.

    Пользователь учит планеты с одинаковыми значениями, спрашивает
    про юпитер — Агни предлагает гипотезу с признаком «красная
    планета» целиком, честно помеченную выводом.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage34_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        talk = ("запомни марс = красная планета\n"
                "запомни венера = красная планета\n"
                "запомни планеты = марс венера юпитер\n"
                "что такое юпитер\n"
                "выход\n")
        live = run_program(talk)
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: гипотеза с многословным признаком вживую",
               "Возможно, и «юпитер» — красная планета?" in live.stdout
               and "Вывод по аналогии, не факт" in live.stdout,
               live.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 34 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_prefix_brick()
    check_hypothesis_brick()
    check_analogy_texts()
    check_analogy_path()
    check_analogy_e2e()
