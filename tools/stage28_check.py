"""Проверки этапа 28 (динамика развития во времени): история встреч.

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage27_check.py. Способность этапа: самооценка, растянутая
во времени, — Агни сравнивает себя с собой между встречами, а не только
внутри одной сессии. В конце встречи программа записывает её итог
(дата, ответов, доля надёжности — core/meets.py в data/meets.json;
правило доли — core/reliability.py, одно место для «статуса»,
«дневника» и итога встречи), при старте баннер вспоминает прошлую
встречу (console/history.py, last_line), «статус» сравнивает эту
встречу с прошлой (status_lines), а при завершении итог и сравнение
называются вслух (finish). Пустая встреча честно не записывается.
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, run_program


def check_meets_unit() -> None:
    """Кирпичик Meets: запись, чтение, честность, потолок истории.

    Пустая встреча не записывается (нечего оценивать), доля честно
    обрезается до 0–100, потолок MAX_MEETS уносит самые старые записи,
    last() помнит последнюю, items() отдаёт всю историю.
    """
    from agi.core import meets as meets_module
    from agi.core.meets import Meets

    history = Meets()
    expect("история: пустая встреча не пишется",
           history.record("01.12.2026 12:30", 0, 50) is False
           and history.last() is None, str(history.items()))
    history.record("01.12.2026 12:30", 2, 50)
    history.record("02.12.2026 18:00", 5, 100)
    last = history.last()
    expect("история: последняя встреча помнится",
           last == ("02.12.2026 18:00", 5, 100), str(last))
    expect("история: доля обрезается до 100",
           history.record("03.12.2026 09:00", 1, 150) is True
           and history.last()[2] == 100, str(history.last()))
    expect("история: доля обрезается до 0",
           history.record("04.12.2026 09:00", 1, -7) is True
           and history.last()[2] == 0, str(history.last()))
    for number in range(meets_module.MAX_MEETS + 10):
        history.record("{}.12.2026 10:00".format(number + 10), 3, 60)
    expect("история: потолок держится",
           len(history.items()) == meets_module.MAX_MEETS,
           str(len(history.items())))


def check_meets_file() -> None:
    """История долговременная: запись переживает перезапуск.

    Файл в изолированной папке (tempfile): записали встречу — новый
    Meets с тем же файлом читает её сам. Битый файл не роняет программу:
    чужой формат молча отбрасывается.
    """
    import os
    import shutil
    import tempfile

    from agi.core.meets import Meets

    folder = tempfile.mkdtemp(prefix="agi_stage28_meets_")
    path = os.path.join(folder, "meets.json")
    try:
        saved = Meets(path=path)
        saved.record("01.12.2026 12:30", 4, 75)
        loaded = Meets(path=path)
        expect("история: встреча пережила перезапуск",
               loaded.last() == ("01.12.2026 12:30", 4, 75), str(loaded.last()))
        broken = Meets(path=path)
        # Битая запись (строка вместо числа) не роняет программу и
        # не попадает в историю: тихие ошибки — правило storage.
        import json
        with open(path, "w", encoding="utf-8") as handle:
            json.dump([["01.12.2026 12:30", "много", 50],
                       ["02.12.2026 12:30", 2, 50]], handle)
        expect("история: битый файл не роняет программу",
               broken.__class__ is Meets, "прочитался")
        reread = Meets(path=path)
        expect("история: битая запись отброшена, целая читается",
               reread.last() == ("02.12.2026 12:30", 2, 50), str(reread.items()))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def check_reliability_share() -> None:
    """Кирпичик reliability.share: доля одна на всех (этап 28).

    До первого ответа доли нет вовсе (None, не 0%); «скорее уверен»
    и «не уверен» в долю не засчитываются; команды считаются
    ответами (цикл диалога считает каждый свой ответ).
    """
    from agi.core import reliability
    from agi.core.state import AppState

    state = AppState(ram=True)
    expect("доля: до ответов — None", reliability.share(state) is None,
           str(reliability.share(state)))
    state.counters.bump("не уверен")
    expect("доля: один неуверенный — 0%", reliability.share(state) == 0,
           str(reliability.share(state)))
    state.counters.bump("уверен")
    state.counters.bump("уверен")
    expect("доля: два уверенных из трёх — 67%",
           reliability.share(state) == 67, str(reliability.share(state)))
    expect("доля: ответов считается три",
           reliability.answers_total(state) == 3, str(reliability.answers_total(state)))


def check_history_texts() -> None:
    """Тексты истории: баннер, «статус», итог — все три момента показа.

    Истории нет — баннер и «статус» честно молчат. История есть —
    баннер называет прошлую встречу с числом ответов в нужной форме,
    «статус» сравнивает доли (увереннее / неувереннее / как в прошлой),
    итог встречи печатает сравнение вслух.
    """
    import contextlib
    import io

    from agi.console import history
    from agi.core.state import AppState

    fresh = AppState(ram=True)
    expect("тексты: истории нет — баннер молчит", history.last_line(fresh) == "",
           history.last_line(fresh))
    expect("тексты: ответов нет — «статус» молчит",
           history.status_lines(fresh) == [], str(history.status_lines(fresh)))

    growing = AppState(ram=True)
    growing.meets.record("01.12.2026 12:30", 2, 50)
    expect("тексты: баннер называет прошлую встречу",
           "В прошлую встречу (01.12.2026 12:30) я дал 2 ответа с надёжностью 50%"
           in history.last_line(growing), history.last_line(growing))
    growing.counters.bump("уверен")
    growing.counters.bump("уверен")
    growing.counters.bump("не уверен")
    status = history.status_lines(growing)
    # Этап 31 (честная поправка на число ответов): growing короткая
    # с обеих сторон (3 и 2 ответа) — сравнение честно помечено.
    expect("тексты: «статус» видит рост — увереннее",
           status == ["— сравнение с прошлой встречей: сейчас надёжность 67% — "
                      "увереннее (тогда было 50%); сейчас только 3 ответа "
                      "и в прошлой только 2 ответа — сравнение приблизительно."],
           str(status))
    fading = AppState(ram=True)
    fading.meets.record("01.12.2026 12:30", 9, 90)
    fading.counters.bump("не уверен")
    expect("тексты: «статус» видит спад — неувереннее",
           "сейчас надёжность 0% — неувереннее (тогда было 90%)"
           in "\n".join(history.status_lines(fading)),
           str(history.status_lines(fading)))
    steady = AppState(ram=True)
    steady.meets.record("01.12.2026 12:30", 3, 50)
    steady.counters.bump("уверен")
    steady.counters.bump("не уверен")
    expect("тексты: равная доля — как в прошлой",
           "сейчас надёжность 50% — как в прошлой (тогда было 50%)"
           in "\n".join(history.status_lines(steady)),
           str(history.status_lines(steady)))
    # Итог: пишется в историю и печатается вслух (пустая — молчит).
    with contextlib.redirect_stdout(io.StringIO()) as printed:
        history.finish(AppState(ram=True))
        expect("тексты: пустая встреча молчит", printed.getvalue() == "",
               printed.getvalue())
        history.finish(growing)
    expect("тексты: итог печатает сравнение вслух",
           "Итог встречи: 3 ответа с надёжностью 67% — увереннее "
           "(в прошлую: 2 ответа, надёжность 50%; сравнение приблизительно "
           "— ответов мало)." in printed.getvalue(),
           printed.getvalue())
    expect("тексты: итог записан в историю",
           growing.meets.last() is not None and growing.meets.last()[1] == 3,
           str(growing.meets.last()))


def check_meets_e2e() -> None:
    """Сквозная проверка (этап 28): динамика в живых запусках.

    Первая встреча честно без строки о прошлой; её итог записывается
    в data/meets.json. Вторая встреча: баннер вспоминает прошлую,
    «статус» сравнивает доли, при завершении итог и сравнение
    называются вслух. «выход» не считается ответом — пустой хвост
    встречи не мешает честной доле.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage28_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        first = run_program("сколько стоит ройбуш\nвыход\n")
        expect("динамика: первая встреча прошла чисто",
               first.returncode == 0, first.stderr.strip()[:200])
        expect("динамика: первая встреча без строки о прошлой",
               "В прошлую встречу" not in first.stdout, first.stdout[:400:])
        expect("динамика: первая встреча записана",
               "Итог встречи: 1 ответ с надёжностью 0%" not in first.stdout,
               first.stdout[-300:])
        second = run_program("сколько стоит ройбуш\nстатус\nвыход\n")
        expect("динамика: баннер вспоминает прошлую встречу",
               "В прошлую встречу (" in second.stdout
               and "я дал 1 ответ с надёжностью 0%" in second.stdout,
               second.stdout[:400:])
        expect("динамика: «статус» сравнивает встречи",
               "сравнение с прошлой встречей" in second.stdout,
               second.stdout[-600:])
        expect("динамика: итог второй встречи назван вслух",
               "Итог встречи: 2 ответа с надёжностью 50% — увереннее" in second.stdout,
               second.stdout[-300:])
        third = run_program("выход\n")
        expect("динамика: пустая встреча не пишется и молчит",
               "Итог встречи" not in third.stdout, third.stdout[-200:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 28 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_meets_unit()
    check_meets_file()
    check_reliability_share()
    check_history_texts()
    check_meets_e2e()
