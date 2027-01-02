# -*- coding: utf-8 -*-
"""МНОГОЯДЕРНЫЙ СОН БАШНИ: работники-процессы, локальный SGD — среднее весов (этап 499; живой опыт — этап 501).

Зачем: опыт — то, чего башне не хватает больше всего (честная мера: доля базы падает
с опытом). На ПК с 4–8 ядрами работники дают во столько же раз больше опыта за то же
время.

Круг: главный процесс собирает окна (towermix._tower_jobs: свежие окна первого прохода,
репетиция блоков резервуара, остаток — слепой круг) и раздаёт каждому живому работнику
его список окон с СЛОТАМИ и текущие веса; работники учат одновременно на разных окнах
от одних весов и возвращают веса; главный заменяет свои веса средним (локальный SGD;
моменты Адама усредняются вместе с весами). Этап 522: живые шаги главной нити, сделанные пока
круг шёл, главный после среднего ПОВТОРЯЕТ (towermix._tower_redo) — среднее плюс живой шаг. Веса идут сообщением (~28 МБ на работника в каждую сторону за
круг; круг из 80 окон длится ~2,7 с — передача около 0 % круга, tools/probe501_pool.py). Среднее считается ядрами
Мотора (addv, mulv), не циклами Python.

Слоты окон (этап 501): None — свежее окно первого прохода (первые четыре таких окна —
проба потери ДО учёбы, для честной меры и доли в смеси); LAP (−1) — слепой круг; число
≥ 0 — блок репетиции: работник возвращает его УЧЕБНЫЙ ПРОГРЕСС (потеря до шага — даром
из step(); после круга — один прямой ход на блок), главный заносит прогресс в резервуар.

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

POOL_TOKENS = 10240     # токенов на работника за круг (80 окон по 128): при 20 окнах передача весов (~28 МБ в обе стороны)
                        # съедала 15 % круга (tools/probe501_pool.py, этап 501), при 80 — около нуля; опыт +21 % на работника
WORKERS_MAX = 8         # больше восьми копий башни среднему ПК не нужно
ROUND_SECONDS = 900.0   # круг дольше — работник завис: его результат больше не ждут
CLOSE_SECONDS = 5.0     # сколько ждать выхода работников при прощании
RAM_BUDGET = 2_500_000_000   # байты на все копии Башни (главная + работники; этап 511): больше — ПК с 8 ГБ начинает менять память на диск
RAM_SHARE = 0.4              # и не больше этой доли оперативной памяти ПК


def total_ram() -> int:
    """Оперативная память ПК в байтах (0 — неизвестна): Linux — sysconf, Windows — GlobalMemoryStatusEx."""
    try:
        if sys.platform.startswith("win32"):
            import ctypes

            class _Status(ctypes.Structure):
                _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
                    (n, ctypes.c_uint64) for n in ("total", "avail", "ptotal", "pavail", "vtotal", "vavail", "ext")]

            st = _Status()
            st.length = ctypes.sizeof(_Status)
            return int(st.total) if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)) else 0
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (ValueError, OSError, AttributeError):
        return 0


def tower_bytes(rows: int, cfg) -> int:
    """Память одной копии Башни в байтах: веса с моментами Адама (3 числа на вес) и плотные
    градиенты (1) — по размерам сети; буферы окна малы и не считаются."""
    d, dff, L, T = cfg.d, cfg.dff, cfg.layers, cfg.ctx
    experts = max(1, getattr(cfg, "experts", 1))   # этап 566: слой смеси — K экспертов
    n = rows * d + T * d + rows * (d + 4) + L * (4 * d * d + 2 * d * dff * experts + 3 * d)
    return 16 * n


def workers_for_ram(workers: int, rows: int, cfg, budget: int | None = None) -> int:
    """Не больше работников, чем копий Башни помещается в бюджет памяти, кроме главной копии
    (минимум один). Бюджет — меньшее из RAM_BUDGET и доли RAM_SHARE памяти ПК (0 — неизвестна)."""
    one = tower_bytes(rows, cfg)
    ram = total_ram()
    room = RAM_BUDGET if budget is not None else min(RAM_BUDGET, int(ram * RAM_SHARE) if ram else RAM_BUDGET)
    return max(1, min(workers, int((budget if budget is not None else room) // one) - 1))


def auto_workers() -> int:
    """Все ядра, кроме одного (главный процесс), но не больше WORKERS_MAX и не меньше одного."""
    return max(1, min(WORKERS_MAX, (os.cpu_count() or 2) - 1))


def _worker(conn, rows: int, cfg) -> None:
    """Тело работника: построить свою башню → круг «получать веса → учить на своих окнах → вернуть веса».

    Слоты: None — свежее (первые 4 идут в пробу потери до учёбы), LAP — слепой круг, число —
    блок репетиции (его прогресс: потеря до шага — среднее по окнам блока, после круга —
    один прямой ход на блок)."""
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
            if len(msg) > 4 and msg[4]:
                tw.t = msg[4]                     # счётчик шагов главного: расписание шага (разгон, спад) продолжается, а не начинается заново (этап 508)
            windows = msg[2]
            slots = msg[3] if len(msg) > 3 and msg[3] is not None else [None] * len(windows)   # нет слотов — все окна свежие
            try:
                probe = [w for w, s in zip(windows, slots) if s is None][:4]
                before = sum(tw.loss(w) for w in probe) / len(probe) if probe else None
                began: dict = {}
                for w, slot in zip(windows, slots):
                    loss = tw.step(w)                    # потеря окна ДО шага — даром
                    if slot is not None and slot >= 0:
                        began.setdefault(slot, []).append(loss)
                shown, progress = set(), []
                for w, slot in zip(windows, slots):       # после круга — один прямой ход на блок
                    if slot is not None and slot >= 0 and slot not in shown:
                        shown.add(slot)
                        progress.append((slot, sum(began[slot]) / len(began[slot]), tw.loss(w)))
                conn.send(("done", [tw.p[name] for name in names], before, None, progress))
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
        self.steps = 0              # шагов в текущем круге (счётчик шагов главного растёт на них)

    # ---- состояние ----
    def busy(self) -> bool:
        return self._round

    def live(self) -> int:
        return sum(1 for p, d in zip(self._procs, self._dead) if not d and p.is_alive())

    def elapsed(self) -> float:
        return time.monotonic() - self._started

    # ---- круг ----
    def dispatch(self, weights: list, jobs: list, slots: Optional[list] = None, steps: int = 0) -> int:
        """Раздать куски: weights — массивы p в порядке имён; jobs — список окон на каждого живого
        работника; slots — слоты окон тем же списком (нет — все окна свежие); steps — счётчик шагов
        главного, с которым работник продолжает расписание шага (этап 508)."""
        if self._round or not jobs:
            return 0
        it, sits = iter(jobs), (iter(slots) if slots is not None else None)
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
                row = next(sits, None) if sits is not None else None
                conn.send(("run", weights, windows, row if row is not None else [None] * len(windows), steps))   # слоты — всегда список
                took += 1
            except (OSError, ValueError):
                self._dead[i] = True
        self._round = True
        self._started = time.monotonic()
        self.steps = max(len(j) for j in jobs)      # шагов круга (окна работников могут быть разной длины)
        return took

    def poll(self) -> Optional[list]:
        """None — круг ещё идёт; иначе результаты по работникам (словарь weights/before/after/progress или None)."""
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
                self._results[i] = {"weights": msg[1], "before": msg[2], "after": msg[3],
                                   "progress": msg[4] if len(msg) > 4 else ()}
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
        try:
            self.poll()                   # этап 550: круг в полёте — собрать: работник, ждущий читателя
        except (OSError, ValueError, EOFError):   # своего ответа (28 МБ), иначе висит в send до конца круга
            pass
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


__all__ = ["TowerPool", "auto_workers", "mean_into", "POOL_TOKENS", "WORKERS_MAX", "tower_bytes", "workers_for_ram",
           "total_ram", "RAM_BUDGET", "RAM_SHARE"]
