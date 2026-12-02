# -*- coding: utf-8 -*-
"""Проверки этапа 31 (честная поправка на число ответов): динамика
развития во времени — шаг 3.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage29_check.py. Способность этапа: доля надёжности из малого
числа ответов — случайность, а не характер; строки сравнения честно
помечают короткие встречи (reliability.is_stable — одно место правила
«когда доля уже характер»): «статус» называет короткие стороны с их
числом ответов (history._caution), итог встречи говорит вывод коротко
(history._caution_short — числа уже напечатаны рядом). Обе доли
устойчивы — строки прежние, без поправки. Запускается всё вместе:
python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def check_stable_brick() -> None:
    """Кирпичик reliability.is_stable: где случайность, а где характер.

    До MIN_STABLE ответов доля — случайность (одна шаткая реплика
    переворачивает её целиком), от MIN_STABLE и больше — характер.
    """
    from agi.core import reliability

    expect("поправка: 4 ответа — ещё случайность",
           reliability.is_stable(4) is False, "is_stable(4)")
    expect("поправка: 5 ответов — уже характер",
           reliability.is_stable(5) is True, "is_stable(5)")
    expect("поправка: 20 ответов — характер",
           reliability.is_stable(20) is True, "is_stable(20)")


def check_caution_texts() -> None:
    """Кирпичики поправки: обе формы говорят коротко и честно.

    _caution (для «статуса»: числа скрыты — поправка называет короткие
    стороны с числом ответов): пусто для устойчивых; по одной стороне;
    по обеим. _caution_short (для итога: числа уже названы рядом):
    пусто для устойчивых; вывод без повторения чисел.
    """
    from agi.console import history

    expect("поправка: обе доли устойчивы — строки нет",
           history._caution(6, 20) == "", history._caution(6, 20))
    expect("поправка: короткая эта встреча названа",
           history._caution(2, 20) == "; сейчас только 2 ответа — сравнение приблизительно",
           history._caution(2, 20))
    expect("поправка: короткая прошлая названа",
           history._caution(6, 3) == "; в прошлой только 3 ответа — сравнение приблизительно",
           history._caution(6, 3))
    both = history._caution(2, 3)
    expect("поправка: обе короткие названы",
           both == "; сейчас только 2 ответа и в прошлой только 3 ответа — сравнение приблизительно",
           both)
    expect("поправка: итог — устойчивые молчат",
           history._caution_short(6, 20) == "", history._caution_short(6, 20))
    short = history._caution_short(2, 20)
    expect("поправка: итог — короткий вывод без повторения чисел",
           short == "; сравнение приблизительно — ответов мало", short)


def check_caution_path() -> None:
    """Путь показа: «статус» и итог встречи помечают короткие встречи.

    Устойчивые доли — строки прежние (этапы 28–29 не меняются).
    Короткая эта встреча — «статус» дописывает поправку с числом,
    итог дописывает вывод в скобки. Короткая прошлая — поправка
    называет её.
    """
    import contextlib
    import io

    from agi.console import history
    from agi.core.state import AppState

    # Устойчивые доли: строки этапа 28 без изменений.
    stable = AppState(ram=True)
    for _ in range(6):
        stable.counters.bump("уверен")
    stable.meets.record("01.12.2026 12:30", 9, 50)
    lines = history.status_lines(stable)
    expect("поправка: устойчивые доли — «статус» прежний",
           lines == ["— сравнение с прошлой встречей: сейчас надёжность 100% — "
                     "увереннее (тогда было 50%)."], str(lines))

    # Короткая эта встреча против устойчивой прошлой.
    short_now = AppState(ram=True)
    short_now.counters.bump("уверен")
    short_now.counters.bump("не уверен")
    short_now.meets.record("01.12.2026 12:30", 9, 25)
    lines = history.status_lines(short_now)
    expect("поправка: короткая эта — «статус» помечен",
           lines == ["— сравнение с прошлой встречей: сейчас надёжность 50% — "
                     "увереннее (тогда было 25%); сейчас только 2 ответа — "
                     "сравнение приблизительно."], str(lines))

    # Короткая прошлая против устойчивой этой.
    short_then = AppState(ram=True)
    for _ in range(6):
        short_then.counters.bump("уверен")
    short_then.meets.record("01.12.2026 12:30", 2, 100)
    lines = history.status_lines(short_then)
    expect("поправка: короткая прошлая — «статус» помечен",
           lines == ["— сравнение с прошлой встречей: сейчас надёжность 100% — "
                     "как в прошлой (тогда было 100%); в прошлой только "
                     "2 ответа — сравнение приблизительно."], str(lines))

    # Итог: устойчивые — прежний текст, короткие — вывод в скобках.
    with contextlib.redirect_stdout(io.StringIO()) as printed:
        history.finish(stable)
        expect("поправка: итог устойчивых — прежний",
               "Итог встречи: 6 ответов с надёжностью 100% — увереннее "
               "(в прошлую: 9 ответов, надёжность 50%)." in printed.getvalue(),
               printed.getvalue())
        history.finish(short_now)
    expect("поправка: итог коротких помечен",
           "Итог встречи: 2 ответа с надёжностью 50% — увереннее "
           "(в прошлую: 9 ответов, надёжность 25%; сравнение "
           "приблизительно — ответов мало)." in printed.getvalue(),
           printed.getvalue())
    expect("поправка: короткая встреча записана в историю",
           short_now.meets.last()[1] == 2, str(short_now.meets.last()))


def check_caution_e2e() -> None:
    """Сквозная проверка (этап 31): поправка в живых запусках.

    Две короткие встречи подряд: «статус» второй честно помечает
    сравнение (числа ответов там скрыты — поправка их называет),
    итог при завершении дописывает вывод в скобки.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage31_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        first = run_program("сколько стоит ройбуш\nвыход\n")
        expect("поправка: первая встреча прошла чисто",
               first.returncode == 0, first.stderr.strip()[:200])
        second = run_program("сколько стоит ройбуш\nстатус\nвыход\n")
        # В момент «статус» посчитан один ответ этой встречи (сам ответ
        # на команду считается после вывода) — поправка честно называет
        # обе короткие стороны.
        expect("поправка: «статус» помечает короткое сравнение вживую",
               "сейчас только 1 ответ и в прошлой только 1 ответ — "
               "сравнение приблизительно" in second.stdout,
               second.stdout[-600:])
        expect("поправка: итог помечен вживую",
               "сравнение приблизительно — ответов мало" in second.stdout,
               second.stdout[-300:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 31 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_stable_brick()
    check_caution_texts()
    check_caution_path()
    check_caution_e2e()
