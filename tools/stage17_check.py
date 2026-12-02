"""Проверки этапа 17 (память разговора): «о чём мы говорили».

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage16_check.py. Способность этапа: Агни читает свой журнал
обратно и честно пересказывает, о чём с ним говорили, — включая
прошлые встречи (они помечены). Без фильтра — последние вопросы,
со словами («о чём мы говорили про кофе») — только вопросы со словом;
чужого слова честно «не было». Вопрос-пересказ — настоящий ответ:
слепой зоной не становится.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, mind_reply, run_program


def check_recap_unit() -> None:
    """Пересказ журнала (этап 17): вопросы пользователя списком.

    Пустой журнал — честный ответ «ни о чём не говорили». Записанные
    вопросы показываются (без учёта регистра и знаков — так работает
    нормализация), сам вопрос-пересказ себя не показывает. Ответ
    по журналу — настоящий: слепой зоной не становится.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    empty = mind_reply(state, "О чём мы говорили?")
    expect("пересказ: пустой журнал — честное «ни о чём»",
           "ни о чём не говорили" in empty, empty[-200:])
    expect("пересказ: вопрос-пересказ не становится зоной",
           state.gaps.count() == 0, str(state.gaps.count()))
    state.journal.write_user("сколько стоит кофе?")
    state.journal.write_user("какая сегодня погода")
    reply = mind_reply(state, "о чём мы говорили!!!")
    expect("пересказ: вопросы из журнала названы",
           "сколько стоит кофе" in reply and "какая сегодня погода" in reply,
           reply[-300:])
    expect("пересказ: сам вопрос себя не показывает",
           "о чём мы говорили" not in reply, reply[-300:])


def check_recap_filter() -> None:
    """Фильтр пересказа (этап 17): «о чём мы говорили про кофе».

    Показываются только вопросы со всеми словами фильтра — как у
    фильтра зон «чему научиться <слово>» (этап 14). Слова в разговоре
    не было — честное «не было» с подсказкой показать разговор целиком.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.journal.write_user("сколько стоит кофе")
    state.journal.write_user("какая сегодня погода")
    reply = mind_reply(state, "о чём мы говорили про кофе")
    expect("фильтр: вопрос со словом показан",
           "сколько стоит кофе" in reply, reply[-300:])
    expect("фильтр: чужие вопросы не показаны",
           "какая сегодня погода" not in reply, reply[-300:])
    miss = mind_reply(state, "о чём мы говорили про чай")
    expect("фильтр: чужого слова — честное «не было»",
           "не было" in miss and "сколько стоит кофе" not in miss, miss[-300:])


def check_recap_sessions() -> None:
    """Прошлые встречи помечены (этап 17): разделитель сессий в журнале.

    Вопросы до последнего разделителя «=== сессия … ===» — прошлые
    встречи, они помечаются в пересказе; вопросы текущей встречи —
    без пометки. Так Агни различает «сейчас» и «до этого».
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.journal.write_user("сколько стоит кофе")   # первая встреча
    state.journal.start_session()                    # разделитель сессий
    state.journal.write_user("какая сегодня погода")  # текущая встреча
    reply = mind_reply(state, "о чём мы говорили")
    expect("сессии: фраза прошлой встречи помечена",
           "«сколько стоит кофе» (прошлая встреча)" in reply, reply[-300:])
    expect("сессии: фраза текущей встречи без пометки",
           "«какая сегодня погода»" in reply
           and "«какая сегодня погода» (прошлая встреча)" not in reply,
           reply[-300:])


def check_recap_priority() -> None:
    """Наученное пользователем главнее журнала (этап 17): приоритет.

    Урок на фразу-вопрос отвечает раньше пересказа: последнее слово
    за пользователем (тот же порядок, что у сводки о слове, этап 15).
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.journal.write_user("о чём мы говорили")  # в журнале уже спрашивали
    state.lessons.teach("о чём мы говорили", "о наших разговорах")
    from agi.core import mind

    reply, reason, _confidence = mind.think_with_source("о чём мы говорили", state)
    expect("приоритет: урок отвечает раньше пересказа",
           reply == "о наших разговорах" and "ваш урок" in reason, reply)


def check_recap_e2e() -> None:
    """Сквозная проверка (этап 17): пересказ в живых запусках.

    Живые запуски в собственной папке данных: вопрос первой встречи
    показывается в пересказе и той же встречи, и следующей (там он
    помечен прошлой встречей — журнал долговременный), а слова,
    которого в разговоре не было, честно «не было».
    """
    import os
    import shutil
    import tempfile

    phrase = "сколько стоит квантовый кофе"
    folder = tempfile.mkdtemp(prefix="agi_recap_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        # Первая встреча: вопрос записан в журнал, пересказ его называет.
        first = run_program(phrase + "\nо чём мы говорили\nвыход\n")
        expect("пересказ: живой запуск прошёл чисто",
               first.returncode == 0, first.stderr.strip()[:200])
        expect("пересказ: вопрос этой встречи назван",
               "«{}»".format(phrase) in first.stdout, first.stdout[-400:])
        # Вторая встреча: та же фраза — уже прошлый разговор, помечена.
        second = run_program("о чём мы говорили\nвыход\n")
        expect("пересказ: прошлые встречи помнит и помечает",
               "«{}» (прошлая встреча)".format(phrase) in second.stdout,
               second.stdout[-400:])
        # Слова в разговоре не было — честное «не было».
        third = run_program("о чём мы говорили про чай\nвыход\n")
        expect("пересказ: чужого слова — честное «не было»",
               "не было" in third.stdout, third.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 17 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в main()
    добавляются только две строки — импорт и вызов.
    """
    check_recap_unit()
    check_recap_filter()
    check_recap_sessions()
    check_recap_priority()
    check_recap_e2e()
