# -*- coding: utf-8 -*-
"""Проверки этапа 46 (тихий пересмотр в середине встречи):
самоулучшение изнутри — шаг 7 (уровень 9 «Глобальных планов»).

Отдельный модуль мастерской (не часть программы) по прецеденту
tools/stage44_check.py. Способность этапа: рефлексия внутри встречи
(этап 30 — после каждых REFLECT_AFTER фраз) поднимает не только
самый большой пробел с кандидатом-правилом, но и новую закономерность
накопленных фактов (кандидат-факт, этапы 41–43) — тихим пересмотром,
как при прощании (этап 44). Порядок тот же, что в баннере и при
прощании: пробелы важнее гипотез. Строки независимы: зон может
не быть, а закономерность — есть (пользователь научил новому прямо
в диалоге). Показанное слово запоминается (Insights.note, анти-повтор
этапа 43): один кандидат не звучит дважды ни в одном месте показа.
Фразы без источника и прощание на пороге не трогаются (их моменты
уже говорят о пробелах — честно не дублировать).
Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

from checklib import expect, repl_learn, run_program


def _facts_state():
    """Состояние примера: список городов и признаки двух соседей.

    Закономерность та же, что в баннере этапа 41: «берлин» без факта
    стоит в списке «города» с двумя соседями признака «столица».
    """
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("города", "москва париж берлин")
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("париж", "столица франции")
    return state


def check_quiet_brick() -> None:
    """Кирпичик quiet_insight: строка кандидата или молчание (этап 46).

    Фактов-закономерностей нет — пустая строка (пересмотр не шумит).
    Закономерность есть — строка кандидата (тот же текст
    analogy.candidate_text, что в баннере и при прощании), показанное
    слово запоминается: повторный вызов честно молчит (анти-повтор,
    этап 43).
    """
    from agi.console import repl
    from agi.core.state import AppState

    empty = repl.quiet_insight(AppState(ram=True))
    expect("пересмотр: закономерностей нет — молчание", empty == "", empty)

    state = _facts_state()
    line = repl.quiet_insight(state)
    expect("пересмотр: закономерность — строкой кандидата",
           "Я заметил закономерность" in line
           and "запомни берлин = столица …" in line, line)
    expect("пересмотр: показанное слово запомнено",
           state.insights.known("берлин"), str(state.insights.words()))
    expect("пересмотр: повторный вызов молчит (анти-повтор)",
           repl.quiet_insight(state) == "", "")


def check_parting_keeps() -> None:
    """Прощание (этап 44) не изменилось: обёртка над quiet_insight.

    Тот же текст, то же запоминание слова, то же молчание без
    закономерностей — рефлексия середины встречи (этап 46) не тронула
    момент прощания, логика у них одна, места показа — два.
    """
    from agi.console import repl

    state = _facts_state()
    line = repl.parting_insight(state)
    expect("прощание: кандидат звучит как раньше (этап 44)",
           "Я заметил закономерность" in line
           and "запомни берлин = столица …" in line, line)
    expect("прощание: слово запомнено после показа",
           state.insights.known("берлин"), str(state.insights.words()))
    expect("прощание: второй вызов молчит (анти-повтор)",
           repl.parting_insight(state) == "", "")


def check_midmeeting_path() -> None:
    """Путь живой реплики: пересмотр дописывается раз на порог.

    До порога ответ не меняется. На кратной REFLECT_AFTER фразе —
    закономерность дописана к ответу; зон нет — звучит одна (строки
    независимы, как при прощании). Зоны есть — закономерность после
    строки пробела (пробелы важнее гипотез). Следующий порог —
    молчание (анти-повтор). Фраза без источника и прощание на пороге
    не тронуты (их моменты говорят о пробелах сами).
    """
    from agi.console import repl
    from agi.core.state import AppState

    # Зон нет, закономерность есть: 7 фраз — до порога молчание,
    # 8-я — кандидат один, без строки пробела.
    clean = _facts_state()
    clean.lessons.teach("привет", "здравствуйте")
    for _ in range(6):
        repl_learn("привет", clean)                    # фразы 1–6
    r7, rs7, _ = repl_learn("привет", clean)          # фраза 7 — до порога
    expect("середина: до порога ответ не меняется",
           repl.midmeeting_hint(r7, rs7, clean) == r7, r7)
    r8, rs8, _ = repl_learn("привет", clean)          # фраза 8 — порог
    with_line = repl.midmeeting_hint(r8, rs8, clean)
    expect("середина: без зон кандидат звучит один",
           with_line.startswith(r8)
           and "Я заметил закономерность" in with_line, with_line[-250:])
    expect("середина: без зон строка пробела не звучит",
           "Кстати, пока мы разговариваем" not in with_line, with_line[-250:])

    # Зоны и закономерность вместе: пробел раньше гипотезы (порядок
    # тот же, что в баннере и при прощании).
    both = _facts_state()
    both.lessons.teach("привет", "здравствуйте")
    repl_learn("сколько стоит кофе", both)             # фраза 1 — зона
    repl_learn("где купить кофе", both)                # фраза 2 — зона
    for _ in range(5):
        repl_learn("привет", both)                    # фразы 3–7
    reply8, reason8, _ = repl_learn("привет", both)    # фраза 8 — порог
    both_line = repl.midmeeting_hint(reply8, reason8, both)
    gap_at = both_line.find("Кстати, пока мы разговариваем")
    fact_at = both_line.find("Я заметил закономерность")
    expect("середина: пробел и кандидат вместе",
           gap_at != -1 and fact_at != -1, both_line[-400:])
    expect("середина: пробел раньше гипотезы",
           gap_at < fact_at, both_line[-400:])

    # Следующий порог (фраза 16): кандидат уже звучал — молчание
    # пересмотра, строка пробела живёт своей жизнью (этап 30).
    r16, rs16 = None, None
    for _ in range(8):
        r16, rs16, _ = repl_learn("привет", both)      # фразы 9–16
    again = repl.midmeeting_hint(r16, rs16, both)
    expect("середина: на новом пороге кандидат не повторяется",
           "Я заметил закономерность" not in again, again[-300:])
    expect("середина: строка пробела на пороге живёт (этап 30)",
           "Кстати, пока мы разговариваем" in again, again[-300:])

    # Фраза без источника на пороге: подсказки уже зовут учить,
    # пересмотр их не дублирует.
    gap_state = _facts_state()
    gap_state.lessons.teach("привет", "здравствуйте")
    for _ in range(7):
        repl_learn("привет", gap_state)                # фразы 1–7
    g8, g8r, _ = repl_learn("сколько стоит кофе", gap_state)  # фраза 8
    expect("середина: фраза без источника на пороге не тронута",
           repl.midmeeting_hint(g8, g8r, gap_state) == g8, g8[-200:])

    # Прощание на пороге: итог прощания живёт в parting_hint (этапы
    # 27+44), рефлексия середины его не дублирует — но кандидат
    # звучит там (прощание — тоже момент пересмотра).
    bye_state = _facts_state()
    bye_state.lessons.teach("привет", "здравствуйте")
    for _ in range(7):
        repl_learn("привет", bye_state)               # фразы 1–7
    bye8, bye8r, _ = repl_learn("пока", bye_state)     # фраза 8 — прощание
    expect("середина: прощание на пороге не дублировано",
           "пока мы разговариваем" not in
           repl.midmeeting_hint(bye8, bye8r, bye_state), bye8[-120:])
    expect("середина: прощание несёт пересмотр (этап 44)",
           "Я заметил закономерность" in
           repl.parting_hint(bye8, bye8r, bye_state), "см. этап 44")


def check_midmeeting_e2e() -> None:
    """Сквозная проверка (этап 46): тихий пересмотр в живом диалоге.

    Живой запуск: факты с закономерностью научены прямо в этой встрече
    (баннер старта их ещё не видел — они появились после него), зоны
    не накапливаются (все фразы отвечены). Восьмая фраза — порог
    рефлексии: закономерность звучит прямо в ответе, ровно один раз
    (анти-повтор), и прощание «пока» её не повторяет.
    """
    import os
    import shutil
    import tempfile

    folder = tempfile.mkdtemp(prefix="agi_stage46_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        talk = ("запомни города = москва париж берлин\n"
                "запомни москва = столица россии\n"
                "запомни париж = столица франции\n"
                + "привет\n" * 8
                + "пока\n")
        live = run_program(talk)
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        expect("сквозная: закономерность в середине встречи",
               "Я заметил закономерность" in live.stdout, live.stdout[-400:])
        expect("сквозная: кандидат звучит ровно один раз (анти-повтор)",
               live.stdout.count("Я заметил закономерность") == 1,
               str(live.stdout.count("Я заметил закономерность")))
        expect("сквозная: зовёт научить именно слово",
               "запомни берлин = столица …" in live.stdout, live.stdout[-400:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 46 — одной строкой для tools/selfcheck.py.

    Кирпичик против роста selfcheck.py (лимит 500 строк): новый модуль
    этапа открывает свои проверки одной функцией run_all(), и в списке
    STAGE_MODULES появляется одна строка с его именем.
    """
    check_quiet_brick()
    check_parting_keeps()
    check_midmeeting_path()
    check_midmeeting_e2e()
