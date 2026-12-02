"""Проверки этапа 27 (итог при прощании): самостоятельная работа
в фоне — шаг 1.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage26_check.py. Способность этапа: Агни подытоживает
накопленное не только по просьбе «чему научиться» — при прощании
(врождённый рефлекс «пока» и братья, mind.is_farewell) он сам честно
называет самый большой пробел и зовёт научить именно его, а если
слово зоны собирает группу похожих — прикладывает и кандидата-правило
(кирпичики repl.parting_line — текст итога — и repl.parting_hint —
один раз за встречу, счётчик «итог прощания»). Без отдельного «режима
обучения»: пользователь ничего не настраивает. Зон нет — прощание
честно чистое; второе «пока» в той же встрече — просто прощание.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, repl_learn, run_program


def check_parting_brick() -> None:
    """Кирпичик parting_line: пробел назван, кандидат приложен.

    Зон нет — пустая строка (прощание чистое). Зона есть — фраза
    названа с числом вопросов и готовым «научи фраза = ответ».
    Слово зоны собирает группу — рядом и кандидат-правило (та же
    находка, что в моменте повтора).
    """
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    empty = repl.parting_line(state)
    expect("итог: зон нет — итога нет", empty == "", empty)
    repl_learn("сколько стоит кофе", state)
    repl_learn("где купить кофе", state)
    line = repl.parting_line(state)
    # При равном счётчике зон Gaps.top поднимает свежую — итог честно
    # называет ту, что спрашивали последней ("где купить кофе").
    expect("итог: пробел назван с числом вопросов",
           "на «где купить кофе» у меня всё ещё нет ответа (спрашивали 1 раз)" in line
           and "«научи где купить кофе = ответ»" in line, line)
    expect("итог: кандидат-правило приложен",
           "Я вижу закономерность: слово «кофе» объединяет 2 слепые зоны" in line, line)


def check_parting_path() -> None:
    """Путь живой реплики: итог дописывается к прощанию один раз.

    «пока» без зон — чистое прощание. С зонами — прощание + итог.
    Второе «пока» той же встречи — итог не повторяется (честно
    не шумит). Урок «пока» перекрывает рефлекс — итога нет:
    наученное пользователем главнее врождённого (прецедент
    приоритета из selfcheck.py). Чужая фраза — ответ не меняется.
    """
    from agi.core import mind
    from agi.core.state import AppState
    from agi.console import repl

    state = AppState(ram=True)
    clean = repl.parting_hint("До встречи!", "врождённый рефлекс «прощание»", state)
    expect("путь: зон нет — прощание чистое", clean == "До встречи!", clean)
    repl_learn("сколько стоит кофе", state)
    reply, reason, _ = mind.think_with_source("пока", state)
    once = repl.parting_hint(reply, reason, state)
    expect("путь: итог дописан к прощанию",
           once.startswith("До встречи!") and "Кстати, напоследок" in once, once[-200:])
    twice = repl.parting_hint(reply, reason, state)
    expect("путь: второй раз итог не повторяется", twice == reply, twice[-200:])
    foreign = repl.parting_hint("ответ", "ваш урок «что угодно»", state)
    expect("путь: не прощание — ответ не меняется", foreign == "ответ", foreign)
    lesson_state = AppState(ram=True)
    lesson_state.lessons.teach("пока", "по-урочному")
    lesson_reply, lesson_reason, _ = mind.think_with_source("пока", lesson_state)
    expect("путь: урок «пока» перекрывает рефлекс",
           lesson_reason.startswith("ваш урок"), lesson_reason)
    overridden = repl.parting_hint(lesson_reply, lesson_reason, lesson_state)
    expect("путь: у перекрытого урока итога нет",
           "Кстати, напоследок" not in overridden, overridden[-200:])


def check_parting_e2e() -> None:
    """Сквозная проверка (этап 27): итог в живом прощании.

    Живой запуск в собственной папке данных: зоны накопились — «пока»
    несёт и прощание, и итог с кандидатом; «выход» завершает программу
    (итог живёт в рефлексе прощания, а не в команде выхода).
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage27_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        first = run_program("сколько стоит матэ\nгде купить матэ\nпока\nвыход\n")
        expect("итог: живой запуск прошёл чисто",
               first.returncode == 0, first.stderr.strip()[:200])
        expect("итог: прощание чистое вживую",
               "До встречи! Напиши «выход»" in first.stdout, first.stdout[-400:])
        expect("итог: пробел назван вживую",
               "на «где купить матэ» у меня всё ещё нет ответа" in first.stdout,
               first.stdout[-400:])
        expect("итог: кандидат вживую рядом с пробелом",
               "Я вижу закономерность: слово «матэ» объединяет 2 слепые зоны" in first.stdout,
               first.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 27 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_parting_brick()
    check_parting_path()
    check_parting_e2e()
