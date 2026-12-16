# -*- coding: utf-8 -*-
"""Проверки этапа 277: первое поглощение — вид отвечает порождением.

Этап родила живая проба ДО кода (tools/probe277_before.py, сто
семнадцатая сессия): доля дословных вида «рефлекс» достигла 7 из 9
(0.78 при пороге 0.75 — числа поглощения порядка absorb), но ответ
всё равно строил ШАБЛОН ветви («Здравствуй! Я — …» — строка Python),
склад двойника читал только «статус», фолбэка не существовало:
мера жила вхолостую — ветвь никогда не отдавала работу обучаемому
ядру (прямое попрание требования 8 и R20).

Закрыто этапом 277 (0.268.0), шаг 3 столпа «Поглощение порождением»
(уровень 10): готовность вида — предикат склада TwinStore.ready
(пороги TWIN_MIN/TWIN_SHARE — числа поглощения порядка), ответ
готового вида — проход двойника ЦЕЛИКОМ (absorbtwin.taken: слова
прохода одной строкой, причина «поглощение порождением», «скорее
уверен»), ветвь — фолбэк тупика; откат честен (промах пишет другую
долю, ready перечитывается каждый оборот).

Что проверяется:

1. ГОТОВНОСТЬ: порог тот же дух, что absorb — 3 дословных и доля
   0.75; ниже порога — ложь; детерминизм предиката.
2. ПЕРВОЕ ПОГЛОЩЕНИЕ: живой оборот — приветствие с доказанной долей
   звучит порождением ЦЕЛИКОМ (кривая [0,0,1,2,3,4,5,6] сверься,
   8-я встреча — первый ответ порождением).
3. ФОЛБЭК ТУПИКА: проход пуст — ветвь отвечает своим текстом;
   готовность откатывается сама (доля упала).
4. ОТКАТ ПО МЕРЕ: замусоренный склад (доля ниже порога) — поглощения
   нет, ответ ветви прежний.
5. ЧУЖИЕ ВИДЫ НЕ ТРОГАЮТСЯ: уроки/факты при живом поглощении
   приветствий отвечают текстами ветвей (готовность — свой вид).
6. СВЕРХ УЧЁТА: absorbtwin.note вызван ДО замены (анти-самоэхо):
   счётчик честен против ответа ВЕТВИ, не против собственной замены.
7. СТАТУС: строка называет готовые виды «работу отдают».
8. ДЕТЕРМИНИЗМ: два одинаковых оборота — одинаковые ответы и склады.
9. ПЕРВЫЙ ОБОРОТ СВЕЖЕЙ ПАМЯТИ: пустой склад — ответы прежние
   (поглощение нейтрально при старте).
10. ХРАНЕНИЕ: готовность переживает перезапуск файлом склада.

Запуск: python tools/stage277_check.py (или из selfcheck).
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


def check_ready_thresholds() -> None:
    """1: готовность — пороги absorb: 3 дословных И доля 0.75."""
    from agi.core import absorbtwin

    store = absorbtwin.TwinStore()
    store.note("рефлекс", True)
    store.note("рефлекс", True)
    expect("277-готовность: два дословных — рано (счёт < 3)",
           not store.ready("рефлекс"),
           str(store.rows()))
    store.note("рефлекс", True)
    expect("277-готовность: три из трёх (0.75 нет — 1.0 >= 0.75)",
           store.ready("рефлекс"),
           str(store.rows()))
    store.note("рефлекс", False)
    expect("277-готовность: 3 из 4 (0.75) — готов",
           store.ready("рефлекс"),
           str(store.rows()))
    store.note("рефлекс", False)
    expect("277-готовность: 3 из 5 (0.6) — откат",
           not store.ready("рефлекс"),
           str(store.rows()))
    expect("277-готовность: пустой склад — ложь",
           not absorbtwin.TwinStore().ready("рефлекс"))


def check_first_takeover_live() -> None:
    """2: живой оборот — 8-я встреча звучит порождением."""
    state = _fresh()
    curve = []
    for _ in range(8):
        reply, reason, _ = repl_learn("привет", state)
        row = state.twin.rows().get("рефлекс") or {}
        curve.append((reply.startswith("Здравствуй"),
                      row.get("seqs", 0)))
    # Кривая сверки этапа 276 цела (дословные [0,0,1,2,3,4,5,6]).
    expect("277-кривая: дословные прежние (анти-самоэхо жив)",
           [one for _, one in curve] == [0, 0, 1, 2, 3, 4, 5, 6],
           str(curve))
    # Порог (6 из 8 = 0.75) достигнут на 8-й встрече — 8-й ответ
    # звучит ПОРОЖДЕНИЕМ (не шаблоном ветви).
    expect("277-поглощение: 8-я встреча — ответ порождением",
           not curve[-1][0] and curve[-1][1] == 6,
           str(curve))
    expect("277-поглощение: текст — слова прохода одной строкой",
           reply == "здравствуй! агни. чем могу помочь?",
           repr(reply))


def check_deadend_fallback() -> None:
    """3: тупик прохода — ветвь отвечает своим текстом.

    Этап 281 (парные преемники): тупик требует вынуть и ПАРНЫЙ
    индекс (первый этаж каскада twinwalk) — иначе проход живёт
    парами, и проверка мерит не тупик, а живое поглощение.
    """
    state = _fresh()
    for _ in range(8):
        repl_learn("привет", state)
    # Тупик: хвост вне словарей пар — проход пуст (все этажи).
    tail = state.embed.own.tail_words()
    for word in set(tail):
        state.embed._nexts.pop(word, None)
        state.embed._follows.pop(word, None)
        state.embed._pnexts.pop(word, None)
    reply, reason, _ = repl_learn("привет", state)
    expect("277-фолбэк: тупик — текст ветви прежний",
           reply.startswith("Здравствуй"),
           repr(reply[:40]))
    expect("277-фолбэк: причина — рефлекс (не поглощение)",
           reason.startswith("врождённый рефлекс"),
           reason[:40])
    # Промах уронил долю — готовность откатилась сама.
    row = state.twin.rows()["рефлекс"]
    expect("277-откат: доля упала ниже порога",
           row["seqs"] == 6 and row["totals"] == 9
           and not state.twin.ready("рефлекс"),
           str(row))


def check_dirty_store_no_takeover() -> None:
    """4: замусоренный склад (доля ниже порога) — поглощения нет."""
    state = _fresh()
    repl_learn("привет", state)
    # Чужие данные в складе: доля ниже порога (1 из 10).
    for _ in range(9):
        state.twin.note("рефлекс", False)
    reply, reason, _ = repl_learn("привет", state)
    expect("277-мусор: доля мала — отвечает ветвь",
           reply.startswith("Здравствуй")
           and reason.startswith("врождённый рефлекс"),
           "{}/{}".format(reply[:30], reason[:30]))


def check_other_kinds_untouched() -> None:
    """5: чужие виды при живом поглощении — тексты ветвей."""
    state = _fresh()
    for _ in range(8):
        repl_learn("привет", state)
    lesson = _say("москва — столица россии", state)
    fact = _say("что такое москва", state)
    expect("277-чужие виды: урок — текст ветви",
           "Услышал и запомнил" in lesson, lesson[:50])
    expect("277-чужие виды: факт — текст ветви",
           "Вы сказали в разговоре" in fact, fact[:50])


def check_note_before_takeover() -> None:
    """6: счётчик честен — сверься с ответом ВЕТВИ до замены."""
    state = _fresh()
    for _ in range(7):
        repl_learn("привет", state)
    # 8-я встреча: порог достигнут, ответ — порождение. Счётчик
    # сверься ДО замены (7 дословных из 8 — с ответом ветви).
    reply, reason, _ = repl_learn("привет", state)
    row = state.twin.rows()["рефлекс"]
    expect("277-учёт: сверка с ветвью ДО замены (6 из 8)",
           row == {"seqs": 6, "totals": 8},
           str(row))
    expect("277-учёт: причина называет источник и долю",
           reason.startswith("поглощение порождением"),
           reason[:40])


def check_status_talks_taken() -> None:
    """7: статус называет готовые виды — «работу отдают»."""
    from agi.core import absorbtwin

    state = _fresh()
    for _ in range(8):
        repl_learn("привет", state)
    line = absorbtwin.status_line(state.twin)
    expect("277-статус: готовый вид назван отдающим работу",
           "работу отдают: рефлекс" in line,
           "'{}'".format(line))


def check_determinism() -> None:
    """8: два одинаковых оборота — одинаковые ответы и склады."""
    one = _fresh()
    two = _fresh()
    for _ in range(9):
        repl_learn("привет", one)
        repl_learn("привет", two)
    expect("277-детерминизм: одинаковый опыт — одинаковая мера",
           one.twin.rows() == two.twin.rows(),
           "{}/{}".format(one.twin.rows(), two.twin.rows()))


def check_fresh_memory_untouched() -> None:
    """9: первый оборот свежей памяти — ответ прежний."""
    state = _fresh()
    answer = _say("привет", state)
    expect("277-свежая память: приветствие прежним текстом",
           "Здравствуй! Я — Агни" in answer, answer[:60])


def check_ready_survives_restart() -> None:
    """10: готовность переживает перезапуск файлом склада."""
    import tempfile
    from agi.core import absorbtwin

    with tempfile.TemporaryDirectory() as room:
        path = Path(room) / "twin.json"
        first = absorbtwin.TwinStore(path=path)
        for matched in (True, True, True, True):
            first.note("рефлекс", matched)
        second = absorbtwin.TwinStore(path=path)
        expect("277-хранение: готовность пережила перезапуск",
               second.ready("рефлекс"), str(second.rows()))


def run_all() -> None:
    """Все проверки этапа 277 (вызывается selfcheck через stages)."""
    check_ready_thresholds()
    check_first_takeover_live()
    check_deadend_fallback()
    check_dirty_store_no_takeover()
    check_other_kinds_untouched()
    check_note_before_takeover()
    check_status_talks_taken()
    check_determinism()
    check_fresh_memory_untouched()
    check_ready_survives_restart()


if __name__ == "__main__":
    run_all()
