# -*- coding: utf-8 -*-
"""МНОГОЯДЕРНЫЙ СОН БАШНИ: работники-процессы, локальный SGD — среднее весов (этап 499).

Зачем: башня учит ~1500 т/с на ядре; опыт — то, чего ей не хватает больше всего
(честная мера: доля базы падает с опытом). На ПК с 4–8 ядрами работники дают во
столько же раз больше опыта за то же время.

Круг: главный процесс раздаёт каждому живому работнику его кусок истории (список
окон по ctx + 1 токенов) и текущие веса; работники УЧАТ simultaneously на разных
кусках от одних весов и возвращают веса; главный заменяет свои веса средним
(локальный SGD; моменты Адама усредняются вместе с весами). Веса идут сообщением
(~30 МБ на работника за круг против ~13 с счёта на круг — общей памяти не нужно).
Среднее считается ядрами Мотора (addv, mulv), не циклами Python.

Кирпичики: auto_workers (ядра -> число работников), _worker (тело работника),
mean_into (среднее весов -> модель), TowerPool (жизненный цикл: dispatch / poll /
close; круг неблокирующий для главного — по образцу motor/attnpool.py).
"""
from __future__ import annotations

import multiprocessing as mp
import os
import sys
import time
from array import array
from typing import Optional

POOL_TOKENS = 2560      # токенов на работника за круг (20 окон по 128): передача весов — малая доля круга
WORKERS_MAX = 8         # больше восьми копий башни среднему ПК не нужно
ROUND_SECONDS = 900.0   # круг дольше — работник завис: его результат больше не ждут
CLOSE_SECONDS = 5.0     # сколько ждать выхода работников при прощании


def auto_workers() -> int:
    """Все ядра, кроме одного (главный процесс), но не больше WORKERS_MAX и не меньше одного."""
    return max(1, min(WORKERS_MAX, (os.cpu_count() or 2) - 1))


def _worker(conn, rows: int, cfg) -> None:
    """Тело работника: построить свою башню → круг «получить веса → учить на своих окнах → вернуть веса»."""
    try:
        from .transformer import Tower
        tw = Tower(rows, cfg)
        names = sorted(tw.p)
        while True:
            msg = conn.recv()
            if msg[0] != "run":
                break
            for name, a in zip(names, msg[1]):
                tw.p[name][:] = a
            windows = msg[2]
            try:
                probe = windows[:4]
                before = sum(tw.loss(w) for w in probe) / len(probe)
                for w in windows:
                    tw.step(w)
                after = sum(tw.loss(w) for w in probe) / len(probe)
                conn.send(("done", [tw.p[name] for name in names], before, after))
            except Exception as error:  # noqa: BLE001 — авария шага сообщается главному, работник жив
                conn.send(("error", "%s: %s" % (type(error).__name__, error)))
    except (EOFError, OSError, KeyboardInterrupt):
        pass
    finally:
        conn.close()


def mean_into(tower, parts: list, addv, mulv) -> int:
    """Среднее весов работников -> tower.p (все сегменты: веса, m, v). -> число усредненных частей."""
    if not parts:
        return 0
    for name in sorted(tower.p):
        dst = tower.p[name]
        dst[:] = parts[0][name] if isinstance(parts[0], dict) else parts[0][sorted(tower.p).index(name)]
        n = len(dst)
        for part in parts[1:]:
            addv(dst, part[name] if isinstance(part, dict) else part[sorted(tower.p).index(name)], n)
        mulv(dst, n, 1.0 / len(parts))
    return len(parts)


class TowerPool:
    """Работники-процессы: круг «раздача → счёт → сбор» неблокирующий для главного процесса."""

    def __init__(self, rows: int, cfg, workers: int) -> None:
        if workers < 1:
            raise ValueError("работников сна — не меньше одного")
        self.workers = workers
        ctx = mp.get_context("fork" if sys.platform.startswith("linux") else "spawn")
        self._procs, self._conns, self._dead = [], [], [False] * workers
        for _ in range(workers):
            parent, child = ctx.Pipe(duplex=True)
            proc = ctx.Process(target=_worker, args=(child, rows, cfg), daemon=True)
            proc.start()
            child.close()
            self._procs.append(proc)
            self._conns.append(parent)
        self._round = False
        self._results: list = []
        self._answered: list = []
        self.errors: list = []
        self._started = 0.0
        self.steps = 0              # шагов на работника в текущем круге (счётчик шагов главного растёт на них)

    # ---- состояние ----
    def busy(self) -> bool:
        return self._round

    def live(self) -> int:
        return sum(1 for p, d in zip(self._procs, self._dead) if not d and p.is_alive())

    def elapsed(self) -> float:
        return time.monotonic() - self._started

    # ---- круг ----
    def dispatch(self, weights: list, jobs: list) -> int:
        """Раздать куски: weights — массивы p в порядке имён; jobs — список окон на каждого живого работника."""
        if self._round or not jobs:
            return 0
        it = iter(jobs)
        took = 0
        self._results = [None] * self.workers
        self._answered = [False] * self.workers
        for i, conn in enumerate(self._conns):
            if self._dead[i] or not self._procs[i].is_alive():
                self._dead[i] = True
                continue
            windows = next(it, None)
            if windows is None:
                self._answered[i] = True
                continue
            try:
                conn.send(("run", weights, windows))
                took += 1
            except (OSError, ValueError):
                self._dead[i] = True
        self._round = True
        self._started = time.monotonic()
        self.steps = len(jobs[0]) if jobs else 0
        return took

    def poll(self) -> Optional[list]:
        """None — круг ещё идёт; иначе результаты по работникам (словарь weights/before/after или None)."""
        if not self._round:
            return []
        import select
        pending = [c for i, c in enumerate(self._conns) if not self._dead[i] and not self._answered[i]]
        if pending:
            ready, _, _ = select.select(pending, [], [], 0)
            for conn in ready:
                i = self._conns.index(conn)
                try:
                    msg = conn.recv()
                except (EOFError, OSError):
                    self._dead[i] = True
                    continue
                self._answered[i] = True
                if msg[0] in ("error", "crash"):
                    self.errors.append(msg[1])
                    if len(self.errors) > 50:
                        self._dead[i] = True
                    continue
                self._results[i] = {"weights": msg[1], "before": msg[2], "after": msg[3]}
        overdue = time.monotonic() - self._started > ROUND_SECONDS
        for i, proc in enumerate(self._procs):
            if not self._answered[i] and not self._dead[i] and (not proc.is_alive() or overdue):
                self._dead[i] = True
                self.errors.append("работник %d: %s" % (i, "завис" if overdue else "умер без ответа"))
                if proc.is_alive():
                    proc.terminate()
        if any(not a and not d for a, d in zip(self._answered, self._dead)):
            return None
        self._round = False
        return self._results

    # ---- конец ----
    def close(self) -> None:
        for conn in self._conns:
            try:
                conn.send(("stop",))
            except (OSError, ValueError):
                pass
        deadline = time.monotonic() + CLOSE_SECONDS
        open_ = list(self._conns)
        import select
        while open_ and time.monotonic() < deadline:
            ready, _, _ = select.select(open_, [], [], 0.1)
            for conn in ready:
                try:
                    conn.recv()
                except (EOFError, OSError):
                    open_.remove(conn)
        for proc in self._procs:
            if proc.is_alive():
                proc.terminate()
                proc.join(1.0)
        for conn in self._conns:
            conn.close()
        self._dead = [True] * self.workers


__all__ = ["TowerPool", "auto_workers", "mean_into", "POOL_TOKENS", "WORKERS_MAX"]
