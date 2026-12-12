# -*- coding: utf-8 -*-
"""Проверки этапа 237 (урок ждущей зоны).

Ревизия 41 «Критического разбора» (по коду и живой пробе ДО правки):
главный контур обучения рвётся на ПЕРВОМ уроке новой связи. Живая
проба ДО правки: спросил («акула дышит чем» — зона, программа зовёт
«скажите мне правильный ответ, и я его выучу») → научил («акула
дышит жабрами») → фраза падала в запасной отказ и НЕ ПИСАЛАСЬ
никуда (stated требует «это»/тире, relationlisten кладёт фразу
в кандидаты: связь «дышит» рождается повтором структуры ДВУМЯ
фразами) → повтор вопроса получал ТО ЖЕ «нечего ответить».
Обещание «скажите ответ — выучю» было невыполнимо для всякой новой
связи — прямое попрание требований 2–3 цели. Закрыто НОВЫМ
кирпичиком agi/core/zonelesson.py: пара «вопрос зоны + урок» рождает
связь, знание пишется, зона закрывается, повтор вопроса отвечает
знанием.

Что проверяется (живыми пробами по коду):

1. ГЛАВНЫЙ ПУТЬ: вопрос (зона) → урок → повтор вопроса — знание
   «из разговора», не запасной отказ;
2. ЗОНА ЗАКРЫЛАСЬ: вопрос уходит из слепых зон, урок зоны не
   становится зоной сам (у него есть ответ);
3. СВЯЗЬ РОДИЛАСЬ ПАРОЙ: склад связей знает «дышит» после урока;
4. ЧЕСТНО ДО УРОКА: без ждущей зоны уроком не становится (фраза
   идёт обычным путём — кандидат связей, как раньше);
5. ЧУЖАЯ ГОЛОВА: урок с другой головой («тритон дышит кожей» при
   зоне «акула…») — не урок для чужой зоны, выдумки нет;
6. ЗОНА БЕЗ ВОПРОСА — НЕ ПАРА: зона-не-вопрос («акула дышит
   жабрами» сама — обычная зона) урока не ждёт;
7. ХВОСТ ПУСТ — НЕТ УРОКА: урок из одних служебных слов правды
   не несёт;
8. ВОПРОС-НЕ-УРОК: встречный вопрос («а что дышит жабрами»)
   уроком не становится;
9. ЛУЧШАЯ ЗОНА: при двух ждущих головах берётся спрашиваемая чаще
   (горячая), развязка честная и детерминированная;
10. ИЗВЕСТНАЯ СВЯЗЬ — ПУТЬ ПРЕЖНИЙ: когда связь уже выучена
    (повтор структуры), урок пишется прежней дорогой relationlisten
    (текст «повторилась в двух ваших фразах»), а не уроком зоны;
11. ПЕРЕЖИВАЕТ ПЕРЕЗАПУСК: живой запуск — вопрос, урок, выход;
    новый запуск — вопрос отвечает знанием;
12. ЖИВАЯ ПРОГРАММА: настоящий запуск — вопрос, урок, повтор:
    повтор отвечает знанием, «статус» жив.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, flat, run_program  # noqa: E402


def _fresh():
    """Состояние с одной ждущей зоной вопроса (живой оборот)."""
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl.turn("акула дышит чем", state)
    return state


def check_main_path() -> None:
    """Главный путь: урок пишет знание, повтор вопроса — знание."""
    from agi.console import repl

    state = _fresh()
    lesson = repl.turn("акула дышит жабрами", state)
    expect("237: урок зоны услышан и признан",
           "«акула» — дышит — «жабрами»" in lesson
           and "вывод, не факт" in lesson,
           lesson[:160])
    again = repl.turn("акула дышит чем", state)
    expect("237: повтор вопроса отвечает ЗНАНИЕМ "
           "(ДО правки: то же «нечего ответить»)",
           "«акула» — дышит — «жабрами»" in again
           and "из разговора" in again,
           again[:160])


def check_zone_closed() -> None:
    """Зона закрылась уроком; сам урок зоной не становится."""
    from agi.console import repl

    state = _fresh()
    repl.turn("акула дышит жабрами", state)
    zones = [item[0] for item in state.gaps.items()]
    expect("237: зона вопроса закрыта уроком",
           "акула дышит чем" not in zones, str(zones[:4]))
    expect("237: урок не стал зоной (у него есть ответ)",
           "акула дышит жабрами" not in zones, str(zones[:4]))


def check_relation_born() -> None:
    """Связь родилась парой «вопрос + урок»: склад знает её."""
    from agi.console import repl
    from agi.core import relationlisten

    state = _fresh()
    repl.turn("акула дышит жабрами", state)
    learned = relationlisten.parse_known(
        "кит дышит жабрами".split(), state.relations)
    expect("237: связь «дышит» родилась из пары вопрос-урок",
           learned is not None and learned[1] == ("дышит",),
           str(learned))


def check_no_zone_no_lesson() -> None:
    """Без ждущей зоны уроком фраза не становится (путь прежний)."""
    from agi.console import repl
    from agi.core import zonelesson
    from agi.core.state import AppState

    state = AppState(ram=True)
    answer = repl.turn("акула дышит жабрами", state)
    expect("237: без зоны — не урок (обычный путь, кандидат связей)",
           zonelesson.heard("акула дышит жабрами", state) is None
           and "урок для вашего вопроса" not in answer,
           answer[:100])
    expect("237: фраза без зоны — кандидат связей, как раньше",
           "акула дышит жабрами" in state.relations.candidates(),
           str(state.relations.candidates()[:3]))


def check_foreign_head() -> None:
    """Чужая голова — не урок: выдумки для чужой зоны нет."""
    from agi.console import repl
    from agi.core import zonelesson

    state = _fresh()
    expect("237: чужая голова — не урок для зоны",
           zonelesson.heard("тритон дышит кожей", state) is None,
           "not None")
    zones = [item[0] for item in state.gaps.items()]
    expect("237: зона живёт после чужой головы",
           "акула дышит чем" in zones, str(zones[:4]))


def check_zone_not_question() -> None:
    """Зона-не-вопрос урока не ждёт: пары нет."""
    from agi.console import repl
    from agi.core import zonelesson
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl.turn("акула дышит жабрами", state)  # зона-высказывание
    zones = [item[0] for item in state.gaps.items()]
    expect("237: зона-высказывание родилась (без вопросного слова)",
           zones == ["акула дышит жабрами"], str(zones[:3]))
    expect("237: зона без вопросного слова — урока не ждёт",
           zonelesson.heard("акула дышит жабрами быстро", state)
           is None,
           "not None")


def check_tail_meaningful() -> None:
    """Хвост из служебных слов — не правда, урока нет."""
    from agi.core import zonelesson

    state = _fresh()
    expect("237: хвост пуст — не урок",
           zonelesson.heard("акула дышит", state) is None,
           "not None")
    expect("237: хвост из служебных — не урок",
           zonelesson.heard("акула дышит и", state) is None,
           "not None")


def check_question_not_lesson() -> None:
    """Встречный вопрос уроком не становится."""
    from agi.core import zonelesson

    state = _fresh()
    expect("237: вопрос — не урок",
           zonelesson.heard("а что дышит жабрами", state) is None,
           "not None")


def check_hottest_zone() -> None:
    """Две ждущие головы — берётся спрашиваемая чаще."""
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl.turn("акула дышит чем", state)    # холодная зона (1 раз)
    repl.turn("акула дышит где", state)    # горячая зона
    repl.turn("акула дышит где", state)
    lesson = repl.turn("акула дышит жабрами", state)
    expect("237: урок достался горячей зоне (спрашиваемой чаще)",
           "вопрос «акула дышит где»" in lesson,
           lesson[:160])


def check_known_relation_path() -> None:
    """Известная связь — прежний путь relationlisten, не урок зоны."""
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    for phrase in ("акула дышит жабрами",
                   "тритон дышит кожей"):
        repl.turn(phrase, state)           # связь «дышит» рождена повтором
    before = repl.turn("окунь дышит чем", state)  # зона своей рыбы
    lesson = repl.turn("окунь дышит жабрами", state)
    expect("237: ДО урока — запасной путь (знания нет)",
           "из разговора" not in before[:60], before[:80])
    expect("237: известная связь — путь прежний, не урок зоны",
           "«окунь» — дышит — «жабрами»" in lesson
           and "урок для вашего вопроса" not in lesson,
           lesson[:140])


def check_live_restart() -> None:
    """Живая программа: урок переживает перезапуск."""
    import os
    import shutil

    from checklib import isolated_data_dir

    saved = os.environ.get("AGI_DATA")
    folder = isolated_data_dir()
    try:
        first = run_program(
            "акула дышит чем\n"
            "акула дышит жабрами\n"
            "выход\n")
        second = run_program(
            "акула дышит чем\n"
            "выход\n")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
    expect("237: живой запуск — урок признан",
           "«акула» — дышит — «жабрами»" in flat(first.stdout),
           flat(first.stdout)[:200])
    expect("237: перезапуск — вопрос отвечает знанием урока",
           "«акула» — дышит — «жабрами»" in flat(second.stdout)
           and "из разговора" in flat(second.stdout),
           flat(second.stdout)[:200])


def check_live() -> None:
    """Живая программа: вопрос, урок, повтор, статус — всё живо."""
    import os
    import shutil

    from checklib import isolated_data_dir

    saved = os.environ.get("AGI_DATA")
    folder = isolated_data_dir()
    try:
        result = run_program(
            "акула дышит чем\n"
            "акула дышит жабрами\n"
            "акула дышит чем\n"
            "статус\n"
            "выход\n")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
    text = flat(result.stdout)
    expect("237: живой запуск — урок услышан",
           "«акула» — дышит — «жабрами»" in text, text[:200])
    expect("237: живой запуск — повтор вопроса отвечает знанием",
           text.count("«акула» — дышит — «жабрами»") >= 2,
           text[-400:])
    expect("237: живой запуск — статус жив (падения нет)",
           "Состояние:" in text, text[-200:])


CHECKS = (
    check_main_path,
    check_zone_closed,
    check_relation_born,
    check_no_zone_no_lesson,
    check_foreign_head,
    check_zone_not_question,
    check_tail_meaningful,
    check_question_not_lesson,
    check_hottest_zone,
    check_known_relation_path,
    check_live_restart,
    check_live,
)


def run_all() -> None:
    """Все проверки этапа 237 (запускается из selfcheck)."""
    for check in CHECKS:
        check()
