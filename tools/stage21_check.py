"""Проверки этапа 21 (самооценка надёжности 2): доля надёжности.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage20_check.py. Способность этапа: строка качества ответов
встречи (этап 19 — «уверен N, скорее уверен M, не уверен K») получает
честную долю — процент уверенных ответов от всех ответов встречи
(«— надёжность 33%»). Кирпичик commands._reliability_part; строку
собирает _confidence_line, поэтому «статус» и «дневник» показывают
долю сразу в обоих местах. Честность: до первого ответа доля не
появляется вовсе (не 0%), в долю засчитывается только «уверен».
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, repl_learn, run_program


def check_reliability_unit() -> None:
    """Доля надёжности (этап 21): честный процент уверенных ответов.

    Без ответов строки доли нет вовсе (честно, а не «0%»). Один
    уверенный ответ из трёх — «надёжность 33%»; «статус» и «дневник»
    показывают одну и ту же строку качества с долей.
    """
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    empty = commands.try_handle("дневник", state)
    expect("доля: без ответов доли нет вовсе",
           "надёжность" not in empty, empty[-200:])
    state.memory.set_fact("кофе", "напиток")
    repl_learn("что такое кофе", state)       # факт — уверен
    # Этап 177 (гигиена фикстуры): незнакомые фразы без общей
    # СЕРЕДИНЫ — «триста тридцать три» + «триста тридцать четыре»
    # теперь выучиваются связью «тридцать» (повтор структуры,
    # relationlisten) и отвечают «скорее уверен»; проверка доли —
    # про счёт уверенности, а не про фразу, поэтому материал —
    # несвязанные фразы.
    repl_learn("триста тридцать три", state)  # незнакомая фраза — не уверен
    repl_learn("мышь танцует вальс", state)   # незнакомая фраза — не уверен
    diary = commands.try_handle("дневник", state)
    expect("доля: 1 уверенный из 3 — «надёжность 33%»",
           "уверен 1, скорее уверен 0, не уверен 2 — надёжность 33%" in diary,
           diary[-300:])
    status = commands.try_handle("статус", state)
    expect("доля: «статус» показывает ту же долю",
           "надёжность 33%" in status, status[-300:])


def check_reliability_grows() -> None:
    """Доля растёт с ответами (этап 21): все ответы уверены — 100%.

    Доля — от всех ответов встречи: два уверенных ответа без остальных
    уровней дают честные 100%, доля не «залипает» на первом значении.
    """
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("кофе", "напиток")
    repl_learn("что такое кофе", state)
    repl_learn("что такое кофе", state)
    diary = commands.try_handle("дневник", state)
    expect("доля: все ответы уверены — «надёжность 100%»",
           "уверен 2, скорее уверен 0, не уверен 0 — надёжность 100%" in diary,
           diary[-300:])
    repl_learn("триста тридцать три", state)  # незнакомая фраза — не уверен
    diary = commands.try_handle("дневник", state)
    expect("доля: доля пересчитывается с каждым ответом",
           "уверен 2, скорее уверен 0, не уверен 1 — надёжность 67%" in diary,
           diary[-300:])


def check_reliability_e2e() -> None:
    """Сквозная проверка (этап 21): доля в живых запусках.

    Живой запуск в собственной папке данных: команда «научи» — уверенный
    ответ, две незнакомые фразы — «не уверен»; «дневник» показывает
    строку качества с долей 33% (1 уверенный из 3 ответов встречи).
    Этап 177 (гигиена фикстуры): незнакомые фразы без общей середины —
    повтор структуры выучивался бы связью («тридцать», relationlisten).
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage21_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        run = run_program("научи доброе утро = Здравствуй!\n"
                         "триста тридцать три\n"
                         "мышь танцует вальс\n"
                         "дневник\n"
                         "выход\n")
        expect("доля: живой запуск прошёл чисто",
               run.returncode == 0, run.stderr.strip()[:200])
        expect("доля: «дневник» вживую показывает долю (33%)",
               "качество моих ответов: уверен 1, скорее уверен 0, "
               "не уверен 2 — надёжность 33%" in run.stdout,
               run.stdout[-500:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 21 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в main()
    добавляются только две строки — импорт и вызов.
    """
    check_reliability_unit()
    check_reliability_grows()
    check_reliability_e2e()
