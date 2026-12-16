# -*- coding: utf-8 -*-
"""Проверки этапа 278: хвост модели себя переживает перезапуск.

Этап родила живая проба ДО кода (tools/probe278_before.py, сто
восемнадцатая сессия): склад двойника переносится файлом
data/twin.json, но готовность вида падала на ПЕРВОМ ЖЕ обороте
новой сессии — 6 из 8 (0.75, готовность) превращались в 6 из 9
(0.667, ложь) на первом «привет» после перезапуска, и поглощение
заново доказывало доказанное (ещё 7 шаблонных ответов). Корень —
хвост модели себя (семя прохода двойника) не хранился вовсе:
пустой хвост -> пустой walk -> честный промах -> доля вниз.

Закрыто этапом 278 (0.269.0), шаг 4 столпа «Поглощение
порождением» (уровень 10): склад двойника хранит хвост последнего
ответа (поле «tail», потолок TWIN_TAIL, валюта — знак «отв:»),
живой оборот записывает его ПОСЛЕ ownmodel.done (absorbtwin.
note_tail: склад зеркалит модель себя), а absorbtwin.note первым
делом возвращает потерянный хвост (restore_tail: пустой хвост
модели себя + непустой склад -> модель перенимает слова склада).

Что проверяется:

1. ХВОСТ В СКЛАДЕ: note_tail пишет слова со знаком, потолок
   срезает, чужие (без знака) не попадают; пустой список — честно.
2. ПЕРЕЖИВАНИЕ ПЕРЕЗАПУСКА: склад файлом — хвост читается теми же
   словами; старый формат этапов 275–277 (без «tail») читается
   пустым хвостом, счётчики живы (эволюция формата, не слом).
3. ВОССТАНОВЛЕНИЕ: restore_tail возвращает хвост модели себя из
   склада; живой хвост не трогает (модель помнит сама); пустой
   склад не выдумывает; идемпотентно.
4. ЖИВОЙ ОБОРОТ: absorbtwin.note при пустом хвосте модели себя
   сначала восстанавливает его (сверка честна от настоящего хвоста).
5. ПОРЯДОК ЗАПИСИ: note_tail ПОСЛЕ ownmodel.done — склад хранит
   хвост последнего ответа, а не предпоследнего.
6. ПЕРВОЕ ПОГЛОЩЕНИЕ НОВОЙ СЕССИИ: два живых состояния, один data
   folder — первое «привет» второй сессии звучит ПОРОЖДЕНИЕМ
   (готовность пережила перезапуск, промаха-обнуления нет).
7. ЧУЖИЕ ВИДЫ НЕ ТРОГАЮТСЯ: уроки при живом хвосте — тексты ветвей.
8. СТАТУС МОЛЧИТ ПО-ПРЕЖНЕМУ: мера не шумит (строка прежней
   честности — готовые виды названы).

Запуск: python tools/stage278_check.py (или из selfcheck).
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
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


def check_tail_in_store() -> None:
    """1: хвост в складе — знак, потолок, мусор."""
    from agi.core import absorbtwin

    # Этап 280 (намеренная смена контракта, прецедент 263→264):
    # хвост пишется СВОЕМУ виду (семейство хвостов — семя прохода
    # вида, знак конца несёт вид) И родовым «tail» (контекст обучения
    # модели себя после перезапуска — restore_tail).
    store = absorbtwin.TwinStore()
    store.note_tail("рефлекс", ["отв:чем", "отв:могу", "отв:помочь"])
    expect("278-хвост: записан теми же словами",
           store.tail_words() == ["отв:чем", "отв:могу", "отв:помочь"],
           str(store.tail_words()))
    store.note_tail("рефлекс", ["отв:раз", "отв:два", "отв:три",
                                 "отв:четыре", "отв:пять"])
    expect("278-хвост: потолок срезает голову (хвост жив)",
           store.tail_words() == ["отв:три", "отв:четыре", "отв:пять"],
           str(store.tail_words()))
    store.note_tail("рефлекс", ["отв:раз", "чистое", "отв:два"])
    expect("278-хвост: чужие (без знака) не попадают",
           store.tail_words() == ["отв:раз", "отв:два"],
           str(store.tail_words()))
    store.note_tail("рефлекс", [])
    expect("278-хвост: пустой ответ честно пуст (не выдумка)",
           store.tail_words() == [], str(store.tail_words()))


def _with_dir():
    """Временная папка данных + живое состояние (как встреча)."""
    from agi.core.state import AppState

    folder = tempfile.mkdtemp(prefix="agi_stage278_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    return folder, saved, AppState()


def _close_dir(folder, saved) -> None:
    """Возвращает AGI_DATA и убирает папку."""
    if saved is None:
        del os.environ["AGI_DATA"]
    else:
        os.environ["AGI_DATA"] = saved
    shutil.rmtree(folder, ignore_errors=True)


def check_tail_survives_restart() -> None:
    """2: хвост переживает перезапуск файлом склада."""
    from agi.core import absorbtwin

    with tempfile.TemporaryDirectory() as room:
        path = Path(room) / "twin.json"
        first = absorbtwin.TwinStore(path=path)
        first.note_tail("рефлекс", ["отв:здравствуй", "отв:агни"])
        second = absorbtwin.TwinStore(path=path)
        expect("278-хранение: хвост пережил перезапуск",
               second.tail_words() == ["отв:здравствуй", "отв:агни"],
               str(second.tail_words()))
        # Этап 280: семейство хвостов по видам переживает вместе
        # с родовым (семя прохода вида — своя запись «tails»).
        expect("278-хранение: хвост вида пережил перезапуск (этап 280)",
               second.tail("рефлекс") == ["отв:здравствуй", "отв:агни"],
               str(second.tail("рефлекс")))
    with tempfile.TemporaryDirectory() as room:
        path = Path(room) / "twin.json"
        path.write_text(json.dumps(
            {"рефлекс": {"seqs": 5, "totals": 6}}), encoding="utf-8")
        old = absorbtwin.TwinStore(path=path)
        expect("278-хранение: старый формат — счётчики живы",
               old.rows() == {"рефлекс": {"seqs": 5, "totals": 6}},
               str(old.rows()))
        expect("278-хранение: старый формат — хвост пуст (эволюция)",
               old.tail_words() == [], str(old.tail_words()))


def check_restore_tail() -> None:
    """3-4: восстановление хвоста — честные правила."""
    state = _fresh()
    from agi.core import absorbtwin

    # Пустой склад — ничего не выдумывает.
    absorbtwin.restore_tail(state)
    expect("278-восстановление: пустой склад — хвост молчит",
           state.embed.own.tail_words() == [],
           str(state.embed.own.tail_words()))
    # Непустой склад + пустая модель — слова перенимаются.
    state.twin.note_tail("рефлекс", ["отв:чем", "отв:могу",
                                      "отв:помочь"])
    absorbtwin.restore_tail(state)
    expect("278-восстановление: хвост вернулся модели себя",
           state.embed.own.tail_words() == ["отв:чем", "отв:могу",
                                            "отв:помочь"],
           str(state.embed.own.tail_words()))
    # Живой хвост модель помнит сама — склад не трогает.
    for _ in range(2):
        repl_learn("москва — столица россии", state)
    live = state.embed.own.tail_words()
    state.twin.note_tail("рефлекс", ["отв:чужое", "отв:слово"])
    absorbtwin.restore_tail(state)
    expect("278-восстановление: живой хвост не тронут",
           state.embed.own.tail_words() == live
           and live != ["отв:чужое", "отв:слово"],
           str(state.embed.own.tail_words()))


def check_note_order_writes_last_tail() -> None:
    """5: note_tail после own.done — склад хранит ПОСЛЕДНИЙ ответ."""
    state = _fresh()
    _say("привет", state)
    # Этап 280: хвост кончается ЗНАКОМ КОНЦА ВИДА (цепь ответа
    # кончается знаком — семя прохода следующей встречи вида).
    expect("278-порядок: склад хранит хвост приветствия",
           state.twin.tail_words() == ["отв:могу", "отв:помочь",
                                       "отв:конец:рефлекс"],
           str(state.twin.tail_words()))
    _say("москва — столица россии", state)
    from agi.core import ownmodel
    expect("278-порядок: склад хранит хвост ПОСЛЕДНЕГО ответа",
           ownmodel.OwnModel.is_end(state.twin.tail_words()[-1]),
           str(state.twin.tail_words()))


def check_first_takeover_after_restart() -> None:
    """6: первое «привет» новой сессии — ПОРОЖДЕНИЕ (главное)."""
    folder, saved, first = _with_dir()
    try:
        for _ in range(8):
            repl_learn("привет", first)
        row = first.twin.rows()["рефлекс"]
        expect("278-перезапуск: сессия 1 — порог достигнут",
               row == {"seqs": 6, "totals": 8}
               and first.twin.ready("рефлекс"), str(row))
        # Перезапуск: модель сохраняется как при прощании (main.run),
        # склад — своим файлом; новое состояние читает то же data.
        first.embed.flush()
        from agi.core.state import AppState

        second = AppState()
        expect("278-перезапуск: склад жив, хвост жив",
               second.twin.rows() == first.twin.rows()
               and second.twin.tail_words() == first.twin.tail_words(),
               "{}/{}".format(second.twin.rows(),
                              second.twin.tail_words()))
        expect("278-перезапуск: хвост модели себя пуст (как встреча)",
               second.embed.own.tail_words() == [],
               str(second.embed.own.tail_words()))
        reply, reason, _ = repl_learn("привет", second)
        expect("278-перезапуск: ПЕРВОЕ приветствие — порождение",
               reply == "здравствуй! агни. чем могу помочь?"
               and reason.startswith("поглощение порождением"),
               "{}/{}".format(reply[:40], reason[:40]))
        row = second.twin.rows()["рефлекс"]
        expect("278-перезапуск: сверка честна (дословно, промаха нет)",
               row == {"seqs": 7, "totals": 9}, str(row))
    finally:
        _close_dir(folder, saved)


def check_other_kinds_untouched() -> None:
    """7: чужие виды при живом хвосте — тексты ветвей."""
    state = _fresh()
    for _ in range(8):
        repl_learn("привет", state)
    lesson = _say("москва — столица россии", state)
    expect("278-чужие виды: урок — текст ветви",
           "Услышал и запомнил" in lesson, lesson[:50])
    fact = _say("что такое москва", state)
    expect("278-чужие виды: факт — текст ветви",
           "Вы сказали в разговоре" in fact, fact[:50])


def check_status_stays_honest() -> None:
    """8: статус прежней честности — мера не шумит."""
    from agi.core import absorbtwin

    state = _fresh()
    expect("278-статус: без дословных — тишина",
           absorbtwin.status_line(state.twin) == "",
           repr(absorbtwin.status_line(state.twin)))
    for _ in range(8):
        repl_learn("привет", state)
    line = absorbtwin.status_line(state.twin)
    expect("278-статус: готовый вид назван отдающим работу",
           "работу отдают: рефлекс" in line, "'{}'".format(line))


def run_all() -> None:
    """Все проверки этапа 278 (вызывается selfcheck через stages)."""
    check_tail_in_store()
    check_tail_survives_restart()
    check_restore_tail()
    check_note_order_writes_last_tail()
    check_first_takeover_after_restart()
    check_other_kinds_untouched()
    check_status_stays_honest()


if __name__ == "__main__":
    run_all()
