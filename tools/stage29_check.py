"""Проверки этапа 29 (строка роста в «дневнике»): динамика развития
во времени — шаг 2.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage28_check.py. Способность этапа: «статус» сравнивает эту
встречу с прошлой (этап 28), а «дневник» — отчёт о встрече — показывает
рост по всей истории: доля первой из последних TREND_MEETS записанных
встреч, доля последней и направление (кирпичики history.diary_lines —
строка роста — и history._trend_word — «рост» / «спад» / «на месте»).
Записанных встреч меньше двух — строки нет: по одной встрече роста
не видно. Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def check_diary_trend() -> None:
    """Кирпичик diary_lines: рост по окну истории, честные края.

    Истории нет и одна встреча — строки нет. Две встречи — строка
    с долями первой и последней. Семь встреч — окно из пяти последних
    (TREND_MEETS): край честно назван числом окна, первая доля —
    от третьей с конца, а не от самой старой.
    """
    from agi.console import history
    from agi.core.state import AppState

    empty = AppState(ram=True)
    expect("рост: истории нет — строки нет",
           history.diary_lines(empty) == [], str(history.diary_lines(empty)))
    one = AppState(ram=True)
    one.meets.record("01.12.2026 12:30", 3, 50)
    expect("рост: одна встреча — роста не видно",
           history.diary_lines(one) == [], str(history.diary_lines(one)))
    two = AppState(ram=True)
    two.meets.record("01.12.2026 12:30", 3, 50)
    two.meets.record("02.12.2026 18:00", 5, 67)
    line = history.diary_lines(two)
    # Этап 32: первая из двух (3 ответа) — короткая, тренд помечен.
    expect("рост: две встречи — доля от первой к последней",
           line == ["— рост по встречам (последние 2): надёжность 50% -> 67% — "
                    "рост; из малого числа ответов — тренд приблизителен."],
           str(line))
    # Окно TREND_MEETS: первая доля окна — от третьей с конца (60),
    # не от самой старой (10); край честно назван пятью встречами.
    seven = AppState(ram=True)
    for number, share in enumerate((10, 20, 60, 70, 80, 90, 100), start=1):
        seven.meets.record("{}.12.2026 12:00".format(number), 2, share)
    window = history.diary_lines(seven)
    # Этап 32: у всех встреч по 2 ответа — оба края окна короткие.
    expect("рост: окно из пяти последних, край честный",
           window == ["— рост по встречам (последние 5): "
                      "надёжность 60% -> 100% — рост; из малого числа "
                      "ответов — тренд приблизителен."], str(window))
    falling = AppState(ram=True)
    falling.meets.record("01.12.2026 12:30", 3, 90)
    falling.meets.record("02.12.2026 18:00", 3, 40)
    expect("рост: спад назван честно",
           "надёжность 90% -> 40% — спад; из малого числа ответов — "
           "тренд приблизителен." in "\n".join(history.diary_lines(falling)),
           str(history.diary_lines(falling)))


def check_diary_e2e() -> None:
    """Сквозная проверка (этап 29): строка роста в живом «дневнике».

    Три живых запуска: первые два пишут встречи в историю, третий
    открывает «дневник» — строка роста стоит рядом с качеством
    ответов встречи (по одной встрече её ещё не было бы — проверено
    вторым запуском).
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage29_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        first = run_program("сколько стоит пуэр\nвыход\n")
        expect("рост: первая встреча прошла чисто",
               first.returncode == 0, first.stderr.strip()[:200])
        second = run_program("сколько стоит пуэр\nдневник\nвыход\n")
        expect("рост: одна встреча — строки роста ещё нет",
               "рост по встречам" not in second.stdout, second.stdout[-400:])
        third = run_program("дневник\nвыход\n")
        # Вторая встреча спрашивала фразу (не уверен) и звала «дневник»
        # (команда — уверен): её доля честно 50%, и рост виден.
        expect("рост: две встречи — строка роста в «дневнике»",
               "— рост по встречам (последние 2): надёжность 0% -> 50% — рост; "
               "из малого числа ответов — тренд приблизителен."
               in third.stdout, third.stdout[-600:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 29 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_diary_trend()
    check_diary_e2e()
