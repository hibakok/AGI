"""Проверки этапа 18 (память разговора 2): ответы, обороты, темы.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage17_check.py. Способности этапа: Агни помнит собственные
ответы («что ты ответил [про кофе]» — честные цитаты с пометкой
прошлых встреч и честным обрезанием длинных цитат), вопрос о разговоре
узнаётся по новым оборотам-синонимам и словам-заполнителям («на чём
мы остановились», «а о чём мы говорили», «Помнишь, о чём мы говорили»)
и Агни видит разговор целиком — «о чём мы говорили больше всего»
называет темы по частотам вопросов (одна — два вопроса, мета-слова
разговора темами не считаются).
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, mind_reply, run_program


def check_answers_unit() -> None:
    """Пересказ собственных ответов (этап 18): «что ты ответил».

    Пустой журнал — честное «ничего не отвечал». Записанные ответы
    цитируются дословно (с учётом прошлых встреч), фильтр оставляет
    только подходящие, чужого слова — честное «не отвечал». Вопрос
    об ответах — настоящий ответ: слепой зоной не становится.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    empty = mind_reply(state, "что ты ответил")
    expect("ответы: пустой журнал — честное «не отвечал»",
           "не отвечал" in empty, empty[-200:])
    expect("ответы: вопрос об ответах не становится зоной",
           state.gaps.count() == 0, str(state.gaps.count()))
    state.journal.write_agent("беру зонт")
    state.journal.write_agent("довольный день")
    reply = mind_reply(state, "что ты ответил!!!")
    expect("ответы: собственные цитаты названы",
           "«беру зонт»" in reply and "«довольный день»" in reply,
           reply[-300:])
    filtered = mind_reply(state, "что ты ответил про зонт")
    expect("ответы: фильтр оставляет только подходящее",
           "беру зонт" in filtered and "довольный день" not in filtered,
           filtered[-300:])
    miss = mind_reply(state, "что ты ответил про кофе")
    expect("ответы: чужого слова — честное «не отвечал»",
           "не отвечал" in miss, miss[-200:])


def check_answers_sessions() -> None:
    """Прошлые встречи помечены и в ответах (этап 18): сторона «А: ».

    Ответ до разделителя сессий — прошлая встреча, после — текущая:
    так же, как у вопросов (tools/stage17_check.py), но для собственных
    ответов Агни.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.journal.write_agent("первый ответ")   # прошлая встреча
    state.journal.start_session()               # разделитель сессий
    state.journal.write_agent("второй ответ")    # текущая встреча
    reply = mind_reply(state, "что ты ответил")
    expect("ответы: прошлая встреча помечена",
           "«первый ответ» (прошлая встреча)" in reply, reply[-300:])
    expect("ответы: текущая без пометки",
           "«второй ответ»" in reply
           and "«второй ответ» (прошлая встреча)" not in reply,
           reply[-300:])


def check_answers_quote() -> None:
    """Длинная цитата укорочена (этап 18): честное «…» вместо простыни.

    Ответы в журнале бывают длинными (карта знания — десятки строк
    одной строкой журнала): пересказ показывает цитату до MAX_QUOTE
    символов, обрезка помечается многоточием. Этап 23 нумерует строки
    списка («— №1 …») — поиск строки идёт по «— №», потолок учитывает
    префикс с номером.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    long_reply = "слово " * 40  # 200 символов — длиннее потолка цитаты
    state.journal.write_agent(long_reply)
    reply = mind_reply(state, "что ты ответил")
    quote_lines = [line for line in reply.splitlines()
                   if line.startswith("— №")]
    expect("цитата: укорочена с честным «…»",
           len(quote_lines) == 1 and "…»" in quote_lines[0],
           quote_lines[0][-100:] if quote_lines else reply)
    expect("цитата: не длиннее потолка с хвостом",
           len(quote_lines[0]) <= 84, str(len(quote_lines[0])))
    expect("цитата: укороченную разворачивает номер (этап 23)",
           "«что ты ответил N» покажет ответ" in reply, reply[-200:])


def check_recap_phrases() -> None:
    """Обороты-синонимы и слова-заполнители (этап 18): тот же вопрос.

    «на чём мы остановились» — вопрос о разговоре, как «о чём мы
    говорили»; «а»/«ну»/«Помнишь» в начале не мешают узнать вопрос
    (нормализация уже убрала запятую). Регресс: классический оборот
    работает как раньше.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.journal.write_user("сколько стоит кофе")
    for question in ("на чём мы остановились",
                     "на чём остановились",
                     "а о чём мы говорили",
                     "ну на чём мы остановились",
                     "Помнишь, о чём мы говорили?",
                     "о чём мы говорили"):
        reply = mind_reply(state, question)
        expect("обороты: «{}» узнаёт разговор".format(question),
               "«сколько стоит кофе»" in reply, reply[-200:])


def check_topics_unit() -> None:
    """Темы разговора (этап 18): «о чём мы говорили больше всего».

    Частые слова вопросов — темы сверху вниз с числом вопросов;
    один вопрос считает слово один раз. Пустой журнал — честное
    «ни о чём не говорили». Вопрос о темах — настоящий ответ:
    слепой зоной не становится.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    empty = mind_reply(state, "о чём мы говорили больше всего")
    expect("темы: пустой журнал — честное «ни о чём»",
           "ни о чём не говорили" in empty, empty[-200:])
    expect("темы: вопрос о темах не становится зоной",
           state.gaps.count() == 0, str(state.gaps.count()))
    state.journal.write_user("сколько стоит кофе")
    state.journal.write_user("где купить кофе")
    state.journal.write_user("какая сегодня погода")
    reply = mind_reply(state, "о чём мы говорили больше всего")
    expect("темы: частая тема названа, с числом вопросов",
           "«кофе» — 2 вопроса" in reply, reply[-300:])
    expect("темы: редкие темы тоже названы",
           "погода" in reply, reply[-300:])


def check_topics_meta() -> None:
    """Слова о разговоре — не темы (этап 18): «говорили» не доминирует.

    Вопросы «о чём мы говорили» сами полны слова «говорили» — без
    мета-фильтра оно бы стало главной темой собственного разговора.
    Одни мета-вопросы — честное «тем не нашлось», без выдумывания.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.journal.write_user("о чём мы говорили")
    state.journal.write_user("что ты знаешь про кофе")
    reply = mind_reply(state, "о чём мы говорили больше всего")
    expect("темы: мета-слова не считаются темами",
           "«говорили»" not in reply, reply[-300:])
    only_meta = AppState(ram=True)
    only_meta.journal.write_user("о чём мы говорили")
    only_meta.journal.write_user("на чём мы остановились")
    meta_reply = mind_reply(only_meta, "о чём мы говорили больше всего")
    expect("темы: одни мета-вопросы — честное «не нашлось»",
           "не нашлось" in meta_reply, meta_reply[-200:])


def check_topics_window() -> None:
    """Темы считают окно вопросов (этап 18): не только текущая встреча.

    Темы — по всему запомненному разговору (окно журнала), прошлые
    встречи считаются так же, как текущая; текущий вопрос себя не
    считает (exclude).
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.journal.write_user("сколько стоит кофе")   # прошлая встреча
    state.journal.start_session()
    state.journal.write_user("где купить кофе")      # текущая встреча
    reply = mind_reply(state, "о чём мы говорили больше всего")
    expect("темы: и прошлые встречи считаются",
           "«кофе» — 2 вопроса" in reply, reply[-300:])


def check_answer_priority() -> None:
    """Наученное пользователем главнее ответов (этап 18): приоритет.

    Урок на фразу-вопрос отвечает раньше пересказа ответов: последнее
    слово за пользователем (тот же порядок, что у пересказа вопросов,
    tools/stage17_check.py).
    """
    from agi.core.state import AppState
    from agi.core import mind

    state = AppState(ram=True)
    state.journal.write_agent("старый ответ")
    state.lessons.teach("что ты ответил", "много всего")
    reply, reason, _confidence = mind.think_with_source("что ты ответил", state)
    expect("приоритет: урок отвечает раньше ответов",
           reply == "много всего" and "ваш урок" in reason, reply)


def check_answers_e2e() -> None:
    """Сквозная проверка (этап 18): собственные ответы в живых запусках.

    Живые запуски в собственной папке данных: ответ на приветствие
    цитируется в «что ты ответил» (и той же встречи, и следующей —
    там помечен прошлой встречей), чужого слова — честное «не отвечал».
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage18_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        first = run_program("привет\nчто ты ответил\nвыход\n")
        expect("ответы: живой запуск прошёл чисто",
               first.returncode == 0, first.stderr.strip()[:200])
        expect("ответы: пересказ ответов появился в диалоге",
               "Мои последние ответы" in first.stdout, first.stdout[-400:])
        expect("ответы: свой ответ на приветствие процитирован",
               "«Здравствуй" in first.stdout, first.stdout[-400:])
        second = run_program("что ты ответил\nвыход\n")
        expect("ответы: ответ прошлой встречи помечен",
               "«Здравствуй" in second.stdout
               and "(прошлая встреча)" in second.stdout,
               second.stdout[-400:])
        miss = run_program("что ты ответил про квантовый кофе\nвыход\n")
        expect("ответы: чужого слова — честное «не отвечал»",
               "не отвечал" in miss.stdout, miss.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def check_topics_e2e() -> None:
    """Сквозная проверка (этап 18): темы и обороты в живых запусках.

    Живой запуск: три вопроса о кофе — тема «кофе» названа с числом
    «3 вопроса» (включая прошлую встречу), оборот-синоним «на чём мы
    остановились» показывает те же вопросы.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_topics_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        run = run_program("сколько стоит кофе\nгде купить кофе\nвыход\n")
        expect("темы: первая встреча прошла чисто",
               run.returncode == 0, run.stderr.strip()[:200])
        second = run_program("кофе\nо чём мы говорили больше всего"
                             "\nна чём мы остановились\nвыход\n")
        expect("темы: частая тема названа с числом вопросов",
               "«кофе» — 3 вопроса" in second.stdout,
               second.stdout[-500:])
        expect("темы: оборот-синоним показывает разговор",
               "«сколько стоит кофе»" in second.stdout
               and "«где купить кофе»" in second.stdout,
               second.stdout[-500:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 18 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в main()
    добавляются только две строки — импорт и вызов.
    """
    check_answers_unit()
    check_answers_sessions()
    check_answers_quote()
    check_recap_phrases()
    check_topics_unit()
    check_topics_meta()
    check_topics_window()
    check_answer_priority()
    check_answers_e2e()
    check_topics_e2e()
