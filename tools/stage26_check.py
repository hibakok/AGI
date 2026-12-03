"""Проверки этапа 26 (кандидат в карте пробелов): рефлексия в момент
диалога — шаг 2.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage25_check.py. Способность этапа: обобщение живёт не только
в момент повтора (этап 25) — карта пробелов «чему научиться» сама
поднимает кандидата над списком: самая большая группа похожих слепых
зон получает готовое правило «когда слово = ваш ответ» прямо над
списком зон (кирпичики learn.best_group — выбор самой полезной
группы — и learn.group_line — один текст кандидата на все места
показа). Групп нет — карта прежняя: Агни честно не предлагает правил
из ничего; правило закрыло группу — кандидат уходит вместе с ней.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, repl_learn, run_program


def check_report_candidate() -> None:
    """Карта пробелов поднимает кандидата над списком (этап 26).

    Одиночная зона — группы нет, карта прежняя (без кандидата). Две
    зоны с общим словом — над списком появляется готовое правило для
    всей группы, и оно стоит выше строк зон: прочитав первую строку,
    пользователь уже знает самое ценное. Число честное: столько зон
    правило и закроет.
    """
    from agi.console import learn
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("сколько стоит кофе", state)
    alone = learn.gaps_report(state)
    expect("карта: одиночная зона — кандидата нет",
           "Я вижу закономерность" not in alone, alone[:200])
    repl_learn("где купить кофе", state)
    report = learn.gaps_report(state)
    expect("карта: кандидат над списком",
           "Я вижу закономерность: слово «кофе» объединяет 2 слепые зоны" in report
           and "«когда кофе = ваш ответ» закроет их разом" in report, report[:300])
    lines = report.splitlines()
    candidate_at = next(i for i, line in enumerate(lines)
                        if "Я вижу закономерность" in line)
    zone_at = next(i for i, line in enumerate(lines) if line.startswith("— №1"))
    expect("карта: кандидат выше строк зон", candidate_at < zone_at,
           "кандидат в строке {}, зона №1 — в {}".format(candidate_at, zone_at))


def check_report_biggest() -> None:
    """Кандидат выбирает самую большую группу: 3 зоны дороже 2.

    Группы соревнуются за место над списком — побеждает самая полезная:
    больше зон — выше (тот же порядок, что у похожих зон внизу карты).
    """
    from agi.console import learn
    from agi.core.state import AppState

    state = AppState(ram=True)
    # «кофе выращивают зерно» — фраза без ответа (зона); прежняя фраза
    # «кофе это зерно» с этапом 57 (ступень R5) стала знанием «из
    # разговора» и зоной больше не является — проверка честно обновлена.
    for phrase in ("сколько стоит кофе", "где купить кофе",
                  "кофе выращивают зерно"):
        repl_learn(phrase, state)
    repl_learn("сколько стоит чай", state)
    repl_learn("где купить чай", state)
    report = learn.gaps_report(state)
    expect("карта: выбрана самая большая группа",
           "слово «кофе» объединяет 3 слепые зоны" in report
           and "слово «чай» объединяет 2 слепые зоны" not in report,
           report[:300])


def check_report_after_rule() -> None:
    """Кандидат уходит вместе с группой: правило закрыло её всю.

    Пользователь берёт подсказку карты («когда кофе = …») — правило
    закрывает всю группу, и карта больше не поднимает кандидата:
    нечего предлагать. Цикл самоулучшения замкнулся уже на карте
    пробелов, а не только в моменте повтора.
    """
    from agi.console import commands, learn
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_learn("сколько стоит кофе", state)
    repl_learn("где купить кофе", state)
    before = learn.gaps_report(state)
    expect("карта: до правила кандидат есть",
           "Я вижу закономерность" in before, before[:200])
    commands.try_handle("когда кофе = напиток из зёрен", state)
    after = learn.gaps_report(state)
    expect("карта: после правила кандидата нет",
           "Я вижу закономерность" not in after and "Слепых зон нет" in after,
           after[:200])


def check_candidate_e2e() -> None:
    """Сквозная проверка (этап 26): кандидат в живом «чему научиться».

    Живой запуск в собственной папке данных (своё слово «какао», чтобы
    чужие зоны не путали показ): две зоны с общим словом — команда
    «чему научиться» поднимает кандидата над списком; правило из
    подсказки закрывает обе зоны — повторный «чему научиться» уже
    без кандидата.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage26_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        first = run_program("сколько стоит какао\nгде купить какао\n"
                            "чему научиться\nвыход\n")
        expect("карта: живой запуск прошёл чисто",
               first.returncode == 0, first.stderr.strip()[:200])
        expect("карта: кандидат над списком вживую",
               "Я вижу закономерность: слово «какао» объединяет 2 слепые зоны" in first.stdout
               and "«когда какао = ваш ответ» закроет их разом" in first.stdout,
               first.stdout[-600:])
        second = run_program("когда какао = напиток из семян какао-дерева\n"
                            "чему научиться\nвыход\n")
        expect("карта: после правила вживую кандидата нет",
               "Я вижу закономерность" not in second.stdout, second.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 26 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_report_candidate()
    check_report_biggest()
    check_report_after_rule()
    check_candidate_e2e()
