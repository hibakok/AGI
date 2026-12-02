# -*- coding: utf-8 -*-
"""Проверки этапа 35 (признак без висячих служебных слов): аналогия — шаг 3.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage33_check.py. Способность этапа (уровень 8 «Глобальных
планов»): хвостовой предлог или союз не остаётся признаком группы —
«напиток из зёрен» и «напиток из листьев» дают признак «напиток»,
а не «напиток из» (висячий хвост — оборванная фраза). Общее у значений
из служебных слов одних — признака нет, гипотеза не строится.
Примеры этапов 33–34 («столица», «красная планета») не меняются:
«планета» и «столица» — предметные слова, хвоста нет.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def _drink_memory(state):
    """Память примера: напитки с общим началом и список напитков."""
    state.memory.set_fact("кофе", "напиток из зёрен")
    state.memory.set_fact("чай", "напиток из листьев")
    state.memory.set_fact("напитки", "кофе чай какао")
    return state


def check_trim_brick() -> None:
    """Кирпичик trim_stop_tail: служебные слова уходят с конца фразы.

    Висячий предлог убирается, содержание на конце остаётся, вся фраза
    из служебных слов становится пустой (общего смысла нет), пустая
    фраза остаётся пустой.
    """
    from agi.core import text
    from agi.core.chain import _STOP_WORDS

    expect("хвост: висячий предлог убирается",
           text.trim_stop_tail("напиток из", _STOP_WORDS) == "напиток",
           text.trim_stop_tail("напиток из", _STOP_WORDS))
    expect("хвост: предметное слово на конце остаётся",
           text.trim_stop_tail("напиток из зёрен", _STOP_WORDS)
           == "напиток из зёрен",
           text.trim_stop_tail("напиток из зёрен", _STOP_WORDS))
    expect("хвост: несколько служебных подряд убираются",
           text.trim_stop_tail("чай с сахаром и", _STOP_WORDS)
           == "чай с сахаром",
           text.trim_stop_tail("чай с сахаром и", _STOP_WORDS))
    expect("хвост: вся фраза из служебных слов — пустая строка",
           text.trim_stop_tail("в и с", _STOP_WORDS) == "",
           repr(text.trim_stop_tail("в и с", _STOP_WORDS)))
    expect("хвост: пустая фраза остаётся пустой",
           text.trim_stop_tail("", _STOP_WORDS) == "", "")


def check_prefix_brick() -> None:
    """Кирпичик shared_prefix: общий префикс без висячего служебного хвоста.

    «напиток из зёрен» + «напиток из листьев» -> «напиток» (не «напиток
    из»). Примеры этапов 33–34 прежние: у «столицы» и «красной
    планеты» на конце предметные слова. Общее из служебных слов одних —
    пустая строка.
    """
    from agi.core import analogy

    expect("префикс: висячий хвост срезается",
           analogy.shared_prefix(["напиток из зёрен", "напиток из листьев"])
           == "напиток",
           analogy.shared_prefix(["напиток из зёрен", "напиток из листьев"]))
    expect("префикс: этапа 33 прежний — «столица»",
           analogy.shared_prefix(["столица россии", "столица франции"])
           == "столица",
           analogy.shared_prefix(["столица россии", "столица франции"]))
    expect("префикс: этапа 34 прежний — «красная планета»",
           analogy.shared_prefix(["красная планета", "красная планета"])
           == "красная планета",
           analogy.shared_prefix(["красная планета", "красная планета"]))
    expect("префикс: общее из служебных одних — пустая строка",
           analogy.shared_prefix(["в горах", "в море"]) == "",
           repr(analogy.shared_prefix(["в горах", "в море"])))


def check_hypothesis_brick() -> None:
    """Кирпичик hypothesis: признак без хвоста, честные границы.

    Какао без факта стоит в списке с кофе и чаем (значения начинаются
    с «напиток из …») — признак «напиток», а не «напиток из». Общее
    из служебных слов одних («в космосе» и «в пустоте») — признака
    нет, гипотеза не строится: честнее никакой гипотезы, чем висячей.
    """
    from agi.core import analogy
    from agi.core.state import AppState

    state = _drink_memory(AppState(ram=True))
    found = analogy.hypothesis(state.memory, "какао")
    expect("гипотеза: признак без висячего предлога",
           found == ("напиток", ["кофе", "чай"],
                     "напитки", "кофе чай какао"), str(found))

    stoppy = AppState(ram=True)
    stoppy.memory.set_fact("марс", "в космосе")
    stoppy.memory.set_fact("венера", "в пустоте")
    stoppy.memory.set_fact("планеты", "марс венера юпитер")
    expect("гипотеза: общее из служебных одних — гипотезы нет",
           analogy.hypothesis(stoppy.memory, "юпитер") is None,
           str(analogy.hypothesis(stoppy.memory, "юпитер")))

    planets = AppState(ram=True)
    planets.memory.set_fact("марс", "красная планета")
    planets.memory.set_fact("венера", "красная планета")
    planets.memory.set_fact("планеты", "марс венера юпитер")
    expect("гипотеза: пример этапа 34 прежний",
           analogy.hypothesis(planets.memory, "юпитер")
           == ("красная планета", ["марс", "венера"],
               "планеты", "марс венера юпитер"),
           str(analogy.hypothesis(planets.memory, "юпитер")))


def check_analogy_texts() -> None:
    """Тексты гипотезы с срезанным хвостом: обе формы показа.

    «Возможно, и «какао» — напиток?» (не «напиток из?» — висячий
    хвост не фраза); приглашение научить — «запомни какао = напиток …».
    """
    from agi.core import analogy
    from agi.core.state import AppState

    state = _drink_memory(AppState(ram=True))
    note = analogy.addition(state.memory, "какао")
    expect("тексты: дополнение называет признак без хвоста",
           "с признаком «напиток»." in note
           and "«запомни какао = напиток …»" in note, note)
    reply, reason, _confidence = analogy.reply(state.memory, "какао")
    expect("тексты: ответ — «возможно, напиток», не «напиток из»",
           "Возможно, и «какао» — напиток?" in reply
           and "напиток из?" not in reply, reply)
    expect("тексты: причина называет признак без хвоста",
           reason == "вывод по аналогии: «кофе» и «чай» — «напиток» "
                     "из одного списка с «какао»", reason)


def check_analogy_path() -> None:
    """Путь мышления: гипотеза о какао с признаком без хвоста.

    «что такое какао» — обратная цепочка + гипотеза «Возможно, и «какао»
    — напиток?»; «почему» называет признак целиком.
    """
    from agi.core import mind
    from agi.core.state import AppState

    state = _drink_memory(AppState(ram=True))
    reply, reason, _confidence = mind.think_with_source(
        "что такое какао", state)
    expect("путь: обратная цепочка обогащена гипотезой без хвоста",
           "Возможно, и «какао» — напиток?" in reply
           and "напиток из?" not in reply, reply)
    expect("путь: «почему» называет признак без хвоста",
           "(+ вывод по аналогии: «какао» — напиток)" in reason, reason)


def check_analogy_e2e() -> None:
    """Сквозная проверка (этап 35): признак без хвоста в живом диалоге.

    Пользователь учит напитки с общим началом «напиток из …», спрашивает
    про какао — Агни предлагает гипотезу с признаком «напиток»
    (висячий предлог срезан), честно помеченную выводом.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage35_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        talk = ("запомни кофе = напиток из зёрен\n"
                "запомни чай = напиток из листьев\n"
                "запомни напитки = кофе чай какао\n"
                "что такое какао\n"
                "выход\n")
        live = run_program(talk)
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: гипотеза с чистым признаком вживую",
               "Возможно, и «какао» — напиток?" in live.stdout
               and "напиток из?" not in live.stdout,
               live.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 35 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_trim_brick()
    check_prefix_brick()
    check_hypothesis_brick()
    check_analogy_texts()
    check_analogy_path()
    check_analogy_e2e()
