# -*- coding: utf-8 -*-
"""Проверки этапа 30 (рефлексия внутри встречи): самостоятельная
работа в фоне — шаг 2.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage27_check.py. Способность этапа: после каждых REFLECT_AFTER
фраз встречи Агни сам поднимает самый большой пробел и кандидата-
правило к нему прямо в ответе — один раз на порог, не только при
прощании (этап 27). Фразы без источника не трогаются (их подсказки
уже зовут учить), прощание не трогается (его итог — «напоследок»,
этап 27): рефлексия не дублирует моменты, где о пробелах уже сказано.
Зон нет — честно молчит. Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, repl_learn, run_program


def check_reflect_brick() -> None:
    """Кирпичик reflect_line: один текст, два вступления.

    Зон нет — пустая строка. Зона есть — фраза названа с числом
    вопросов и готовым «научи фраза = ответ»; слово зоны собирает
    группу — кандидат-правило приложен (тот же, что в моменте
    повтора). Прощание («напоследок») и середина встречи («пока мы
    разговариваем») — один текст, разные вступления: этап 27 не
    изменился.
    """
    from agi.console import repl
    from agi.core.state import AppState

    state = AppState(ram=True)
    empty = repl.reflect_line(state, "пока мы разговариваем")
    expect("рефлексия: зон нет — строки нет", empty == "", empty)
    repl_learn("сколько стоит кофе", state)
    repl_learn("где купить кофе", state)
    line = repl.reflect_line(state, "пока мы разговариваем")
    # При равном счётчике зон Gaps.top поднимает свежую — рефлексия
    # честно называет ту, что спрашивали последней ("где купить кофе").
    expect("рефлексия: пробел назван с вступлением середины",
           line.startswith("Кстати, пока мы разговариваем: на «")
           and "«научи где купить кофе = ответ»" in line, line)
    expect("рефлексия: кандидат-правило приложен",
           "Я вижу закономерность: слово «кофе» объединяет 2 слепые зоны" in line, line)
    parting = repl.parting_line(state)
    expect("рефлексия: вступление прощания сохранилось",
           parting.startswith("Кстати, напоследок: на «")
           and "«научи где купить кофе = ответ»" in parting, parting[:120])


def check_reflect_path() -> None:
    """Путь живой реплики: рефлексия дописывается один раз на порог.

    До порога ответ не меняется; на кратной REFLECT_AFTER фразе —
    дописана; следующая фраза — между порогами, не тронута. Фраза без
    источника на пороге — не тронута (её подсказки уже зовут учить).
    Прощание на пороге — не тронуто (итог прощания — этап 27, он сам
    скажет «напоследок»; дублировать честно не нужно). Зон нет —
    молчит и на пороге.
    """
    from agi.core import mind
    from agi.core.state import AppState
    from agi.console import repl

    # До порога: 7 фраз (2 зоны + 5 уроков) — напоминания нет.
    state = AppState(ram=True)
    state.lessons.teach("привет", "здравствуйте")
    repl_learn("сколько стоит кофе", state)          # фраза 1 — зона
    repl_learn("где купить кофе", state)             # фраза 2 — зона
    for _ in range(5):
        repl_learn("привет", state)                  # фразы 3–7 — урок
    before = repl.midmeeting_hint("здравствуйте", "ваш урок «привет»", state)
    expect("рефлексия: до порога ответ не меняется", before == "здравствуйте", before)
    # Порог: 8-я фраза с ответом — напоминание дописано.
    reply8, reason8, _ = repl_learn("привет", state)  # фраза 8 — урок
    with_line = repl.midmeeting_hint(reply8, reason8, state)
    expect("рефлексия: порог достигнут — дописана",
           with_line.startswith("здравствуйте")
           and "Кстати, пока мы разговариваем" in with_line, with_line[-200:])
    # Следующая фраза — между порогами: ответ не меняется.
    reply9, reason9, _ = repl_learn("привет", state)  # фраза 9
    expect("рефлексия: между порогами — не дописана",
           repl.midmeeting_hint(reply9, reason9, state) == reply9, reply9[-120:])

    # Фраза без источника на пороге: подсказки уже зовут учить,
    # рефлексия их не дублирует.
    state2 = AppState(ram=True)
    state2.lessons.teach("привет", "здравствуйте")
    for _ in range(7):
        repl_learn("привет", state2)                  # фразы 1–7 — урок
    gap_reply, gap_reason, _ = repl_learn("сколько стоит кофе", state2)  # фраза 8 — зона
    expect("рефлексия: фраза без источника на пороге не тронута",
           repl.midmeeting_hint(gap_reply, gap_reason, state2) == gap_reply,
           gap_reply[-200:])

    # Прощание на пороге: итог прощания живёт в parting_hint (этап 27),
    # рефлексия середины его не дублирует.
    state3 = AppState(ram=True)
    state3.lessons.teach("привет", "здравствуйте")
    repl_learn("сколько стоит кофе", state3)          # фраза 1 — зона
    for _ in range(6):
        repl_learn("привет", state3)                  # фразы 2–7 — урок
    bye_reply, bye_reason, _ = repl_learn("пока", state3)  # фраза 8 — прощание
    expect("рефлексия: прощание на пороге не дублировано",
           "Кстати, пока мы разговариваем" not in
           repl.midmeeting_hint(bye_reply, bye_reason, state3), bye_reply[-120:])
    expect("рефлексия: прощание на пороге несёт свой итог",
           "Кстати, напоследок" in repl.parting_hint(bye_reply, bye_reason, state3),
           "см. этап 27")

    # Зон нет: порог достигнут, напоминать не о чем.
    clean = AppState(ram=True)
    clean.lessons.teach("привет", "здравствуйте")
    for _ in range(7):
        repl_learn("привет", clean)                   # фразы 1–7
    r8, rs8, _ = repl_learn("привет", clean)         # фраза 8 — порог
    expect("рефлексия: зон нет — молчит на пороге",
           repl.midmeeting_hint(r8, rs8, clean) == r8, r8)


def check_reflect_e2e() -> None:
    """Сквозная проверка (этап 30): рефлексия в живом диалоге.

    Живой запуск в собственной папке данных: две фразы без ответа
    (зоны) и шесть «привет» — восьмая фраза на пороге получает
    напоминание о самом большом пробеле с кандидатом-правилом прямо
    в ответе; прощание при «выход» не участвует (команда выхода —
    не рефлекс прощания, этап 27: итог живёт в рефлексе).
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage30_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        talk = ("сколько стоит кофе\nгде купить кофе\n"
                + "привет\n" * 6 + "выход\n")
        live = run_program(talk)
        expect("рефлексия: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("рефлексия: пробел поднят вживую на пороге",
               "Кстати, пока мы разговариваем: на «где купить кофе» у меня всё ещё нет ответа"
               in live.stdout, live.stdout[-400:])
        expect("рефлексия: кандидат вживую рядом с пробелом",
               "Я вижу закономерность: слово «кофе» объединяет 2 слепые зоны" in live.stdout,
               live.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 30 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_reflect_brick()
    check_reflect_path()
    check_reflect_e2e()
