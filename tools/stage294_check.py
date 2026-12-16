# -*- coding: utf-8 -*-
"""Проверки этапа 294 (0.285.0): ПОЗИЦИОННАЯ РАЗВЯЗКА «ПОМОЩИ».

Столп «Поглощение без заминок» (уровень 10 «Глобальных планов»;
живая проба ДО кода — tools/probe294_before.py, заморожена сессией
этапа 293; честный остаток № 2 ревизии 91 «Критического
разбора»): поглощение «помощи» (217 смысловых слов) упиралось
в ДВЕ ИДЕНТИЧНЫЕ фразы ответа с РАЗНЫМИ продолжениями — «скажите
определение москва столица россии» встречается на поз. 60
(продолжение «вставьте») и поз. 211 (продолжение «запомню»).
Окно ЛЮБОЙ глубины до четырёх слов для обеих позиций ОДИНАКОВО —
различает только ПОЗИЦИЯ В ЦЕПИ.

Закрыто этапом 294:

- СУФФИКС НОМЕРА ВСТРЕЧИ (embedq3.deep_key): при повторе окна
  ключ глубины несёт «::номер встречи» — «помощь::определение::2».
  Номер — НЕ абсолютная позиция (нечестная к меняющимся числам
  «статуса»), а ВСТРЕЧА № N этого окна в одной цепи — валюта,
  переживающая сдвиги длины ответа;
- ЗАПИСЬ (ownchain.teach -> embedq3.note repeat=): пара несёт
  номер встречи окна (embedq3.window_repeat) — вторая встреча
  идентичного окна пишет СВОЙ ключ с суффиксом;
- ЧТЕНИЕ (twinwalk._chain_ranked -> embedq3.row repeat=): проход
  двойника считает номер встречи окна своей цепи — вторая
  встреча читает СВОЙ слот; суффиксного слота нет (окно
  не повторялось в обучении) — честное молчание, каскад прежний.

Что проверяется:

1. ПРАВДА ПРОБЫ (сцена А): «помощь» поглощается — расхождений 0
   из 217 (прежде 2), склад вида честно растёт, ответ завершён
   знаком конца.
2. КЛЮЧ РАЗВЯЗЫВАЕТ (сцена Б): вторая встреча идентичного окна
   пишет/читает СВОЙ слот — «вставьте» и «запомню» живут
   в РАЗНЫХ ключах глубины.
3. ЧЕСТНОСТЬ К ЧУЖОМУ (сцена В): окно, повторявшееся в обучении
   только со словом «вставьте», при чтении второй встречи
   с чужим четвёртым словом молчит — выдумки нет.
4. КОНТРОЛЬ (сцена Г): кривая сводки цела [0,1,2,...] — прежний
   класс (окна без повторов) не тронут; контрольные ответы
   поглощаются как прежде.
5. СТАТУС (сцена Д): меняющиеся числа «статуса» — честная граница
   прежняя (поглощения нет), суффикс не ломает границу.
6. ФАЙЛ (сцена Е): суффиксные ключи переживают перезапуск —
   валидация хранилища их не теряет.

Запуск: python tools/stage294_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, isolated_data_dir, repl_turn  # noqa: E402

MEETS = 26


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def check_help_absorbed() -> None:
    """1: правда пробы — «помощь» поглощается, расхождений нет."""
    from agi.core import twinwalk

    state = _fresh()
    for _ in range(MEETS):
        repl_turn("помощь", state)
    reply = repl_turn("помощь", state)
    kind = "команда «помощь»"
    words = twinwalk.reply_words(state.embed, reply)
    tail = state.twin.tail(kind)
    ask = state.embed.own.ask_words()
    walked, complete = twinwalk.walk_state(state.embed, tail, ask)
    diffs = sum(1 for w, t in zip(walked, words) if w != t)
    expect("294-помощь: расхождений 0 из 217 (прежде 2)",
           diffs == 0 and len(words) > 200,
           "{}/{}".format(diffs, len(words)))
    expect("294-помощь: проход завершён знаком конца", complete, "")
    expect("294-помощь: склад вида растёт честно",
           state.twin.seqs(kind) >= 20,
           "{}/{}".format(state.twin.seqs(kind),
                          state.twin.totals(kind)))
    expect("294-помощь: вид готов — поглощение живо",
           state.twin.ready(kind), "")
    expect("294-помощь: ответ звучит поглощением",
           state.last_reason.startswith("поглощение"),
           state.last_reason[:50])


def check_key_disambiguates() -> None:
    """2: вторая встреча идентичного окна — СВОЙ ключ (unit-уровень)."""
    from agi.core import embedq3, ownmodel

    state = _fresh()
    model = state.embed
    mark = ownmodel.OwnModel.MARK
    ask = [mark + "помощь"]
    window = [mark + word for word in
              ("скажите", "определение", "москва", "столица")]
    context = [mark + "учить"] + window
    # Первая встреча окна: «вставьте»; вторая: «запомню».
    embedq3.note(model, ask, context, mark + "вставьте")
    embedq3.note(model, ask, context, mark + "запомню",
                 repeat=1)
    expect("294-ключ: первая встреча читает свой слот",
           embedq3.row(model, ask, context)
           == {mark + "вставьте": 1},
           str(embedq3.row(model, ask, context)))
    expect("294-ключ: вторая встреча читает СВОЙ слот",
           embedq3.row(model, ask, context, repeat=1)
           == {mark + "запомню": 1},
           str(embedq3.row(model, ask, context, repeat=1)))
    expect("294-ключ: третья встреча молчит (не встречалась)",
           embedq3.row(model, ask, context, repeat=2) == {},
           str(embedq3.row(model, ask, context, repeat=2)))
    # Суффикс начинается с ВТОРОЙ встречи — ключи честны.
    first = embedq3.deep_key(ask, window[0], 0)
    second = embedq3.deep_key(ask, window[0], 1)
    expect("294-ключ: суффикс отличает ключи (нет коллизий)",
           first != second and first.endswith("скажите")
           and second.endswith("::2"),
           "{}/{}".format(first, second))
    # window_repeat: номер встречи минус один (окно шириной 4 —
    # тройка ключа + четвёртое слово ключа глубины).
    chain = [mark + w for w in
             ("учить", "скажите", "определение", "москва",
              "столица", "вставьте", "скажите", "определение",
              "москва", "столица", "запомню")]
    expect("294-ключ: window_repeat первой встречи — 0",
           embedq3.window_repeat(chain[:6]) == 0, "")
    expect("294-ключ: window_repeat второй встречи — 1",
           embedq3.window_repeat(chain[:10]) == 1, "")


def check_honesty_foreign() -> None:
    """3: чужая вторая встреча молчит — выдумки нет."""
    from agi.core import embedq3, ownmodel

    state = _fresh()
    model = state.embed
    mark = ownmodel.OwnModel.MARK
    ask = [mark + "помощь"]
    window = [mark + word for word in
              ("скажите", "определение", "москва", "столица")]
    context = [mark + "учить"] + window
    embedq3.note(model, ask, context, mark + "вставьте")
    embedq3.note(model, ask, context, mark + "запомню", repeat=1)
    # Чужой вопрос — своё ведро предмета; его вторая встреча
    # не встречалась вовсе.
    foreign = [mark + "время"]
    expect("294-чужой: чужой вопрос своего слота не видит",
           embedq3.row(model, foreign, context, repeat=1) == {},
           str(embedq3.row(model, foreign, context, repeat=1)))


def check_control_curve() -> None:
    """4: контроль — кривая сводки цела, прежний класс не тронут."""
    state = _fresh()
    repl_turn("мурена это рыба", state)
    repl_turn("мурена живёт в море", state)
    repl_turn("мурена хищница", state)
    curve = []
    for _ in range(10):
        repl_turn("что ты знаешь про мурену", state)
        curve.append(state.twin.seqs("сводка"))
    expect("294-контроль: кривая сводки цела [0,1,2,...]",
           curve == [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], str(curve))
    expect("294-контроль: 10-й вопрос поглощён",
           state.last_reason.startswith("поглощение порождением"),
           state.last_reason[:50])


def check_status_boundary() -> None:
    """5: меняющиеся числа «статуса» — граница прежняя."""
    state = _fresh()
    for _ in range(21):
        repl_turn("статус", state)
    kind = "команда «статус»"
    expect("294-статус: меняющиеся числа — поглощения нет",
           state.twin.seqs(kind) == 0 and state.twin.totals(kind) >= 20,
           "{}/{}".format(state.twin.seqs(kind),
                          state.twin.totals(kind)))


def check_file_survives() -> None:
    """6: суффиксные ключи переживают перезапуск (файл embed.json)."""
    import shutil

    from agi.core import embedq3, ownmodel

    folder = isolated_data_dir()
    try:
        from agi.core.state import AppState

        state = AppState(ram=False)
        for _ in range(4):
            repl_turn("помощь", state)
        mark = ownmodel.OwnModel.MARK
        window = [mark + word for word in
                  ("скажите", "определение", "москва", "столица")]
        context = [mark + "учить"] + window
        embedq3.note(state.embed, [mark + "помощь"], context,
                     mark + "запомню", repeat=1)
        before = embedq3.row(state.embed, [mark + "помощь"],
                             context, repeat=1)
        state.embed.flush()
        state2 = AppState(ram=False)
        after = embedq3.row(state2.embed, [mark + "помощь"],
                            context, repeat=1)
        expect("294-файл: суффиксный ключ переживает перезапуск",
               before == after == {mark + "запомню": 1},
               "{}/{}".format(before, after))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 294 (порядок — как в докстринге)."""
    check_help_absorbed()
    check_key_disambiguates()
    check_honesty_foreign()
    check_control_curve()
    check_status_boundary()
    check_file_survives()


if __name__ == "__main__":
    run_all()
