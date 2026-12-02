"""Проверки этапа 25 (кандидат-правило от самого Агни): самоулучшение
изнутри — шаг 1.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage24_check.py. Способность этапа: когда Агни сам поднимает
тему обучения — точная подсказка по повтору (repeated_hint) или горячая
зона в баннере (hot_zone_line), — он сверяет слова зоны с собственным
опытом (группы похожих слепых зон, gapgroups) и, если слово собирает
группу, сам предлагает готовое правило «когда слово = ответ» прямо
в подсказке (кирпичик learn.rule_candidate): обобщение накопленного
опыта в кандидата правила без просьбы пользователя. Одиночная зона
кандидата не даёт — подсказки остаются прежними; правило, выученное
по кандидату, закрывает всю группу честным числом.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, repl_learn, run_program


def check_candidate_brick() -> None:
    """Кирпичик rule_candidate: группа слов даёт правило-кандидат.

    Одиночная зона — кандидата нет (ни с чем не похожа, подсказки
    прежние). Две зоны с общим словом — Агни сам предлагает правило:
    «Я вижу закономерность: слово «кофе» объединяет 2 слепые зоны —
    «когда кофе = ваш ответ» закроет их разом». Число честное:
    столько зон правило и закроет (тот же отбор, что у Gaps.with_words).
    """
    from agi.console import learn
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("сколько стоит кофе?", state)
    alone = learn.rule_candidate(state, "сколько стоит кофе")
    expect("кандидат: одиночная зона — кандидата нет", alone == "", alone)
    repl_learn("где купить кофе", state)
    line = learn.rule_candidate(state, "сколько стоит кофе")
    expect("кандидат: группа даёт правило-кандидат",
           "Я вижу закономерность: слово «кофе» объединяет 2 слепые зоны — "
           "«когда кофе = ваш ответ» закроет их разом." == line, line)


def check_repeated_candidate() -> None:
    """Подсказка по повтору несёт кандидата (этап 25): путь живой реплики.

    Первый вопрос — без подсказок; повтор фразы с группой — Агни
    называет фразу с числом вопросов и сам предлагает правило для всей
    группы. Оба текста рядом: научить фразу или закрыть группу разом.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    first = repl_learn("сколько стоит кофе", state)[0]
    expect("повтор: первый вопрос — ни подсказки, ни кандидата",
           "Вы спрашиваете" not in first and "Я вижу закономерность" not in first,
           first[-200:])
    second = repl_learn("где купить кофе", state)[0]
    expect("повтор: чужая фраза впервые — кандидата ещё нет",
           "Вы спрашиваете" not in second, second[-200:])
    third = repl_learn("СКОЛЬКО СТОИТ КОФЕ!", state)[0]
    expect("повтор: фраза названа с числом вопросов",
           "Вы спрашиваете «сколько стоит кофе» уже 2 раза" in third, third[-300:])
    expect("повтор: кандидат-правило рядом с фразой",
           "Я вижу закономерность: слово «кофе» объединяет 2 слепые зоны" in third,
           third[-300:])
    expect("повтор: кандидат предлагает готовое правило",
           "«когда кофе = ваш ответ» закроет их разом" in third, third[-300:])


def check_hot_zone_candidate() -> None:
    """Горячая зона баннера несёт кандидата (этап 25).

    Пока зону спрашивали один раз — строки нет; спросили дважды
    и слово собирает группу — баннер поднимает и фразу, и собственную
    находку Агни: правило для всей группы сразу.
    """
    from agi.console import learn
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("сколько стоит кофе", state)
    cold = learn.hot_zone_line(state)
    expect("баннер: раз спрошена — строки нет", cold == "", cold)
    repl_learn("где купить кофе", state)
    repl_learn("сколько стоит кофе", state)  # дважды — зона горячая
    warm = learn.hot_zone_line(state)
    expect("баннер: горячая зона названа",
           "Меня уже спрашивали: «сколько стоит кофе» — 2 раза." in warm, warm)
    expect("баннер: кандидат-правило рядом с зоной",
           "Я вижу закономерность: слово «кофе» объединяет 2 слепые зоны" in warm,
           warm)


def check_candidate_priority() -> None:
    """Точная подсказка с кандидатом побеждает общую (этап 25).

    Третья безответная фраза открывает порог общей подсказки
    (HINT_AFTER = 3) и одновременно повторяет первую — победитель
    точная подсказка, и кандидат-правило едет с ней, а общая молчит.
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("сколько стоит кофе", state)      # без ответа: 1
    repl_learn("где купить кофе", state)         # без ответа: 2
    again = repl_learn("сколько стоит кофе", state)[0]  # 3 = порог и повтор
    expect("приоритет: точная подсказка с кандидатом побеждает общую",
           "Вы спрашиваете «сколько стоит кофе» уже 2 раза" in again
           and "Я вижу закономерность" in again
           and "Я не смог ответить" not in again, again[-300:])


def check_candidate_after_rule() -> None:
    """Кандидат уходит вместе с группой: правило закрыло все зоны.

    Пользователь берёт подсказку Агни («когда кофе = …») — правило
    закрывает всю группу, зон нет: ни горячей зоны, ни кандидата
    находить больше нечего. Цикл самоулучшения замкнулся на одном
    опыте: Агни предложил обобщение — пользователь подтвердил —
    пробелы закрылись честным числом.
    """
    from agi.console import commands, learn
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("сколько стоит кофе", state)
    repl_learn("где купить кофе", state)
    repl_learn("сколько стоит кофе", state)
    reply = commands.try_handle("когда кофе = напиток из зёрен", state)
    expect("цикл: правило из кандидата закрыло группу",
           "Оно закрыло 2 слепые зоны." in reply, reply)
    expect("цикл: зон не осталось", state.gaps.count() == 0, str(state.gaps.items()))
    expect("цикл: горячей зоны больше нет",
           learn.hot_zone_line(state) == "", learn.hot_zone_line(state))
    expect("цикл: кандидата больше нет",
           learn.rule_candidate(state, "сколько стоит кофе") == "",
           learn.rule_candidate(state, "сколько стоит кофе"))


def check_candidate_e2e() -> None:
    """Сквозная проверка (этап 25): кандидат в живом диалоге и баннере.

    Живые запуски в собственной папке данных (своё слово «какао», чтобы
    чужие зоны не путали показ): повтор фразы с группой показывает
    кандидата прямо в ответе; следующий запуск — баннер несёт горячую
    зону и кандидата; правило, взятое из кандидата, закрывает обе зоны;
    после этого баннер честно молчит.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage25_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        first = run_program("сколько стоит какао\nгде купить какао\n"
                            "сколько стоит какао\nвыход\n")
        expect("кандидат: живой диалог прошёл чисто",
               first.returncode == 0, first.stderr.strip()[:200])
        expect("кандидат: повтор вживую несёт правило-кандидат",
               "Я вижу закономерность: слово «какао» объединяет 2 слепые зоны" in first.stdout
               and "«когда какао = ваш ответ» закроет их разом" in first.stdout,
               first.stdout[-500:])
        second = run_program("выход\n")
        expect("кандидат: баннер несёт горячую зону",
               "Меня уже спрашивали: «сколько стоит какао» — 2 раза." in second.stdout,
               second.stdout[:400:])
        expect("кандидат: баннер несёт и кандидата",
               "Я вижу закономерность" in second.stdout, second.stdout[:400:])
        third = run_program("когда какао = напиток из семян какао-дерева\nвыход\n")
        expect("кандидат: правило из подсказки закрыло группу вживую",
               "Оно закрыло 2 слепые зоны." in third.stdout, third.stdout[-300:])
        fourth = run_program("выход\n")
        expect("кандидат: после правила баннер молчит",
               "Меня уже спрашивали" not in fourth.stdout
               and "Я вижу закономерность" not in fourth.stdout,
               fourth.stdout[:400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 25 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в main()
    добавляется одна строка — имя модуля в списке STAGE_MODULES
    (см. tools/selfcheck.py).
    """
    check_candidate_brick()
    check_repeated_candidate()
    check_hot_zone_candidate()
    check_candidate_priority()
    check_candidate_after_rule()
    check_candidate_e2e()
