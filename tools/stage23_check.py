"""Проверки этапа 23 (полные цитаты ответов): «что ты ответил N».

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage22_check.py. Способность этапа: список «что ты ответил»
нумеруется (№1 — самый свежий ответ), укороченные цитаты разворачиваются
целиком по номеру — «что ты ответил N» (N глубже списка — N-й ответ
с конца журнала); номера живут только в списке без фильтра; номера нет
в журнале — честное сообщение; вопрос с номером — настоящий ответ,
слепой зоной не становится; наученное пользователем главнее раскрытия
цитаты (урок на «что ты ответил 1» отвечает раньше).
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, mind_reply, run_program


def check_numbered_unit() -> None:
    """Список ответов нумеруется (этап 23): №1 — самый свежий.

    «что ты ответил» без фильтра нумерует строки — по номеру «что ты
    ответил N» разворачивает цитату целиком; свежий ответ — №1, дальше
    по старению. Фильтр «про …» номеров не пишет: N адресован списку
    всех ответов, номера в фильтрованном списке вводили бы в заблуждение.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.journal.write_agent("первый ответ")   # старее
    state.journal.write_agent("второй ответ")  # свежее
    reply = mind_reply(state, "что ты ответил")
    expect("номера: №1 — самый свежий, №2 — старее",
           "— №1 «второй ответ»" in reply and "— №2 «первый ответ»" in reply,
           reply[-300:])
    filtered = mind_reply(state, "что ты ответил про первый")
    expect("номера: фильтрованный список без номеров",
           "— №1" not in filtered and "«первый ответ»" in filtered,
           filtered[-300:])


def check_reveal_unit() -> None:
    """«что ты ответил N» разворачивает цитату целиком (этап 23).

    Длинный ответ (карта знания) в списке укорочен с «…»; номер
    разворачивает его целиком — без потолка MAX_QUOTE. Короткая цитата
    по номеру — она же целиком. Номер глубже списка (N-й ответ с конца)
    тоже работает: в списке показаны последние ANSWER_SHOWN, №4 — мой
    ещё более старый ответ.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    long_reply = "слово " * 40  # 200 символов — длиннее потолка цитаты
    state.journal.write_agent("четвёртый ответ")  # №4 с конца — глубже списка
    state.journal.write_agent("короткий")         # №3
    state.journal.write_agent(long_reply)         # №2 — длинный
    state.journal.write_agent("третий")           # №1 — самый свежий
    reveal = mind_reply(state, "что ты ответил 2")
    expect("цитата: №2 развёрнута целиком",
           "Мой ответ №2 целиком" in reveal and long_reply.strip() in reveal,
           reveal[-300:])
    expect("цитата: развёрнутая без обрезки «…»",
           "…»" not in reveal.split("«")[-1], reveal[-100:])
    short = mind_reply(state, "что ты ответил 1")
    expect("цитата: короткий ответ по номеру — он же целиком",
           "Мой ответ №1 целиком" in short and "«третий»" in short,
           short[-200:])
    deep = mind_reply(state, "что ты ответил 4")
    expect("цитата: номер глубже списка — старый ответ",
           "Мой ответ №4 целиком" in deep and "«четвёртый ответ»" in deep,
           deep[-200:])


def check_reveal_honest() -> None:
    """Номера нет в журнале — честное сообщение (этап 23).

    «что ты ответил 9» при трёх ответах в журнале — честное «нет»
    с подсказкой вернуться к списку; ноль — тоже нет номера. Вопрос
    с номером — настоящий ответ: слепой зоной не становится.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.journal.write_agent("первый")
    state.journal.write_agent("второй")
    state.journal.write_agent("третий")
    miss = mind_reply(state, "что ты ответил 9")
    expect("цитата: номера нет — честное сообщение",
           "Ответа с номером 9 в моём журнале нет" in miss, miss[-200:])
    zero = mind_reply(state, "что ты ответил 0")
    expect("цитата: ноль — тоже нет номера",
           "Ответа с номером 0 в моём журнале нет" in zero, zero[-200:])
    expect("цитата: вопрос с номером не становится зоной",
           state.gaps.count() == 0, str(state.gaps.count()))


def check_reveal_sessions() -> None:
    """Прошлая встреча помечена и в раскрытии цитаты (этап 23).

    Полная цитата хранит ту же честность непрерывности, что список:
    ответ до разделителя сессий — «(прошлая встреча)», текущий — без
    пометки.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.journal.write_agent("старый ответ")     # прошлая встреча
    state.journal.start_session()                 # разделитель сессий
    state.journal.write_agent("новый ответ")      # текущая встреча
    past = mind_reply(state, "что ты ответил 2")
    expect("цитата: прошлый ответ помечен в раскрытии",
           "Мой ответ №2 целиком (прошлая встреча)" in past
           and "«старый ответ»" in past, past[-200:])
    current = mind_reply(state, "что ты ответил 1")
    expect("цитата: текущий ответ в раскрытии без пометки",
           "Мой ответ №1 целиком:" in current
           and "(прошлая встреча)" not in current, current[-200:])


def check_reveal_priority() -> None:
    """Урок главнее раскрытия цитаты (этап 23): приоритет как у списка.

    Наученное пользователем отвечает раньше памяти разговора — тот же
    порядок, что у пересказа (tools/stage18_check.py, check_answer_
    priority): последнее слово за пользователем.
    """
    from agi.core.state import AppState
    from agi.core import mind

    state = AppState(ram=True)
    state.journal.write_agent("старый ответ")
    state.lessons.teach("что ты ответил 1", "своё")
    reply, reason, _confidence = mind.think_with_source("что ты ответил 1", state)
    expect("приоритет: урок отвечает раньше раскрытия цитаты",
           reply == "своё" and "ваш урок" in reason, reply)


def check_reveal_e2e() -> None:
    """Сквозная проверка (этап 23): раскрытие цитаты в живом запуске.

    Живой запуск в собственной папке данных: ответ на приветствие
    записывается в журнал, «что ты ответил 1» разворачивает его целиком
    — №1 — самый свежий ответ встречи.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage23_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        run = run_program("привет\nчто ты ответил 1\nвыход\n")
        expect("цитаты: живой запуск прошёл чисто",
               run.returncode == 0, run.stderr.strip()[:200])
        expect("цитаты: раскрытие назвало номер",
               "Мой ответ №1 целиком" in run.stdout, run.stdout[-400:])
        expect("цитаты: раскрыло цитату приветствия",
               "«Здравствуй! Я — Агни. Чем могу помочь?»" in run.stdout,
               run.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 23 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в main()
    добавляются только две строки — импорт и вызов.
    """
    check_numbered_unit()
    check_reveal_unit()
    check_reveal_honest()
    check_reveal_sessions()
    check_reveal_priority()
    check_reveal_e2e()
