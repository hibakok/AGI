# -*- coding: utf-8 -*-
"""Проверки этапа 275: двойник ветви — тихая сверка порождения с ветвями.

Этап родила живая проба ДО кода (tools/probe275_before.py — сто
пятнадцатая сессия, ревизия 75 «Критического разбора»): порождение
из нейро-основы выучивает ЦЕЛИКОМ словарь самого предсказуемого
ответа программы (вечное приветствие рефлекса, 5/5 слов), но НЕ
ВОСПРОИЗВОДИТ его порядком (0 дословных из 3 проходов — ротация
словаря вместо последовательности), и механизма сверки не было
вовсе. Столп «Поглощение порождением» (уровень 10) открыт тем же
этапом: мышление обязано уступать место обучаемому ядру не только
порядком перебора (этап 256), но и СОДЕРЖАНИЕМ ответов.

Закрыто этапом 275 (0.266.0), шаг 1 — ДВОЙНИК ВЕТВИ: жадный проход
порождения от хвоста своей прошлой речи (absorbtwin.walk —
итеративный прогноз полным ранжированным списком, повторы срезаны),
сверка последовательности смысловых слов с настоящим ответом ветви
ДО учёбы этого ответа (анти-самоэхо этапа 200), склад data/twin.json
по видам (валюта absorb), строка «статуса». Зеркало, не руль:
ответы побитово прежние.

Что проверяется:

1-5. СКЛАД: учёт по видам, пустой вид — не событие, файл переживает
   перезапуск, битый файл — пустой склад, чужие значения — игнор;
6-9. ПРОХОД: пустой хвост — пусто, незнакомый хвост — пусто,
   выученная цепь — ДОСЛОВНЫЙ проход, цикл — потолок шагов держит;
10. СВЕРКА: compare на выученной цепи — True, пустой ответ — None,
   молчание порождения — честный False;
11. ЖИВОЙ ОБОРОТ: 8 приветствий — 8 событий вида «рефлекс», дословных 6
   с третьей встречи (контракт обновлён этапом 276 — индекс
   преемников дал двойнику порядок; до этапа — 0, живая граница
   из пробы ДО кода);
12. АНТИ-САМОЭХО: сверка идёт ДО учёбы ответа — после первого
   приветствия событие уже есть, дословного нет (ответ, который
   только что выучился, двойником не «воспроизводится»);
13. ЗЕРКАЛО: ответы живого оборота побитово прежние (приветствие
   звучит тем же текстом);
14. НЕСОБЫТИЯ: вид «прочее» и ответ без смысловых слов не учитываются;
15. СТАТУС: тишина при нуле дословных, честная строка при наличии;
16. ИЗОЛЯЦИЯ: ОЗУ-склады двух состояний не видят чужого опыта.

Запуск: python tools/stage275_check.py (или из selfcheck).
"""
from __future__ import annotations

import json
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


def check_store_counts() -> None:
    """1: учёт по видам — дословные и промахи."""
    from agi.core.absorbtwin import TwinStore

    store = TwinStore()
    store.note("рефлекс", True)
    store.note("рефлекс", False)
    store.note("рефлекс", True)
    store.note("факт", False)
    expect("275-склад: счётчики по видам честны",
           store.seqs("рефлекс") == 2 and store.totals("рефлекс") == 3
           and store.seqs("факт") == 0 and store.totals("факт") == 1,
           str(store.rows()))


def check_store_silent_kind() -> None:
    """2: пустой вид — не событие."""
    from agi.core.absorbtwin import TwinStore

    store = TwinStore()
    store.note("", True)
    expect("275-склад: пустой вид не учитывается",
           store.rows() == {}, str(store.rows()))


def check_store_survives_restart() -> None:
    """3: файл склада переживает перезапуск."""
    from agi.core.absorbtwin import TwinStore

    with tempfile.TemporaryDirectory() as room:
        path = Path(room) / "twin.json"
        first = TwinStore(path=path)
        first.note("рефлекс", True)
        first.note("рефлекс", False)
        second = TwinStore(path=path)
        expect("275-склад: перезапуск переживается файлом",
               second.seqs("рефлекс") == 1
               and second.totals("рефлекс") == 2,
               path.read_text(encoding="utf-8")[:80])


def check_store_broken_file() -> None:
    """4: битый файл — пустой склад."""
    from agi.core.absorbtwin import TwinStore

    with tempfile.TemporaryDirectory() as room:
        path = Path(room) / "twin.json"
        path.write_text("{не json", encoding="utf-8")
        store = TwinStore(path=path)
        expect("275-склад: битый файл читается пустым",
               store.rows() == {} and store.seqs("рефлекс") == 0,
               path.read_text(encoding="utf-8")[:40])


def check_store_foreign_rows() -> None:
    """5: чужие значения (seqs > totals) — игнор."""
    from agi.core.absorbtwin import TwinStore

    with tempfile.TemporaryDirectory() as room:
        path = Path(room) / "twin.json"
        path.write_text(json.dumps(
            {"рефлекс": {"seqs": 5, "totals": 2},
             "факт": {"seqs": 1, "totals": 4}}),
            encoding="utf-8")
        store = TwinStore(path=path)
        expect("275-склад: чужие счётчики игнорируются",
               store.seqs("рефлекс") == 0 and store.totals("факт") == 4
               and store.totals("рефлекс") == 0,
               str(store.rows()))


def _teach_chain(state) -> None:
    """Выучить цепь с единственными продолжениями: море → волна →
    пена → бриз (прямыми парами teach: контекст → слово)."""
    from agi.core.ownmodel import OwnModel

    mark = OwnModel.MARK
    model = state.embed
    model.teach([mark + "море"], [mark + "волна"])
    model.teach([mark + "волна"], [mark + "пена"])
    model.teach([mark + "пена"], [mark + "бриз"])


def check_walk_empty_tail() -> None:
    """6: пустой хвост — пустой проход."""
    from agi.core import absorbtwin

    state = _fresh()
    expect("275-проход: пустой хвост — честное молчание",
           absorbtwin.walk(state.embed, []) == [], "walk([])")


def check_walk_unknown_tail() -> None:
    """7: незнакомый хвост — пусто (нет пар — нет выдумки)."""
    from agi.core import absorbtwin

    state = _fresh()
    walked = absorbtwin.walk(state.embed, ["отв:незнакомое"])
    expect("275-проход: незнакомые слова — пусто",
           walked == [], str(walked))


def check_walk_reproduces_chain() -> None:
    """8: выученная цепь — ДОСЛОВНЫЙ проход порождения."""
    from agi.core import absorbtwin

    state = _fresh()
    _teach_chain(state)
    mark = "отв:"
    walked = absorbtwin.walk(state.embed, [mark + "море"])
    expect("275-проход: цепь воспроизводится дословно",
           walked == ["волна", "пена", "бриз"], str(walked))


def check_walk_step_cap() -> None:
    """9: циклическая цепь — потолок шагов держит (нет вечного цикла)."""
    from agi.core import absorbtwin

    state = _fresh()
    mark = "отв:"
    model = state.embed
    for _ in range(3):
        model.teach([mark + "а"], [mark + "б"])
        model.teach([mark + "б"], [mark + "а"])
    walked = absorbtwin.walk(state.embed, [mark + "а"])
    expect("275-проход: потолок шагов — не зацикливается",
           len(walked) <= absorbtwin.TWIN_STEPS, str(walked))


def check_compare() -> None:
    """10: сверка — True на цепи, None на пустом ответе, False в молчании."""
    from agi.core import absorbtwin

    state = _fresh()
    _teach_chain(state)
    ok = absorbtwin.compare(state.embed, ["отв:море"],
                            "волна пена бриз")
    empty = absorbtwin.compare(state.embed, ["отв:море"], "…")
    miss = absorbtwin.compare(state.embed, ["отв:море"], "бриз волна")
    expect("275-сверка: дословно — True, пусто — None, мимо — False",
           ok is True and empty is None and miss is False,
           "{}/{}/{}".format(ok, empty, miss))


def check_live_greeting_accounted() -> None:
    """11: живой оборот — события вида копятся; дословные растут.

    Контракт обновлён этапом 276 (намеренная смена, прецедент
    263->264): до этапа 276 порядок не держался вовсе (0 дословных
    — граница из пробы ДО кода); индекс преемников (embednext,
    дистанция 0) дал двойнику цепной порядок, и живой оборот копит
    дословные с ТРЕТЬЕЙ встречи (6 из 8: первая — пустой хвост,
    вторая — пара «хвост -> первое слово» ещё не выучена,
    анти-самоэхо этапа 200 жив). Подробнее — tools/stage276_check.py.
    """
    state = _fresh()
    for _ in range(8):
        repl_learn("привет", state)
    expect("275-живой оборот: 8 событий вида «рефлекс», дословных 6 "
           "(с третьей встречи — контракт этапа 276)",
           state.twin.totals("рефлекс") == 8
           and state.twin.seqs("рефлекс") == 6,
           str(state.twin.rows()))


def check_no_self_echo() -> None:
    """12: анти-самоэхо — сверка ДО учёбы ответа."""
    state = _fresh()
    repl_learn("привет", state)   # хвост пуст — двойник молчит, промах
    expect("275-анти-самоэхо: первое приветствие уже событие, "
           "дословного нет (хвост был пуст, ответ не сверял сам себя)",
           state.twin.totals("рефлекс") == 1
           and state.twin.seqs("рефлекс") == 0,
           str(state.twin.rows()))


def check_mirror_not_wheel() -> None:
    """13: зеркало, не руль — ответы живого оборота прежние."""
    state = _fresh()
    answer = _say("привет", state)
    expect("275-зеркало: приветствие звучит прежним текстом",
           "Здравствуй! Я — Агни" in answer, answer[:70])


def check_not_events() -> None:
    """14: «прочее» и ответ без смысловых слов — не события."""
    from agi.core import absorbtwin

    state = _fresh()
    absorbtwin.note(state, "прочее", "море синее")
    absorbtwin.note(state, "рефлекс", "…")
    expect("275-несобытия: «прочее» и пустой ответ не копятся",
           state.twin.rows() == {}, str(state.twin.rows()))


def check_status_line() -> None:
    """15: статус молчит при нуле, честен при наличии."""
    from agi.core import absorbtwin
    from agi.core.absorbtwin import TwinStore

    silent = TwinStore()
    talkative = TwinStore()
    talkative.note("рефлекс", True)
    talkative.note("рефлекс", False)
    line = absorbtwin.status_line(talkative)
    # Этап 286 (покорневая сверка): валюта двойника — корни,
    # строка честно говорит «покорневых» (слово «дословных» ушло
    # вместе с дословной сверкой; контракт обновлён намеренно —
    # прецедент 263→264).
    expect("275-статус: тишина без воспроизведений, строка с ними",
           absorbtwin.status_line(silent) == ""
           and "рефлекс" in line and "1 покорнев" in line
           and "из 2" in line,
           "'{}'".format(line))


def check_ram_isolation() -> None:
    """16: ОЗУ-склады изолированы — чужой опыт не виден."""
    one = _fresh()
    two = _fresh()
    repl_learn("привет", one)
    expect("275-изоляция: второй склад не видит первого",
           one.twin.totals("рефлекс") >= 1
           and two.twin.rows() == {},
           "{}/{}".format(one.twin.rows(), two.twin.rows()))


def run_all() -> None:
    """Все проверки этапа 275 (вызывается selfcheck через stages)."""
    check_store_counts()
    check_store_silent_kind()
    check_store_survives_restart()
    check_store_broken_file()
    check_store_foreign_rows()
    check_walk_empty_tail()
    check_walk_unknown_tail()
    check_walk_reproduces_chain()
    check_walk_step_cap()
    check_compare()
    check_live_greeting_accounted()
    check_no_self_echo()
    check_mirror_not_wheel()
    check_not_events()
    check_status_line()
    check_ram_isolation()


if __name__ == "__main__":
    run_all()
