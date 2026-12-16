# -*- coding: utf-8 -*-
"""Проверки этапа 279: честность длинных ответов поглощения.

Этап родила живая проба ДО кода (tools/probe279_before.py, сто
восемнадцатая сессия — замеры самодостаточны): готовая «сводка»
звучала ПЕРВОЙ строкой ответа («всё знаю мурену») — факты терялись.
Корень: сверка двойника шла по ПЕРВОЙ строке (валюта модели себя),
а поглощение отдавало работу ЦЕЛИКОМ — мера и дело говорили разными
языками: склад говорил «готова» (6 из 8 первых строк), а ответ
обрезался до трёх слов.

Закрыто этапом 279 (0.270.0), шаг 4 столпа «Поглощение порождением»
(уровень 10): валюта двойника — ВЕСЬ ответ (все строки: нормализация
речи переносит их в пробелы), ворота поглощения — сверка прохода со
ВСЕМИ смысловыми словами настоящего ответа (absorbtwin.taken):
порождение берёт работу только ЦЕЛИКОМ воспроизводимых ответов,
длинные ответы остаются ветви, пока порождение не научится звучать
полно (следующий шаг столпа).

Что проверяется:

1. ВАЛЮТА: смысловые слова ВСЕХ строк ответа входят в сверку двойника.
2. СВОДКА НЕ ТЕРЯЕТ ФАКТЫ (живой оборот): каждый ответ ветви с
   фактами, дословных нет (честные промахи), вид не готов.
3. ВОРОТА: готовый вид НЕ берёт работу ответа, который проход не
   воспроизводит целиком (статистика вида обещает не ЭТОТ ответ).
4. КРАТКИЙ ОТВЕТ БЕРЁТСЯ: кривая приветствия цела, 8-я встреча —
   порождение (ворота пропускают полно воспроизводимый ответ).
5. ПОТОЛОК ПРОХОДА: ответ длиннее TWIN_STEPS слов — честный промах
   (не событие потери, но и не поглощение).
6. СТАТУС ЧЕСТЕН: вид без дословных не называется готовым; мера
   не шумит.
7. ДЕТЕРМИНИЗМ: одинаковый опыт — одинаковая мера.

Запуск: python tools/stage279_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живая реплика: ответ текстом (плоские строки для поиска)."""
    return flat(repl_learn(phrase, state)[0])


def check_currency_is_full_answer() -> None:
    """1: валюта двойника — ВСЕ строки ответа, не первая."""
    from agi.core import absorbtwin

    state = _fresh()
    multi = "всё знаю про мурену\nфакты: мурена это рыба\nживёт в реке"
    words = absorbtwin._reply_words(state.embed, multi)
    first = absorbtwin._reply_words(state.embed, multi.splitlines()[0])
    expect("279-валюта: слова ВСЕХ строк в сверке (рыба — со второй)",
           "рыба" in words and "реке" in words,
           str(words))
    expect("279-валюта: первая строка — только часть ответа",
           len(words) > len(first),
           "{}/{}".format(len(first), len(words)))


def check_summary_keeps_facts() -> None:
    """2: живой оборот сводки — факты живы, промахи честны."""
    state = _fresh()
    repl_learn("мурена — это рыба", state)
    repl_learn("мурена живёт в реке", state)
    full = True
    # Этап 285 (вопросное семя) ускорил порог: встречи 1–3 — ветвь
    # с фактами, встреча 4+ — порождение ТОЙ ЖЕ валютой содержания
    # (дословный проход; контракт обновлён намеренно, прецедент
    # 263→264 — этапы 281/284/285 двигали порог: 8 -> 2/4).
    for meeting in range(7):
        reply = _say("что ты знаешь про мурену", state)
        if meeting < 3:
            full = full and ("рыба" in reply
                            and reply.startswith("Всё, что я знаю"))
        else:
            full = full and reply.startswith("всё, знаю мурену: факты")
    row = state.twin.rows().get("сводка") or {}
    expect("279-сводка: ветвь с фактами до порога, дальше — порождение",
           full, "")
    expect("279-сводка: дословные копятся — длинный ответ берётся",
           row.get("totals", 0) == 7 and row.get("seqs", 0) >= 1,
           str(row))


def check_gate_blocks_unreproducible() -> None:
    """3: ворота — готовый вид не берёт невоспроизводимый ответ."""
    from agi.core import absorbtwin

    state = _fresh()
    for _ in range(8):
        repl_learn("привет", state)
    expect("279-ворота: вид готов (статистика жива)",
           state.twin.ready("рефлекс"),
           str(state.twin.rows().get("рефлекс")))
    long_reply = "здравствуй короткая первая строка\nфакты: мурена рыба\nи ещё строка"
    expect("279-ворота: НЕ воспроизводит целиком — работы не берёт",
           absorbtwin.taken(state, "рефлекс", long_reply) is None,
           repr(long_reply[:40]))


def check_short_answers_still_taken() -> None:
    """4: краткий ответ при готовом виде — порождение живо."""
    state = _fresh()
    curve = []
    for _ in range(8):
        reply, reason, _ = repl_learn("привет", state)
        row = state.twin.rows().get("рефлекс") or {}
        curve.append(row.get("seqs", 0))
    expect("279-поглощение: кривая дословных цела (анти-самоэхо)",
           curve == [0, 0, 1, 2, 3, 4, 5, 6], str(curve))
    expect("279-поглощение: 8-я встреча — проход ЦЕЛИКОМ",
           reply == "здравствуй! агни. чем могу помочь?"
           and reason.startswith("поглощение порождением"),
           "{}/{}".format(reply, reason[:40]))


def check_ceiling_honest_miss() -> None:
    """5: ответ длиннее потолка прохода — честный промах."""
    from agi.core import absorbtwin

    state = _fresh()
    long_single = " ".join("слово{}".format(one) for one in range(12))
    expect("279-потолок: длиннее TWIN_STEPS — промах (не событие)",
           absorbtwin.compare(state.embed, [], long_single) is False,
           "TWIN_STEPS={}".format(absorbtwin.TWIN_STEPS))


def check_status_stays_honest() -> None:
    """6: статус — вид без дословных не назван, мера не шумит.

    Этап 281 закрыл границу этапа 280 (дословные сводки растут):
    тишина статуса держится, пока дословных НЕТ; появившиеся
    дословные сводки называются честно (мера не шумит — было
    «сводка не названа вовсе», контракт обновлён намеренно,
    прецедент 263→264).
    """
    from agi.core import absorbtwin

    state = _fresh()
    repl_learn("мурена — это рыба", state)
    repl_learn("мурена живёт в реке", state)
    # Этап 285 (вопросное семя): дословные со ВТОРОЙ встречи, потому
    # тишина статуса честна лишь ПЕРВУЮ встречу (контракт обновлён
    # намеренно, прецедент 263→264).
    repl_learn("что ты знаешь про мурену", state)
    expect("279-статус: без дословных — тишина (сводка не названа)",
           absorbtwin.status_line(state.twin) == "",
           repr(absorbtwin.status_line(state.twin)))
    repl_learn("что ты знаешь про мурену", state)
    for _ in range(8):
        repl_learn("привет", state)
    line = absorbtwin.status_line(state.twin)
    expect("279-статус: готовый вид назван отдающим работу",
           "работу отдают: рефлекс" in line,
           "'{}'".format(line))


def check_determinism() -> None:
    """7: одинаковый опыт — одинаковая мера."""
    one = _fresh()
    two = _fresh()
    for state in (one, two):
        repl_learn("мурена — это рыба", state)
        repl_learn("мурена живёт в реке", state)
        for _ in range(3):
            repl_learn("что ты знаешь про мурену", state)
        for _ in range(8):
            repl_learn("привет", state)
    expect("279-детерминизм: одинаковый опыт — одинаковый склад",
           one.twin.rows() == two.twin.rows(),
           "{}/{}".format(one.twin.rows(), two.twin.rows()))


def run_all() -> None:
    """Все проверки этапа 279 (вызывается selfcheck через stages)."""
    check_currency_is_full_answer()
    check_summary_keeps_facts()
    check_gate_blocks_unreproducible()
    check_short_answers_still_taken()
    check_ceiling_honest_miss()
    check_status_stays_honest()
    check_determinism()


if __name__ == "__main__":
    run_all()
