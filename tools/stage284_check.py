# -*- coding: utf-8 -*-
"""Проверки этапа 284: первая встреча пишет вопросный индекс.

Этап родила живая проба ДО кода (tools/probe284_before.py, заморожена
той же сессией): слово вопроса становилось ключом со ВТОРОЙ встречи —
ownmodel.asked вычислял хвост вопроса ДО ответа (проверка knows()
при пустом ещё «отв:»-пространстве), и первая встреча нового предмета
уходила в индекс БЕЗ вопроса. Проба вскрыла и ВТОРОЙ корень: первая
ШАГОВАЯ пара прохода двойника (переход «конец:вид -> первое слово»
из семени вида) мертва всю вторую встречу девственного вида — стык
учится лишь следующим ответом того же вида.

Закрыто этапом 284 (0.275.0), шаг 1 столпа «Поглощение без заминок»
(уровень 10): ownmodel.done пересчитывает хвост вопроса ПОСЛЕ учёбы
цепи — слово, только что зазвучавшее в ответе, уже честный ключ;
проход (ask_words) остаётся ask-времени (спрашивает слово, слышанное
в ПРОШЛЫХ ответах). Живой итог в сценарии-столкновении (мурена
поглощена прежде): осётр поглощается со ВТОРОЙ встречи (было
с 8-й) — стык вида уже выучен прежними ответами, вопросная тройка
теперь пишется первой же встречей. Честная граница: девственный
вид (ответов вида не было вовсе) держится стыком — кривая
[0,0,1,2,...] прежняя (стык — материал следующего шага столпа).

Что проверяется:

1. ПЕРВАЯ ВСТРЕЧА ПИШЕТ: после ОДНОЙ встречи «что ты знаешь про
   осётра» индекс tnexts держит ключ «отв:осётра» с тройками цепи
   (прежде — пусто вовсе).
2. СТОЛКНОВЕНИЕ УСКОРЯЕТСЯ: мурена поглощена (12 встреч), осётр
   выучен уроками — осётр поглощается СО ВТОРОЙ встречи (было
   с 8-й), ответ — предметом вопроса.
3. ПРЕЖНИЙ ПРЕДМЕТ ЦЕЛ: мурена после осётра отвечает муреной.
4. ДЕВСТВЕННЫЙ ВИД — ЧЕСТНАЯ ГРАНИЦА: кривая [0,0,1,2,...] прежняя
   (стык вида мёртв всю вторую встречу — не блокер: ворота этапа
   279 держат работу за ветвью).
5. КРИВАЯ ПРИВЕТСТВИЯ ЦЕЛА: [0,0,1,2,3,4,5,6] — слова «привет»
   в «отв:»-пространстве нет, вопросный этаж кратких видов молчит.
6. ПРОХОД — ASK-ВРЕМЕНИ: ask_words после первой встречи пуст
   (слова в ПРОШЛЫХ ответах не было) — мера честна, самоэхо мертво.

Запуск: python tools/stage284_check.py (или из selfcheck).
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


def check_first_meeting_writes() -> None:
    """1: первая встреча пишет вопросный индекс тройками."""
    from agi.core import ownmodel

    state = _fresh()
    repl_learn("осётр — это рыба", state)
    repl_learn("осётр живёт в реке", state)
    repl_learn("что ты знаешь про осётра", state)
    mark = ownmodel.OwnModel.MARK
    row = state.embed._tnexts.get(mark + "осётра") or {}
    triples = sum(len(bucket) for inner in row.values()
                  for bucket in inner.values())
    expect("284-индекс: первая встреча пишет вопросный ключ",
           mark + "осётра" in state.embed._tnexts and triples >= 10,
           "трой {}".format(triples))
    expect("284-индекс: тройка «всё знаю» ведёт предметом",
           row.get(mark + "всё", {}).get(mark + "знаю")
           == {mark + "осётра": 1},
           str(row.get(mark + "всё", {}).get(mark + "знаю")))


def check_clash_accelerated() -> None:
    """2: столкновение — осётр поглощается со второй встречи."""
    state = _clash_state()
    first_reply, first_reason, _ = repl_learn("что ты знаешь про осётра",
                                              state)
    second_reply, second_reason, _ = repl_learn("что ты знаешь про осётра",
                                                state)
    expect("284-столкновение: первая встреча — ветвь (ворота честны)",
           not first_reason.startswith("поглощение")
           and "осётра" in first_reply, first_reason[:50])
    expect("284-столкновение: ВТОРАЯ встреча — порождение ЦЕЛИКОМ",
           second_reply == "всё, знаю осётра:\nфакты форме слова:\n"
                          "осётра— похоже форму слова осётр, которое\n"
           and second_reason.startswith("поглощение порождением"),
           "{}/{}".format(second_reply[:40], second_reason[:50]))


def check_first_subject_intact() -> None:
    """3: мурена после осётра отвечает муреной."""
    state = _clash_state()
    for _ in range(3):
        repl_learn("что ты знаешь про осётра", state)
    reply, reason, _ = repl_learn("что ты знаешь про мурену", state)
    expect("284-мурена: прежний предмет отвечает собой",
           reply == "всё, знаю мурену:\nфакты форме слова:\n"
                    "мурену— похоже форму слова мурена, которое\n"
           and reason.startswith("поглощение порождением"),
           "{}/{}".format(reply[:40], reason[:40]))


def check_virgin_boundary() -> None:
    """4: девственный вид — кривая (контракт этапа 285).

    До этапа 285 девственный вид держался стыком «конец:вид ->
    первое слово» (мертва всю вторую встречу — [0,0,1,2,...]).
    Этап 285 закрыл стык ВОПРОСНЫМ СЕМЕНЕМ: кривая [0,1,2,3,4,5,
    6,7], поглощение с 4-й встречи (контракт обновлён намеренно,
    прецедент 263→264; проверка семени — tools/stage285_check.py).
    """
    state = _fresh()
    repl_learn("осётр — это рыба", state)
    repl_learn("осётр живёт в реке", state)
    curve = []
    for _ in range(8):
        _, reason, _ = repl_learn("что ты знаешь про осётра", state)
        row = state.twin.rows().get("сводка") or {}
        curve.append(row.get("seqs", 0))
    expect("284-граница: девственная кривая — этап 285 закрыл стык",
           curve == [0, 1, 2, 3, 4, 5, 6, 7], str(curve))


def check_greeting_curve_intact() -> None:
    """5: кривая приветствия цела — вопросный этаж молчит."""
    state = _fresh()
    curve = []
    reply = ""
    reason = ""
    for _ in range(8):
        reply, reason, _ = repl_learn("привет", state)
        row = state.twin.rows().get("рефлекс") or {}
        curve.append(row.get("seqs", 0))
    expect("284-приветствие: кривая дословных цела",
           curve == [0, 0, 1, 2, 3, 4, 5, 6], str(curve))
    expect("284-приветствие: 8-я встреча — проход ЦЕЛИКОМ",
           reply == "здравствуй! агни. чем могу помочь?"
           and reason.startswith("поглощение порождением"),
           "{}/{}".format(reply[:40], reason[:40]))


def check_walk_ask_time() -> None:
    """6: проход — ask-времени (слово слышано в прошлых ответах).

    ЭТАП 286 (ключ корнем; контракт обновлён НАМЕРЕННО — прецедент
    263→264, порог осётра этапа 282): ask_words после первой
    встречи нового предмета больше не пуст — слово вопроса
    разрешается КОРНЕМ (embedstem: «осётра» -> «отв:осётр» той же
    корзины), но АНТИ-САМОЭХО этапа 200 жив: ключом служит только
    слово, жившее в «отв:»-пространстве ДО оборота (слово
    подтверждений уроков — ПРОШЛЫЙ ответ), слово НАСТОЯЩЕГО
    ответа («отв:осётра» — эхо шапки, выученное этим оборотом)
    ключом не служит.
    """
    from agi.core import ownmodel

    state = _fresh()
    repl_learn("осётр — это рыба", state)
    repl_learn("осётр живёт в реке", state)
    mark = ownmodel.OwnModel.MARK
    before = set(state.embed._vocab)
    repl_learn("что ты знаешь про осётра", state)
    asked = state.embed.own.ask_words()
    fresh = [word for word in asked if word not in before]
    expect("284-проход: ask_words — только слова прошлых ответов "
           "(анти-самоэхо жив)",
           asked == [mark + "осётр"] and not fresh,
           "{}/новые={}".format(asked, fresh))


def run_all() -> None:
    """Все проверки этапа 284 (порядок — как в докстринге)."""
    check_first_meeting_writes()
    check_clash_accelerated()
    check_first_subject_intact()
    check_virgin_boundary()
    check_greeting_curve_intact()
    check_walk_ask_time()


if __name__ == "__main__":
    run_all()
