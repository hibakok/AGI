"""Проверки этапа 24 (видимые номера в списках): «чему научиться»
и «о чём мы говорили».

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage23_check.py. Способность этапа: списки самообучения
и разговора пишут номера строк («— №1 …»), и номер адресует список —
«чему научиться N» раскрывает зону №N (№1 — самая спрашиваемая,
тот же порядок, что адресует gap_by_number), «о чём мы говорили N»
показывает N-й вопрос с конца журнала (№1 — самый свежий; глубже
списка — старее); номера живут только в списках без фильтра
(в фильтрованных они вводили бы в заблуждение); номера нет — честное
сообщение; вопрос с номером не становится слепой зоной; наученное
пользователем главнее раскрытия (урок отвечает раньше).
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, mind_reply, repl_learn, run_program


def check_zones_numbered() -> None:
    """«чему научиться» нумерует зоны (этап 24): №1 — самая спрашиваемая.

    Адресация по номеру жила с этапа 13 («чему научиться N» раскрывает
    зону, «…N = ответ» закрывает), но номеров не было видно — теперь
    список пишет «— №1 …» тем же порядком, которым адресует
    gap_by_number (Gaps.top: от частых к редким), и подсказывает приём
    адресации. Фильтр «чему научиться <слово>» номеров не пишет: N
    адресован полному списку — прецедент списка ответов (этап 23).
    """
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("сколько стоит кофе", state)
    repl_learn("где купить кофе", state)
    repl_learn("сколько стоит кофе", state)  # кофе — спрашивали чаще
    listing = commands.try_handle("чему научиться", state)
    expect("зоны: №1 — самая спрашиваемая зона",
           "— №1 сколько стоит кофе (спрашивали 2 раза)" in listing,
           listing[:200])
    expect("зоны: №2 — менее спрашиваемая ниже",
           "— №2 где купить кофе" in listing, listing[:200])
    expect("зоны: подсказка адреса номера на месте",
           "Номер — адрес зоны" in listing, listing[:300])
    filtered = commands.try_handle("чему научиться кофе", state)
    expect("зоны: фильтрованный список без номеров",
           "— №1" not in filtered and "сколько стоит кофе" in filtered,
           filtered[:200])
    # Номер из списка — рабочий адрес: «чему научиться 1» раскрывает
    # зону №1 (ту самую, что списком названа №1).
    details = commands.try_handle("чему научиться 1", state)
    expect("зоны: номер из списка — рабочий адрес",
           "Эта зона — «сколько стоит кофе»." in details, details[:200])


def check_questions_numbered() -> None:
    """«о чём мы говорили» нумерует вопросы (этап 24): №1 — самый свежий.

    Тот же прецедент, что у списка ответов (этап 23): свежий вопрос —
    №1, дальше по старению; фильтр «про …» номеров не пишет.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.journal.write_user("первый вопрос")   # старее
    state.journal.write_user("второй вопрос")  # свежее
    reply = mind_reply(state, "о чём мы говорили")
    expect("вопросы: №1 — самый свежий, №2 — старее",
           "— №1 «второй вопрос»" in reply and "— №2 «первый вопрос»" in reply,
           reply[-300:])
    filtered = mind_reply(state, "о чём мы говорили про первый")
    expect("вопросы: фильтрованный список без номеров",
           "— №1" not in filtered and "«первый вопрос»" in filtered,
           filtered[-300:])


def check_question_reveal() -> None:
    """«о чём мы говорили N» показывает N-й вопрос с конца (этап 24).

    Список показывает последние SHOWN вопросов; номер заглядывает
    глубже — N-й вопрос с конца журнала (чем больше N, тем старее),
    как у ответов (этап 23).
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    for phrase in ("вопрос один", "вопрос два", "вопрос три",
                   "вопрос четыре", "вопрос пять", "вопрос шесть"):
        state.journal.write_user(phrase)
    reveal = mind_reply(state, "о чём мы говорили 2")
    expect("вопросы: №2 — второй вопрос с конца",
           "Ваш вопрос №2" in reveal and "«вопрос пять»" in reveal,
           reveal[-200:])
    deep = mind_reply(state, "о чём мы говорили 6")
    expect("вопросы: номер глубже списка — самый старый",
           "Ваш вопрос №6" in deep and "«вопрос один»" in deep, deep[-200:])


def check_question_reveal_honest() -> None:
    """Номера нет — честное сообщение (этап 24).

    «о чём мы говорили 9» при шести вопросах — честное «нет» с подсказкой
    вернуться к списку; ноль — тоже нет номера. Вопрос с номером —
    настоящий ответ: слепой зоной не становится.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.journal.write_user("вопрос")
    miss = mind_reply(state, "о чём мы говорили 9")
    expect("вопросы: номера нет — честное сообщение",
           "Вопроса с номером 9 в моём журнале нет" in miss, miss[-200:])
    zero = mind_reply(state, "о чём мы говорили 0")
    expect("вопросы: ноль — тоже нет номера",
           "Вопроса с номером 0 в моём журнале нет" in zero, zero[-200:])
    expect("вопросы: вопрос с номером не становится зоной",
           state.gaps.count() == 0, str(state.gaps.count()))


def check_question_reveal_sessions() -> None:
    """Прошлая встреча помечена и в раскрытии вопроса (этап 24).

    Полная честность непрерывности, что у списка и у раскрытия ответов:
    вопрос до разделителя сессий — «(прошлая встреча)», текущий — без
    пометки.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.journal.write_user("старый вопрос")    # прошлая встреча
    state.journal.start_session()                # разделитель сессий
    state.journal.write_user("новый вопрос")    # текущая встреча
    past = mind_reply(state, "о чём мы говорили 2")
    expect("вопросы: прошлый вопрос помечен в раскрытии",
           "Ваш вопрос №2 (прошлая встреча)" in past
           and "«старый вопрос»" in past, past[-200:])
    current = mind_reply(state, "о чём мы говорили 1")
    expect("вопросы: текущий вопрос в раскрытии без пометки",
           "Ваш вопрос №1:" in current
           and "(прошлая встреча)" not in current, current[-200:])


def check_question_reveal_priority() -> None:
    """Урок главнее раскрытия вопроса (этап 24): приоритет как у списка.

    Наученное пользователем отвечает раньше памяти разговора — тот же
    порядок, что у пересказа и раскрытия ответов (этапы 17 и 23):
    последнее слово за пользователем.
    """
    from agi.core.state import AppState
    from agi.core import mind

    state = AppState(ram=True)
    state.journal.write_user("старый вопрос")
    state.lessons.teach("о чём мы говорили 1", "своё")
    reply, reason, _confidence = mind.think_with_source("о чём мы говорили 1", state)
    expect("приоритет: урок отвечает раньше раскрытия вопроса",
           reply == "своё" and "ваш урок" in reason, reply)


def check_numbers_e2e() -> None:
    """Сквозная проверка (этап 24): номера в живом запуске.

    Живой запуск в собственной папке данных: две фразы без ответа
    становятся зонами — «чему научиться» показывает их с номерами
    (при равных счётчиках свежая зона выше: №1 — последняя), а «о чём
    мы говорили 2» раскрывает вопрос №2 с конца журнала (№1 — команда
    «чему научиться», она тоже реплика журнала).
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage24_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        run = run_program("сколько стоит кофе\nабракадабра\nчему научиться\n"
                          "о чём мы говорили 2\nвыход\n")
        expect("номера: живой запуск прошёл чисто",
               run.returncode == 0, run.stderr.strip()[:200])
        expect("зоны: живой список с номерами",
               "— №1 абракадабра" in run.stdout, run.stdout[-500:])
        expect("вопросы: живое раскрытие назвало номер",
               "Ваш вопрос №2" in run.stdout, run.stdout[-500:])
        expect("вопросы: живое раскрытие показало вопрос",
               "«абракадабра»" in run.stdout, run.stdout[-500:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 24 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в main()
    добавляются только две строки — импорт и вызов.
    """
    check_zones_numbered()
    check_questions_numbered()
    check_question_reveal()
    check_question_reveal_honest()
    check_question_reveal_sessions()
    check_question_reveal_priority()
    check_numbers_e2e()
