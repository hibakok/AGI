"""Проверки этапа 16 (обучение в момент диалога): повторы и горячая зона.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage14_check.py и tools/stage15_check.py. Две способности этапа:
точная подсказка по горячей зоне (фразу спрашивают повторно — Агни сам
называет её прямо в ответе и просит научить именно её) и горячая зона
при старте (баннер сам поднимает самую спрашиваемую фразу).
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, flat, repl_learn, run_program


def check_repeated_hint() -> None:
    """Точная подсказка по повтору (этап 16): через путь живой реплики.

    Первый вопрос без ответа — обычный запасной ответ (подсказок нет:
    ни общая порог не прошла, ни повтора ещё было). Повтор той же фразы
    (в любом регистре и с любыми знаками — зона нормализована) — Агни
    сам называет фразу с числом вопросов и просит научить именно её.
    После урока подсказка уходит: у фразы есть ответ, зоны больше нет.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    first = repl_learn("Сколько стоит кофе?", state)[0]
    expect("повтор: первый вопрос — без подсказки",
           "Вы спрашиваете" not in first, first[-200:])
    second = repl_learn("сколько стоит кофе", state)[0]
    expect("повтор: второй вопрос называет фразу и число",
           "Вы спрашиваете «сколько стоит кофе» уже 2 раза" in second,
           second[-200:])
    expect("повтор: подсказка просит научить именно её",
           "просто скажите мне ответ" in second, second[-200:])
    third = repl_learn("СКОЛЬКО СТОИТ КОФЕ!!!", state)[0]
    expect("повтор: счётчик растёт на каждом вопросе",
           "уже 3 раза" in third, third[-200:])
    # Урок закрывает зону — повтор больше не без ответа, подсказки нет.
    from agi.console import commands

    commands.try_handle("научи сколько стоит кофе = дорого", state)
    after = repl_learn("сколько стоит кофе", state)[0]
    expect("повтор: после урока подсказка уходит",
           "Вы спрашиваете" not in after and "дорого" in after, after)


def check_repeated_known_words() -> None:
    """Повтор не дублирует просьбу ответить (этап 16): знакомые слова.

    Ответ по знакомым словам сам просит ответ («Скажите мне ответ
    целиком», этап 80 — путь потока), поэтому точная подсказка по
    повтору его не дублирует — а общая подсказка (порог HINT_AFTER)
    по-прежнему работает и для него.
    """
    from agi.console import commands
    from agi.core.state import AppState

    state = AppState(ram=True)
    commands.try_handle("запомни планета = небесное тело", state)
    phrase = "что такое красная планета"
    first = repl_learn(phrase, state)[0]
    expect("повтор: знакомые слова сами просят научить",
           "Скажите мне ответ целиком" in first, first[-200:])
    expect("повтор: точной подсказки нет — ответ уже просит научить",
           "Вы спрашиваете" not in first, first[-200:])
    second = repl_learn(phrase, state)[0]
    expect("повтор: и на повторе точная подсказка молчит",
           "Вы спрашиваете" not in second
           and "Скажите мне ответ целиком" in second,
           second[-200:])
    # Общая подсказка для такого ответа работает как раньше (этап 11):
    # третий безответный реплик достигает порога HINT_AFTER.
    third = repl_learn(phrase, state)[0]
    expect("повтор: общая подсказка по-прежнему для всех зон",
           "Я не смог ответить на 3 фраз" in third, third[-200:])


def check_repeated_priority() -> None:
    """Точная подсказка важнее общей (этап 16): когда срабатывают обе.

    Порог общей подсказки (каждые HINT_AFTER безответных фраз) и повтор
    одной фразы могут совпасть: победитель — точная подсказка, она
    называет фразу, а не считает фразы вообще.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("абракадабра", state)   # всего без ответа: 1
    repl_learn("фраза два", state)     # всего без ответа: 2
    again = repl_learn("абракадабра", state)[0]  # всего 3 И повтор фразы
    expect("приоритет: точная подсказка побеждает общую",
           "Вы спрашиваете «абракадабра» уже 2 раза" in again
           and "Я не смог ответить" not in again, again[-200:])
    # Общая подсказка не потерялась: её порог проходит другая фраза.
    other = repl_learn("фраза два", state)[0]  # всего 4, повтор «фраза два»
    expect("приоритет: точная подсказка и у второй фразы",
           "Вы спрашиваете «фраза два» уже 2 раза" in other, other[-200:])


def check_hot_zone_e2e() -> None:
    """Сквозная проверка (этап 16): горячая зона в баннере при старте.

    Живые запуски в собственной папке данных: дважды спрошенная фраза
    поднимается баннером следующего запуска (с правильным числом
    «раза»), урок закрывает зону — баннер замолкает. Папка своя
    (AGI_DATA), чтобы чужие зоны не путали показ.
    """
    import os
    import shutil
    import tempfile

    phrase = "сколько стоит квантовый генератор"
    folder = tempfile.mkdtemp(prefix="agi_hotzone_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        # Первый запуск: один и тот же вопрос дважды — зона стала горячей.
        first = run_program(phrase + "\n" + phrase + "\nвыход\n")
        expect("горячая зона: подготовка прошла чисто",
               first.returncode == 0, first.stderr.strip()[:200])
        expect("горячая зона: повтор замечен прямо в диалоге",
               "Вы спрашиваете «{}» уже 2 раза".format(phrase) in first.stdout,
               first.stdout[-300:])
        # Второй запуск: баннер сам поднимает самую спрашиваемую фразу.
        second = run_program("выход\n")
        # Этап 94: баннер переносит длинные строки — flat для содержания.
        shown = flat(second.stdout)
        expect("горячая зона: баннер называет фразу и число",
               "Меня уже спрашивали: «{}» — 2 раза.".format(phrase)
               in shown, second.stdout[:300])
        expect("горячая зона: баннер подсказывает, как научить",
               "Просто скажите мне ответ" in shown,
               second.stdout[:300])
        # Третий запуск: урок закрывает зону.
        third = run_program("научи {} = дорого\nвыход\n".format(phrase))
        expect("горячая зона: урок выучен",
               "Выучил" in third.stdout, third.stdout[-300:])
        # Четвёртый запуск: зоны нет — баннер честно молчит.
        fourth = run_program("выход\n")
        expect("горячая зона: после урока баннер молчит",
               "Меня уже спрашивали" not in fourth.stdout,
               fourth.stdout[:300])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 16 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в main()
    добавляются только две строки — импорт и вызов.
    """
    check_repeated_hint()
    check_repeated_known_words()
    check_repeated_priority()
    check_hot_zone_e2e()
