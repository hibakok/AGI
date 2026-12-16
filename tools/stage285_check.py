# -*- coding: utf-8 -*-
"""Проверки этапа 285: вопросное семя — стык девственного вида.

Этап родила живая проба ДО кода (tools/probe285_before.py, заморожена
той же сессией; остаток № 1 ревизии 83): первая ШАГОВАЯ пара прохода
двойника — переход «конец:вид -> первое слово» из семени вида —
мертва всю вторую встречу ДЕВСТВЕННОГО вида (стык честно учится лишь
следующим ответом того же вида), и проход не мог сделать НИ ШАГА:
кривая девственного предмета [0,0,1,2,3,4,5,6] платила вторую
встречу, тогда как столкновение (этап 284) брало порог со 2-й.

Закрыто этапом 285 (0.276.0), шаг 2 столпа «Поглощение без заминок»
(уровень 10): НОВЫЙ индекс ВОПРОСНОГО СЕМЕНИ — НОВЫЙ модуль agi/
core/embedfirst.py («слово вопроса -> первое слово ответа»,
хранение — поле «qfirsts» файла embed.json, старый файл без поля
читается пустым) + запись ownmodel.done ТЕМ ЖЕ шагом, что учит
цепь (ПОСЛЕ сверки — анти-самоэхо жив) + чтение twinwalk.walk
при МЁРТВОМ первом шаге (фолбэк — только ПЕРВЫЙ шаг: семя не
подменяет цепь, лишь сеет начало). Живой итог: девственная кривая
[0,1,2,3,4,5,6,7] — ПОГЛОЩЕНИЕ С 4-Й ВСТРЕЧИ (было с 8-й),
математический минимум порога (TWIN_MIN=3 дословных из 4).

Что проверяется:

1. СЕМЯ ПИШЕТСЯ С ПЕРВОЙ ВСТРЕЧИ: qfirsts[«отв:осётра»] держит
   «отв:всё» после ОДНОЙ встречи (прежде — индекса не было).
2. ДЕВСТВЕННАЯ КРИВАЯ УСКОРЕНА: [0,1,2,3,4,5,6,7], 4-я встреча —
   порождение ЦЕЛИКОМ (было [0,0,1,2,...] с поглощением с 8-й).
3. СТОЛКНОВЕНИЕ ПРЕЖНЕЕ: осётр после поглощённой мурены — со 2-й
   встречи (этап 284 жив), мурена после осётра отвечает муреной.
4. ПРИВЕТСТВИЕ ЦЕЛО: [0,0,1,2,3,4,5,6] — слова «привет» в
   «отв:»-пространстве нет, вопросный этаж кратких видов молчит.
5. СЕМЯ — ТОЛЬКО ПЕРВЫЙ ШАГ: тупик в СЕРЕДИНЕ цепи не сеет
   начала заново (посевной фолбэк жив лишь при пустом marked —
   частичный проход честен, выдумки нет).
6. БЕЗ ВОПРОСА МОЛЧИТ: пустой ask — индекс не пишется и не
   читается (вопросные индексы молчат без вопроса, договор 282).
7. ХРАНЕНИЕ: поле «qfirsts» переживает запись и чтение; старый
   файл без поля читается пустым индексом (эволюция формата).
8. ДЕТЕРМИНИЗМ: одинаковый опыт — одинаковый индекс и склад.

Запуск: python tools/stage285_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _virgin_state():
    """Живое состояние: осётр выучен уроками, вид ещё девственен."""
    state = _fresh()
    repl_learn("осётр — это рыба", state)
    repl_learn("осётр живёт в реке", state)
    return state


def _clash_state():
    """Живое состояние столкновения: мурена поглощена, осётр выучен."""
    state = _fresh()
    repl_learn("мурена — это рыба", state)
    repl_learn("мурена живёт в реке", state)
    for _ in range(12):
        repl_learn("что ты знаешь про мурену", state)
    repl_learn("осётр — это рыба", state)
    repl_learn("осётр живёт в реке", state)
    return state


def check_seed_written() -> None:
    """1: семя пишется с первой встречи."""
    from agi.core import ownmodel

    state = _virgin_state()
    repl_learn("что ты знаешь про осётра", state)
    mark = ownmodel.OwnModel.MARK
    seed = state.embed._qfirsts.get(mark + "осётра")
    expect("285-семя: первая встреча пишет «вопрос -> первое слово»",
           seed == {mark + "всё": 1}, str(seed))


def check_virgin_accelerated() -> None:
    """2: девственная кривая [0,1,2,...], поглощение с 4-й."""
    state = _virgin_state()
    curve = []
    reply = ""
    reason = ""
    for meeting in range(1, 9):
        reply, reason, _ = repl_learn("что ты знаешь про осётра", state)
        row = state.twin.rows().get("сводка") or {}
        curve.append(row.get("seqs", 0))
        if meeting == 3:
            expect("285-девственная: 3-я встреча — дословных 2 (порог близок)",
                   row.get("seqs", 0) == 2 and not reason.startswith(
                       "поглощение"), str(row))
        if meeting == 4:
            # ЭТАП 290 (намеренное обновление контракта, прецедент
            # 263->264; ПОТОЧНОСТЬ ПОГЛОЩЕНИЯ): сводка ЦЕЛИКОМ —
            # с хвостом факта, который прежде срезал WORD_CAP.
            expect("285-девственная: 4-я встреча — ПОРОЖДЕНИЕ ЦЕЛИКОМ",
                   reason.startswith("поглощение порождением")
                   and reply == "всё, знаю осётра:\nфакты форме слова:\n"
                                "осётра— похоже форму слова осётр, которое "
                                "знаю:\nсказали разговоре: осётр— рыба.",
                   "{}/{}".format(reply[:40], reason[:45]))
    expect("285-девственная: кривая [0,1,2,3,4,5,6,7]",
           curve == [0, 1, 2, 3, 4, 5, 6, 7], str(curve))


def check_clash_intact() -> None:
    """3: столкновение прежнее — со 2-й встречи, прежний предмет цел."""
    state = _clash_state()
    repl_learn("что ты знаешь про осётра", state)
    _, reason, _ = repl_learn("что ты знаешь про осётра", state)
    expect("285-столкновение: осётр со 2-й встречи (этап 284 жив)",
           reason.startswith("поглощение порождением"),
           reason[:50])
    reply, reason_m, _ = repl_learn("что ты знаешь про мурену", state)
    expect("285-столкновение: мурена отвечает муреной",
           reply == "всё, знаю мурену:\nфакты форме слова:\n"
                    "мурену— похоже форму слова мурена, которое знаю:\n"
                    "сказали разговоре: мурена— рыба."
           and reason_m.startswith("поглощение порождением"),
           "{}/{}".format(reply[:40], reason_m[:40]))


def check_greeting_intact() -> None:
    """4: кривая приветствия цела — семя кратких видов молчит."""
    state = _fresh()
    curve = []
    reply = ""
    reason = ""
    for _ in range(8):
        reply, reason, _ = repl_learn("привет", state)
        row = state.twin.rows().get("рефлекс") or {}
        curve.append(row.get("seqs", 0))
    expect("285-приветствие: кривая дословных цела",
           curve == [0, 0, 1, 2, 3, 4, 5, 6], str(curve))
    expect("285-приветствие: 8-я встреча — проход ЦЕЛИКОМ",
           reply == "здравствуй! агни. чем могу помочь?"
           and reason.startswith("поглощение порождением"),
           "{}/{}".format(reply[:40], reason[:40]))


def check_seed_first_step_only() -> None:
    """5: тупик в середине цепи не сеет начала заново."""
    from agi.core import absorbtwin, ownmodel

    state = _fresh()
    own = state.embed.own
    own.done("море берег")
    mark = ownmodel.OwnModel.MARK
    # Посаженное семя без продолжения: первый шаг — семя (тупик
    # стыка: у одиночного ответа конец вида без наследника), второй —
    # тупик (продолжений «отв:да» нет) — честный ЧАСТИЧНЫЙ проход,
    # начала заново не бывает (выдумки нет).
    state.embed._qfirsts[mark + "море"] = {mark + "да": 2}
    seed = own.tail_words()
    walked = absorbtwin.walk(state.embed, seed, [mark + "море"])
    expect("285-семя: даёт только ПЕРВЫЙ шаг тупика",
           walked == ["да"], str(walked))


def check_no_question_silent() -> None:
    """6: без вопроса индекс молчит — и записью, и чтением."""
    from agi.core import embedfirst, ownmodel

    state = _fresh()
    own = state.embed.own
    before = dict(state.embed._qfirsts)
    own.done("море берег")  # без asked() — вопроса нет
    expect("285-без вопроса: пустой ask ничего не пишет",
           state.embed._qfirsts == before and not state.embed._qfirsts,
           str(state.embed._qfirsts))
    expect("285-без вопроса: row_first молчит",
           embedfirst.row_first(state.embed, []) == [], "пусто")


def check_storage_roundtrip() -> None:
    """7: поле «qfirsts» переживает запись и чтение."""
    import json
    import tempfile

    from agi.core import embed as embedmod, embedparts, ownmodel

    folder = tempfile.mkdtemp(prefix="agi_stage285_")
    path = Path(folder) / "embed.json"
    state = _virgin_state()
    repl_learn("что ты знаешь про осётра", state)
    mark = ownmodel.OwnModel.MARK
    row = state.embed._qfirsts.get(mark + "осётра")
    state.embed._path = path
    embedparts.wire_save(state.embed)
    second = embedmod.Embed(path)
    expect("285-хранение: семя переживает запись и чтение",
           row is not None and second._qfirsts.get(mark + "осётра") == row,
           "{}/{}".format(row, second._qfirsts.get(mark + "осётра")))
    # Старый файл без поля: индекс читается пустым (эволюция формата).
    data = json.loads(path.read_text(encoding="utf-8"))
    data.pop("qfirsts")
    path.write_text(json.dumps(data, ensure_ascii=False),
                    encoding="utf-8")
    third = embedmod.Embed(path)
    expect("285-хранение: старый файл без поля — пустой индекс",
           third._qfirsts == {}, str(third._qfirsts))


def check_determinism() -> None:
    """8: одинаковый опыт — одинаковый индекс и склад."""
    def build():
        state = _virgin_state()
        for _ in range(3):
            repl_learn("что ты знаешь про осётра", state)
        return state

    one = build()
    two = build()
    expect("285-детерминизм: одинаковый опыт — одинаковый индекс",
           one.embed._qfirsts == two.embed._qfirsts,
           "{}/{}".format(one.embed._qfirsts, two.embed._qfirsts))
    expect("285-детерминизм: одинаковый склад",
           one.twin.rows() == two.twin.rows(),
           "{}/{}".format(one.twin.rows(), two.twin.rows()))


def run_all() -> None:
    """Все проверки этапа 285 (порядок — как в докстринге)."""
    check_seed_written()
    check_virgin_accelerated()
    check_clash_intact()
    check_greeting_intact()
    check_seed_first_step_only()
    check_no_question_silent()
    check_storage_roundtrip()
    check_determinism()


if __name__ == "__main__":
    run_all()
