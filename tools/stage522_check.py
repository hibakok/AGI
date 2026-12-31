# -*- coding: utf-8 -*-
"""Проверки этапа 522 — ЖИВОЙ ШАГ БАШНИ: синхронный шаг модели на живом обороте (сессия 304).

Что доказывает (секунды, профиль TINY):
1. ШАГ В МОМЕНТ ОБОРОТА: stream.turn с живым оборотом шагает Башню ГЛАВНОЙ нитью — счётчик
   шагов растёт на число окон оборота без всякого сна и работников; потеря того же окна
   после шага не выше, чем до; мера свежести (tretention) и резервуар не тронуты.
2. СЛИЯНИЕ НЕ ЗАТИРАЕТ: круг работников идёт, главная нить шагнула по обороту; работники
   вернули прежние веса (ничему не научились) — после слияния веса равны «прежние + живой
   шаг» (эталон — тот же шаг из тех же весов и счётчика), а НЕ прежним; очередь повтора пуста.
3. ОТРИЦАТЕЛЬНЫЙ КОНТРОЛЬ: слияние без живого шага возвращает ровно прежние веса (среднее
   одинаковых частей) — поведение этапа 499 не тронуто.
4. БЕЗ КРУГА: круг не идёт — повтора нет, шаг считается один раз; очередь повтора ограничена
   (REDO_MAX) — бесконечный круг не копит окна.
5. ОДНА НИТЬ (без работников): шаг сна идёт своим составом и не повторяет живой шаг.
6. АВАРИЯ: шаг модели падает — оборот не рвёт (0 окон), а окно при идущем круге осталось
   в очереди повтора (шаг будет повторён после слияния).
7. ЖИВОЙ ПУТЬ (checklib.repl_turn, ОЗУ-состояние): оборот реплики шагает Башню главной нити.
Запуск: python3 tools/stage522_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time
from array import array

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("AGI_STREAM_TINY", "1")   # малая модель: проверка — секунды

from agi.stream import towermix  # noqa: E402
from agi.stream.config import TINY  # noqa: E402
from agi.stream.stream import Stream, turn_ids  # noqa: E402

FAILED = []
ASK, HIT = "что такое кит", "кит это зверь"
TEXT = ("кит это зверь и дышит лёгкими в океане всю жизнь плывёт и поёт песню моря синее "
        "и ныряет глубоко и держит дыхание долго и кормит детёныша молоком жирным тёплым "
        "и слушает песню соседей за сотни вёрст моря и идёт за косяком рыбы серебряной")


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def fresh() -> Stream:
    """Свежий Поток профиля TINY с прочитанным текстом (история для контекста оборота)."""
    st = Stream(TINY)
    st.text(TEXT)
    return st


def snapshot(tower) -> dict:
    """Копии всех массивов весов и моментов модели (сравнение до/после)."""
    return {n: array(tower.p[n].typecode, tower.p[n]) for n in tower.p}


def same(one: dict, other: dict, tol: float) -> bool:
    """Одинаковы ли два снимка с точностью tol (максимальная разница по всем массивам)."""
    return all(max(abs(x - y) for x, y in zip(one[n], other[n])) <= tol for n in one)


class _Round:
    """Поддельный круг работников: «идёт», работники вернули ТЕ ЖЕ веса (ничему не научились)."""

    def __init__(self, tower) -> None:
        self.p = snapshot(tower)
        self.steps = 5

    def busy(self) -> bool:
        return True

    def elapsed(self) -> float:
        return 1.0

    def done(self) -> list:
        return [{"weights": [self.p[n] for n in sorted(self.p)], "before": None, "after": None, "progress": ()}]


def windows_of(st: Stream, ids) -> int:
    """Сколько окон шагнёт живой оборот ids на текущей истории Потока."""
    return len(st._tower_windows(st.history[-st.config.tower.ctx:], ids))


def step_checks() -> None:
    """1. Шаг главной нити в момент оборота (без сна и работников)."""
    st = fresh()
    ids = turn_ids(st.vocab, ASK, HIT)
    want = windows_of(st, ids)
    seq = st._tower_windows(st.history[-st.config.tower.ctx:], ids)[-1]
    before = st.tower.loss(seq)
    steps, tokens = st.tower.t, st.ttokens
    st.turn(ASK, HIT)
    after = st.tower.loss(seq)
    check("оборот шагает Башню главной нитью в момент оборота (без сна и работников)",
          want >= 1 and st.tower.t == steps + want and st.tlive_steps == want and st.ttokens >= tokens + want,
          "шагов {} → {}, окон {}".format(steps, st.tower.t, want))
    check("потеря живого окна после шага не выше, чем до", after <= before + 1e-9,
          "{:.3f} → {:.3f}".format(before, after))
    check("мера свежести и резервуар живым шагом не тронуты, модель помечена для записи",
          st.tretention is None and st.trehearse.size() == 0 and st.dirty and not st.tredo)


def merge_checks() -> None:
    """2–4. Слияние круга работников прибавляет живой шаг, а не затирает его."""
    st = fresh()
    ids = turn_ids(st.vocab, ASK, HIT)
    windows = st._tower_windows(st.history[-st.config.tower.ctx:], ids)
    st.tower.t = 20                      # шаги уже были — расписание шага вне разгона
    turn = _Round(st.tower)
    st._tower_pool = turn                # главная нить верит: круг идёт
    before = snapshot(st.tower)
    check("круг идёт: живой шаг сделан, окно встало в очередь повтора",
          st._tower_live(ids) == len(windows) and len(st.tredo) == len(windows) and st.tower.t == 20 + len(windows),
          "в очереди {}".format(len(st.tredo)))
    st._tower_merge(turn, turn.done())
    after = snapshot(st.tower)
    check("слияние: шаги круга и повтор живого шага сочтены, очередь повтора пуста",
          st.tower.t == 20 + len(windows) + turn.steps + len(windows) and not st.tredo, "шагов {}".format(st.tower.t))
    check("слияние НЕ затёрло живой шаг: веса отличны от прежних (среднее ПЛЮС шаг)", not same(after, before, 1e-9))
    for name in before:                  # эталон: прежние веса и моменты, счётчик ПОСЛЕ живого шага и круга, тот же шаг
        st.tower.p[name][:] = before[name]
    st.tower.t = 20 + len(windows) + turn.steps
    for seq in windows:
        st.tower.step(seq)
    check("слияние: веса равны «прежние + живой шаг» (эталон — тот же шаг из тех же весов)",
          same(after, snapshot(st.tower), 1e-9))
    # 3. отрицательный контроль — без живого шага слияние возвращает ровно прежние веса
    st, turn = fresh(), None
    st.tower.t = 20
    turn = _Round(st.tower)
    st._tower_pool = turn
    before = snapshot(st.tower)
    st._tower_merge(turn, turn.done())
    check("контроль: слияние без живого шага возвращает ровно прежние веса (этап 499 не тронут)",
          same(snapshot(st.tower), before, 1e-12) and st.tower.t == 25 and not st.tredo)
    # 4. без круга — повтора нет; при бесконечном круге очередь ограничена
    st = fresh()
    st._tower_live(ids)
    check("без круга: живой шаг один, очередь повтора пуста",
          st.tower.t == len(windows) and not st.tredo and st.tlive_steps == len(windows))
    st, turn = fresh(), _Round(fresh().tower)
    st._tower_pool, turn.p = turn, snapshot(st.tower)
    for _ in range(towermix.REDO_MAX + 10):
        st._tower_live(ids)
    check("очередь повтора ограничена: старшие окна уходят при переполнении",
          len(st.tredo) <= towermix.REDO_MAX, "в очереди {}".format(len(st.tredo)))


def thread_checks() -> None:
    """5–6. Одна нить и авария модели."""
    st = fresh()
    ids = turn_ids(st.vocab, ASK, HIT)
    st._tower_live(ids)
    steps = st.tower.t
    st._tower_sleep(1.0, 1.0)
    check("одна нить: шаг сна идёт своим составом, живой шаг не повторяется",
          st.tower.t == steps + 1 and not st.tredo, "шагов {} → {}".format(steps, st.tower.t))
    st, turn = fresh(), _Round(fresh().tower)
    turn.p = snapshot(st.tower)
    st._tower_pool = turn
    want = windows_of(st, ids)
    real = st.tower.step
    st.tower.step = lambda seq: (_ for _ in ()).throw(ValueError("авария"))
    try:
        broke = st._tower_live(ids) == 0
        st.turn(ASK, HIT)
    finally:
        st.tower.step = real
    check("авария шага: оборот не рвёт (0 окон), окна остались в очереди повтора для шага после слияния",
          broke and len(st.tredo) == 2 * want, "в очереди {}, окон в обороте {}".format(len(st.tredo), want))


def live_checks() -> None:
    """7. Живой путь: оборот repl.turn (ОЗУ-состояние) шагает Башню главной нити."""
    from checklib import repl_turn
    from agi.core.state import AppState
    state = AppState(ram=True)
    steps = state.stream.tower.t
    repl_turn("привет", state)
    check("живой путь: оборот реплики шагает Башню главной нити", state.stream.tower.t > steps,
          "шагов {} → {}".format(steps, state.stream.tower.t))


def run_all() -> int:
    """Все проверки этапа; возврат — число провалов (0 — зелёный)."""
    del FAILED[:]
    began = time.monotonic()
    step_checks()
    merge_checks()
    thread_checks()
    live_checks()
    print("время: {:.1f} с".format(time.monotonic() - began))
    return len(FAILED)


if __name__ == "__main__":
    sys.exit(1 if run_all() else 0)
