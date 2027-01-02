# -*- coding: utf-8 -*-
"""МНОГОЯДЕРНЫЙ СОН УМА: работники-процессы учат Башню ума одновременно (этап 554).

Зачем: уму не хватает опыта больше всего (docs/Ум.md: на 400 тыс. предметов глубина даёт
топ-1 8,3 % против 13,1 % у счёта — трансформеру нужны сотни миллионов строк). Ядро одного
ядра уже у пика AVX2, поэтому единственный крупный резерв опыта на среднем ПК — все ядра.
Нить сна ума (deepsleep.py) учила Башню в одной нити; теперь она раздаёт окна учёбы
работникам-процессам — по образцу сна старой Башни (agi/stream/towerpool.py, этапы 499–501).

Круг: главный процесс берёт из буфера и кольца глубины окна ТЕМ ЖЕ выбором, что одна нить
(deep.windows: сперва новое, затем повтор), раздаёт каждому живому работнику его список
окон и снимок весов; работники учат копии Башни одновременно от одних весов и возвращают
веса; главный заменяет свои веса средним (локальный SGD: моменты Адама усредняются вместе
с весами — правило этапа 499), счётчик шагов Башни растёт на длину круга — расписание шага
(разгон и спад) продолжается, а не начинается заново (правило этапа 508).

Живые шаги главной нити (школа, оборот), сделанные пока круг шёл, главная нить повторяет
поверх среднего (deep.redo_live — правило этапа 522): иначе среднее стёрло бы их.

Круг неблокирующий для главного (poll без ожидания): пауза диалога ждёт не дольше одного
оборота опроса; круг в полёте собирается при следующем разрешении или при закрытии
(drain с потолком). Авария работника — пул закрывается, сон продолжает одна нить (ошибка
записана). Работники создаются ТОЛЬКО из главной нити (процессы — как у старого пула).

Кирпичики: Pooled (примесь Deep: windows — окна круга, redo_live — повтор живых шагов,
note_loss — потеря круга в меру глубины, sleep_workers — живые работники для «статуса»);
PoolSleep(deep, workers): turn() — один оборот «собрать → раздать» (-> усреднённые шаги),
busy(), drain(секунды), close(); auto_workers() — ядра − 1 по памяти ПК.
"""
from __future__ import annotations

import time
from array import array
from typing import List, Optional, Tuple

from ..stream import towerpool

LIVE_CAP = 64          # сколько живых шагов главной нити помнят круг (круг длится секунды, шагов — единицы)
CLOSE_WAIT = 6.0       # потолок ожидания круга в полёте при закрытии (круг d128×4 — около 3 с)


class Pooled:
    """Примесь Deep: материал круга работников и повтор живых шагов поверх среднего."""

    def windows(self, count: int, span: int) -> Tuple[List[array], int]:
        """count окон учёбы подряд тем же выбором, что одна нить (deep._window: сперва новое
        из буфера, затем повтор из кольца). -> (окна, сколько из них — повтор)."""
        out: List[array] = []
        replayed = 0
        with self.lock:
            while len(out) < count:
                got = self._window(span)
                if got is None:
                    break
                out.append(got[0])
                replayed += 1 if got[1] else 0
        return out, replayed

    def redo_live(self) -> int:
        """Живые шаги главной нити, сделанные пока круг шёл, — повторить поверх среднего
        весов (правило этапа 522: среднее плюс живой шаг). Шаги уже сосчитаны — не считать дважды."""
        live, self._live = self._live, []
        for window in live:
            self.engine().step(window)
        return len(live)

    def note_loss(self, loss: float) -> None:
        """Потеря круга (среднее по пробам работников до их шага) — в меру глубины."""
        self.loss = loss if self.loss is None else 0.98 * self.loss + 0.02 * loss


def auto_workers(deep, want: Optional[int] = None) -> int:
    """Сколько работников сна сделать: want (None — все ядра, кроме одного: главный процесс),
    но не больше WORKERS_MAX и столько, сколько копий Башни помещается в бюджет памяти ПК."""
    rows = max(deep.rows, len(deep.names) + 4)
    return towerpool.workers_for_ram(towerpool.auto_workers() if want is None else want, rows, deep.cfg)


class PoolSleep:
    """Работники-процессы сна ума: круг «раздать → счёт → собрать» неблокирующий для главной нити."""

    def __init__(self, deep, workers: int) -> None:
        if workers < 2:
            raise ValueError("работников сна — не меньше двух (один — сон одной нитью)")
        self.deep = deep
        self.workers = workers
        self.per = max(1, towerpool.POOL_TOKENS // deep.cfg.ctx)   # окон на работника за круг
        self.rows = deep.rows
        self.tower = deep.tower                    # этап 566: кора, под которую созданы работники
        self.pool = towerpool.TowerPool(deep.rows, deep.cfg, workers)
        self.errors: List[str] = []
        self.lost: List[str] = []        # погибшие работники (круг доучивается живыми; пул пересоздаётся при следующем разрешении)
        self.rounds = 0            # кругов, чьё среднее вошло в Башню
        self.merged = 0            # шагов, усреднённых из кругов
        self.last_before: Optional[float] = None   # потеря свежих окон круга ДО шага (сырая, без запаздывания меры)
        self._fresh = 0            # свежих окон в круге в полёте
        self._replayed = 0         # окон повтора в круге в полёте
        deep.sleep_workers = workers

    # ---- состояние ----

    def busy(self) -> bool:
        """Круг в полёте."""
        return self.pool.busy()

    def live(self) -> int:
        """Живые работники."""
        return self.pool.live()

    def stale(self) -> bool:
        """Башня перестроена, ВЫРОСЛА (этап 566: иной объект коры) или иной размер строк — работники
        прежней коры не подходят."""
        return self.deep.tower is None or self.deep.tower is not self.tower or self.deep.rows != self.rows

    # ---- круг ----

    def turn(self) -> int:
        """Один оборот: собрать готовый круг (среднее весов -> Башня), затем раздать новый.
        -> усреднённые шаги (0 — круг ещё идёт или учить нечего)."""
        done = self.pool.poll()
        merged = self._merge(done) if done else 0
        if self.pool.errors:                       # авария шага или зависший работник — список старого пула
            self.errors.extend(self.pool.errors)
            self.pool.errors = []
            return merged
        live = self.pool.live()
        if live < self.workers - len(self.lost):   # погибший работник не рвёт круг: среднее с живых, потеря записана
            self.lost.append("работник сна умер (живых {} из {}) — круг доучен живыми, работники пересоздадутся при следующем разрешении".format(
                live, self.workers))
            self.deep.sleep_workers = live
        if self.stale() or self.pool.busy() or not live:
            return merged
        self._dispatch()
        return merged

    def _dispatch(self) -> int:
        """Раздать окна круга живым работникам со снимком весов и счётчиком шагов Башни."""
        deep = self.deep
        with deep.lock:
            span = deep.cfg.ctx + 1
            if len(deep.buf) < span and len(deep.ring) < span:
                return 0
            jobs: List[List[array]] = []
            fresh = replayed = 0
            for _ in range(self.pool.live()):
                got, again = deep.windows(self.per, span)
                fresh += len(got) - again
                replayed += again
                if got:
                    jobs.append(got)
            if not jobs:
                return 0
            tower = deep.engine()
            took = self.pool.dispatch([tower.p[name] for name in sorted(tower.p)], jobs, None, tower.t)
            if took:
                deep.pooled = True
                self._fresh, self._replayed = fresh, replayed
                deep.sleep_workers = took
            return took

    def _merge(self, done: list) -> int:
        """Готовый круг: среднее весов работников -> Башня; счётчики шагов; живые шаги поверх
        среднего; потеря круга — в меру глубины. -> шаги круга."""
        tower = self.deep.tower
        if tower is None:
            return 0
        names = sorted(tower.p)
        parts = [dict(zip(names, r["weights"])) for r in done if r is not None]
        if not parts:
            return 0
        with self.deep.lock:
            towerpool.mean_into(tower, parts, tower._addv, tower._mulv)
            tower.t += self.pool.steps
            self.deep.steps += self._fresh
            self.deep.replayed += self._replayed
            self.deep.pooled = False
            self.deep.redo_live()
            before = [r["before"] for r in done if r is not None and r["before"] is not None]
            if before:
                self.last_before = sum(before) / len(before)
                self.deep.note_loss(self.last_before)
        self.rounds += 1
        self.merged += self._fresh + self._replayed
        return self._fresh + self._replayed

    # ---- конец ----

    def drain(self, seconds: float) -> int:
        """Дождаться круга в полёте (не дольше seconds) и собрать его — перед закрытием."""
        end = time.monotonic() + seconds
        while self.pool.busy() and time.monotonic() < end:
            done = self.pool.poll()
            if done:
                return self._merge(done)
            time.sleep(0.02)
        return 0

    def close(self) -> None:
        """Закрыть работников: круг в полёте собрать (с потолком), живые шаги не терять."""
        self.deep.pooled = False
        self.deep.sleep_workers = 0
        try:
            self.drain(CLOSE_WAIT)
        except Exception:  # noqa: BLE001 — закрытие не должно рвать прощание
            pass
        try:
            self.pool.close()
        except Exception:  # noqa: BLE001
            pass
