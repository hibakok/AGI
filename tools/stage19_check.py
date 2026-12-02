"""Проверки этапа 19 (самооценка надёжности): качество ответов.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage18_check.py. Способность этапа: каждый ответ Агни считается
по уровню уверенности («уверен» / «скорее уверен» / «не уверен») —
одним кирпичиком repl.note_answer (единый путь живой реплики
и проверок). «Статус» и «дневник» показывают строку качества:
Агни видит, насколько он уверен в ответах этой встречи, — самооценка
надёжности. Команды — тоже ответы: их уверенность честно считается.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, repl_learn, run_program


def check_confidence_unit() -> None:
    """Счётчики уверенности (этап 19): каждый ответ считается по уровню.

    Живой путь фразы (repl_learn = repl.note_answer): факт — «уверен»,
    урок с опечаткой — «скорее уверен», незнакомая фраза — «не уверен».
    «Дневник» и «статус» показывают строку качества; до ответов она
    честно нулевая. Последний ответ помнится для «почему».
    """
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    empty = commands.try_handle("дневник", state)
    expect("уверенность: без ответов строка честно нулевая",
           "уверен 0, скорее уверен 0, не уверен 0" in empty, empty[-200:])
    state.memory.set_fact("кофе", "напиток")
    state.lessons.teach("доброе утро", "Здравствуй!")
    repl_learn("что такое кофе", state)       # факт — уверен
    repl_learn("доброе утроо", state)         # опечатка — скорее уверен
    repl_learn("триста тридцать три", state)  # незнакомая фраза — не уверен
    expect("уверенность: факт посчитан «уверен»",
           state.counters.value("уверен") == 1,
           str(state.counters.value("уверен")))
    expect("уверенность: опечатка посчитана «скорее уверен»",
           state.counters.value("скорее уверен") == 1,
           str(state.counters.value("скорее уверен")))
    expect("уверенность: незнакомая фраза посчитана «не уверен»",
           state.counters.value("не уверен") == 1,
           str(state.counters.value("не уверен")))
    expect("уверенность: последний ответ помнится для «почему»",
           state.last_reason is not None
           and state.last_confidence == "не уверен",
           str(state.last_confidence))
    diary = commands.try_handle("дневник", state)
    expect("уверенность: «дневник» показывает качество ответов",
           "уверен 1, скорее уверен 1, не уверен 1" in diary, diary[-400:])
    status = commands.try_handle("статус", state)
    expect("уверенность: «статус» показывает качество ответов",
           "уверен 1, скорее уверен 1, не уверен 1" in status,
           status[-400:])


def check_confidence_grows() -> None:
    """Счётчики растут с ответами (этап 19): повтор — уже два.

    Самооценка копится за всю встречу: второй уверенный ответ —
    счётчик «уверен» 2, а не новый счётчик.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("кофе", "напиток")
    repl_learn("что такое кофе", state)
    repl_learn("что такое кофе", state)
    expect("уверенность: счётчик растёт с ответами",
           state.counters.value("уверен") == 2,
           str(state.counters.value("уверен")))


def check_confidence_e2e() -> None:
    """Сквозная проверка (этап 19): самооценка в живых запусках.

    Живой запуск в собственной папке данных: команда «научи» — уверенный
    ответ, опечатка — «скорее уверен», незнакомая фраза — «не уверен».
    «Статус» показывает строку в момент вопроса (1/1/1), а «дневник» —
    уже с учётом собственного ответа «статуса» (2/1/1): каждый ответ
    честно считается, включая ответы о себе.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage19_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        run = run_program("научи доброе утро = Здравствуй!\n"
                          "доброе утроо\n"
                          "триста тридцать три\n"
                          "статус\n"
                          "дневник\n"
                          "выход\n")
        expect("уверенность: живой запуск прошёл чисто",
               run.returncode == 0, run.stderr.strip()[:200])
        expect("уверенность: «статус» вживую показывает качество (1/1/1)",
               "качество моих ответов: уверен 1, скорее уверен 1, "
               "не уверен 1" in run.stdout, run.stdout[-500:])
        expect("уверенность: «дневник» считает и ответ «статуса» (2/1/1)",
               "качество моих ответов: уверен 2, скорее уверен 1, "
               "не уверен 1" in run.stdout, run.stdout[-500:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 19 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в main()
    добавляются только две строки — импорт и вызов.
    """
    check_confidence_unit()
    check_confidence_grows()
    check_confidence_e2e()
