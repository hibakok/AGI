#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 242: репетиция знаний новыми порядками.

Столп «Открытый автономный опыт» (docs/части/Глобальные_планы_8.md,
ревизия 36 разбора, шаг 1): рост между встречами насыщается —
требование 6 цели («саморазвитие без человека») между встречами
растёт только разговором. Репетиция — второй механизм роста без
человека: знание, уже живущее в памяти, перечитывается субстрату
НОВЫМИ ПОРЯДКАМИ слов (обратный порядок — зеркало двупоряденной
живой речи, урок этапа 241).

Живая проба ДО кода (tools/probe242_rehearsal.py) нашла разрыв
(знание одного урока — тупик порождения: у последнего слова нет
продолжений вовсе, обратный порядок 0 из 2 против прямого 2 из 2)
и отвергла кандидат плана «изоляция потока знаком» (знак плодит
параллельный словарь дублей, публичный прогноз не растёт) —
репетиция кормит теми же публичными словами, порция каждого факта
своим пустым хвостом (без чужих швов).

Что проверяется (живыми пробами ПОСЛЕ правки, по коду):

1. ТИШИНА БЕЗ ЗНАНИЙ: свежая память — репетиции нет (None),
   свежая программа не врёт «я репетировала»;
1а. ФАЙЛОВОЕ ЗНАНИЕ ПРОПУСКАЕТСЯ: у него своя дорога корма
   (этапы 195–206); репетиция разговорного знания и выводов
   не прыгает вперёд этой дороги (урон живой проверки этапа 199);
2. РОСТ ПОСЛЕ ЗНАНИЯ: живой урок (вопрос + урок обратной зоны,
   этап 241) — репетиция возвращает строку с числами, тупик снят
   (у последнего слова знания появились продолжения — foresee
   видит обратный порядок);
3. ТИХАЯ УЧЁБА: счётчики живой меры (реплик/прогнозов/попаданий)
   репетиция не трогает; память не пишет (version не растёт);
4. ТОЛЬКО НОВОСТИ: вторая репетиция той же памяти — тишина
   (рост уже показан, баннер не шумит);
5. ПОТОЛОК: 100 фактов — репетиция честна числом 64 (REHEARSAL_CAP);
6. ДЕТЕРМИНИЗМ: две одинаковые памяти — одинаковые строки;
7. БЕЗ ЧУЖИХ ШВОВ: два знания — пары только внутри факта
   (последнее слово факта продолжений не получает);
8. ЖИВАЯ ПРОГРАММА: настоящий запуск (run_program) — встреча
   с уроком, перезапуск — баннер называет репетицию; третья
   встреча — тишина (новостей нет).
"""
from __future__ import annotations

from checklib import expect, flat, run_program  # noqa: E402


def _fed():
    """Состояние живого диалога с выученным знанием (с нуля)."""
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl.turn("чем дышит кит", state)
    repl.turn("кит дышит лёгкими", state)
    return state


def check_silence() -> None:
    """Свежая память: репетиции нет — честная тишина."""
    from agi.core import rehearse
    from agi.core.state import AppState

    state = AppState(ram=True)
    line = rehearse.rehearse(state)
    expect("242: свежая память — репетиция молчит", line is None,
           str(line))


def check_file_knowledge_skipped() -> None:
    """Файловое знание не репетируется (урок живой проверки 199).

    У файлового знания своя дорога корма (этапы 195–206: книги,
    таблицы и структуры кормят ученика порциями с закладками);
    репетиция разговорного знания и выводов не прыгает вперёд
    этой дороги — иначе (живой урок проверки этапа 199, книга
    с шумовыми фактами) знакомость хвостовых шумовых слов растёт
    и мост интуиции обхода графа тонет в репетированном шуме.
    """
    from agi.core import factkind, rehearse
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("кит дышит лёгкими", "лёгкими",
                          factkind.TEXT)
    state.memory.set_fact("москва это столица", "столица",
                          factkind.file_kind("книга.txt"))
    expect("242: файловое знание — репетиция молчит",
           not rehearse.lines(state)
           and rehearse.rehearse(state) is None,
           str(rehearse.lines(state)))


def check_growth() -> None:
    """Живой урок: репетиция растит обратный порядок, тупик снят."""
    from agi.core import rehearse

    state = _fed()
    line = rehearse.rehearse(state)
    expect("242: репетиция возвращает строку роста",
           line is not None and "новыми порядками" in line
           and "1 факт" in line,
           str(line))
    # Тупик порождения снят: у «лёгкими» (последнее слово знания)
    # появились продолжения — обратный порядок предсказуем.
    guess = state.embed.foresee(["лёгкими"])
    expect("242: тупик снят — «лёгкими» продолжается",
           "дышит" in guess or "кит" in guess, str(guess))


def check_quiet() -> None:
    """Тихая учёба: живая мера и память репетицией не тронуты."""
    from agi.core import rehearse

    state = _fed()
    total = state.embed.total()
    tried = state.embed.tried()
    hits = state.embed.hits()
    version = state.memory.version
    rehearse.rehearse(state)
    expect("242: счётчики живой меры не тронуты",
           state.embed.total() == total
           and state.embed.tried() == tried
           and state.embed.hits() == hits,
           "реплик {}/{} прогнозов {}/{} попаданий {}/{}".format(
               state.embed.total(), total, state.embed.tried(), tried,
               state.embed.hits(), hits))
    expect("242: память репетицией не пишется",
           state.memory.version == version,
           "версия {} -> {}".format(version, state.memory.version))


def check_news_only() -> None:
    """Вторая репетиция той же памяти — тишина (только новости)."""
    from agi.core import rehearse

    state = _fed()
    first = rehearse.rehearse(state)
    second = rehearse.rehearse(state)
    expect("242: первая репетиция — новость, вторая — тишина",
           first is not None and second is None,
           "первая: {}; вторая: {}".format(first, second))


def check_cap() -> None:
    """Потолок фактов одной репетиции честен числом (64 из 100)."""
    from agi.core import factkind, rehearse
    from agi.core.state import AppState

    state = AppState(ram=True)
    for index in range(100):
        key = "знание{} это предмет{}".format(index, index)
        state.memory.set_fact(key, "предмет{}".format(index),
                              factkind.TALK)
    line = rehearse.rehearse(state)
    expect("242: потолок репетиции — 64 факта из 100",
           line is not None and "64 факта" in line, str(line))


def check_determinism() -> None:
    """Две одинаковые памяти — одинаковая строка репетиции."""
    from agi.core import factkind, rehearse
    from agi.core.state import AppState

    def _built():
        state = AppState(ram=True)
        state.memory.set_fact("кит дышит лёгкими", "лёгкими",
                              factkind.TALK)
        state.memory.set_fact("москва это столица", "столица",
                              factkind.TALK)
        return state

    first = rehearse.rehearse(_built())
    second = rehearse.rehearse(_built())
    expect("242: одинаковая память — одинаковая репетиция",
           first is not None and first == second,
           "«{}» / «{}»".format(first, second))


def check_no_seam() -> None:
    """Порции своим пустым хвостом: чужих швов между фактами нет."""
    from agi.core import factkind, rehearse
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("кит дышит лёгкими", "лёгкими",
                          factkind.TALK)
    state.memory.set_fact("москва это столица", "столица",
                          factkind.TALK)
    rehearse.rehearse(state)
    follows = state.embed._follows
    # Последние слова обратных порций ([лёгкими, дышит, кит] и
    # [столица, москва]) продолжений получать не должны: шов алфавит-
    # ного порядка фактов — выдумка; головы порций продолжаются
    # ВНУТРИ своего факта (столица → москва) — это не шов.
    expect("242: последнее слово обратной порции без продолжений",
           not follows.get("кит") and not follows.get("москва"),
           "кит -> {}, москва -> {}".format(follows.get("кит"),
                                            follows.get("москва")))
    expect("242: чужих швов между фактами нет",
           "москва" not in follows.get("лёгкими", {})
           and "столица" not in follows.get("дышит", {})
           and "кит" not in follows.get("москва", {}),
           str(sorted(follows)))


def check_live() -> None:
    """Живая программа: урок переживает перезапуск репетицией в баннере.

    Три настоящих запуска в одной папке данных (AGI_DATA): встреча
    с уроком обратной зоны → перезапуск — баннер называет репетицию
    → третья встреча — тишина (новостей нет, баннер не шумит).
    Живой запуск не трогает данные пользователя и не зависит от
    прошлых прогонов.
    """
    import os
    import shutil

    from checklib import isolated_data_dir

    saved = os.environ.get("AGI_DATA")
    folder = isolated_data_dir()
    try:
        teach = "\n".join(["чем дышит кит", "кит дышит лёгкими",
                           "выход"]) + "\n"
        first = run_program(teach)
        second = run_program("выход\n")
        third = run_program("выход\n")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
    text_first = flat(first.stdout or "")
    text_second = flat(second.stdout or "")
    text_third = flat(third.stdout or "")
    expect("242: живой запуск — первая встреча без репетиции",
           "новыми порядками" not in text_first
           and "Услышал и запомнил урок" in text_first,
           text_first[:200])
    expect("242: живой запуск — перезапуск назвал репетицию",
           "новыми порядками" in text_second
           and "прогноз обратного порядка" in text_second,
           text_second[:300])
    expect("242: живой запуск — третья встреча молчит (новостей нет)",
           "новыми порядками" not in text_third,
           text_third[:200])


def run_all() -> None:
    """Все проверки этапа 242 (запускается из selfcheck)."""
    check_silence()
    check_file_knowledge_skipped()
    check_growth()
    check_quiet()
    check_news_only()
    check_cap()
    check_determinism()
    check_no_seam()
    check_live()


if __name__ == "__main__":
    run_all()
