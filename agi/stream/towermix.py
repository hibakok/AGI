# -*- coding: utf-8 -*-
"""Шов БАШНИ в Поток: живой взгляд, учёба во сне, доля в смеси, запись на диск (этап 499).

Башня — «Глубокий Поток» (agi/stream/transformer/): декодер-трансформер, единственный
обучаемый взгляд с настоящей глубиной. Здесь она встраивается в живой контур тем же
образом, что Мотор и Внимание:Facade Stream наследует эти методы.

Состояние: tower (модель), tloss (потеря на живой речи — не меряется отдельно, живой
оборот виден только во сне), tretention (потеря сна ДО учёбы на первом круге), tshare
(доля в смеси — учится по потерям: хуже счёта и весов — доля честно к нулю), tcursor и
tepochs (свой курсор по истории: окно ctx целей за шаг сна; первый круг — токены ещё
не слышаны, замер до учёбы честный), ttokens и tspeed (выучено токенов, скорость т/с).

Кирпичики: _tower_init (модель, частоты), _tower_rows (номера -> строки), _tower_sleep
(репетиция из резервуара по прогрессу или окно истории -> замер до учёбы на первом круге,
шаг обучения, доля), _learn_tshare,
_tower_view (контекст, кандидаты -> вероятности), _tower_line (строка «статуса»),
_tower_save/_tower_load (файл stream.tower).
"""
from __future__ import annotations

import time
from array import array
from typing import Dict, List, Optional

from . import towerpool
from .transformer import store as tstorage
from .transformer import Tower

NUMERIC = (FloatingPointError, OverflowError, ZeroDivisionError, ValueError)


class TowerMix:
    """Примесь фасада: всё, что соединяет Башню с потоком опыта."""

    def _tower_init(self) -> None:
        """Создать Башню заданного размера; смещения выхода — логарифмы частот (старт «угадыванием по частоте»)."""
        self.tower = Tower(self.config.vocab_max + 1, self.config.tower, self._motor_priors())
        self.tshare = 0.0
        self.tretention: Optional[float] = None
        self.tcursor = self.config.tower.ctx
        self.tepochs = 0
        self.ttokens = 0
        self.tspeed: Optional[float] = None
        self._tower_pool = None             # работники сна (этап 499) или None
        self._tower_pool_off = False        # работников не будет (выключено или недоступны)
        self._tower_job_tokens = 0          # токенов в круге работников
        self._tower_other: Optional[float] = None   # лучший соперник на последнем окне сна (для доли при сборе)

    def _tower_rows(self, ids: List[int]) -> array:
        """Номера токенов -> строки Башни (корзина редких — одна строка «редкое»)."""
        rare = self.config.vocab_max
        return array("q", [i if i < rare else rare for i in ids])

    def _tower_sleep(self, loss_count: float, loss_weights: Optional[float]) -> None:
        """Шаг сна. С долей rehearse_share — РЕПЕТИЦИЯ: блок из резервуара пожизненного опыта (башня видит
        токены старше окна истории; приоритет блока — учебный прогресс, как у Коры, этап 488); иначе —
        свежее окно истории ctx + 1 токенов от своего курсора (ctx входов, ctx целей); на первом круге —
        замер потери ДО учёбы, доля в смеси учится по этому замеру."""
        ctx = self.config.tower.ctx
        self._tower_other = loss_count if loss_weights is None else min(loss_count, loss_weights)
        pool = self._tower_pool
        if pool is not None:
            self._tower_pool_turn(pool)
            return
        picked = self._rehearse_block()
        if picked is not None:
            lead, win, slot = picked
            seq = self._tower_rows((list(lead) + list(win))[-(ctx + 1):])
            if len(seq) < ctx + 1:
                return
            try:
                before = self.tower.loss(seq)
                t0 = time.process_time()
                self.tower.step(seq)
                after = self.tower.loss(seq)
                spent = time.process_time() - t0
            except NUMERIC:
                return
            self.rehearse.note(slot, before, after, self.background_steps)   # приоритет блока — прогресс
        else:
            if len(self.history) < ctx + 1:
                return
            start = self.tcursor
            if start + ctx + 1 > len(self.history):
                start, self.tepochs = 0, self.tepochs + 1
            seq = self._tower_rows(self.history[start:start + ctx + 1])
            try:
                if self.tepochs == 0:
                    self.tretention = self._ema(self.tretention, self.tower.loss(seq))
                t0 = time.process_time()
                self.tower.step(seq)
                spent = time.process_time() - t0
            except NUMERIC:
                return
            self.tcursor = start + ctx
            if self.tepochs == 0 and self.tretention is not None:
                self._learn_tshare(self.tretention, loss_count if loss_weights is None else min(loss_count, loss_weights))
        self.ttokens += ctx
        self.tspeed = self._ema(self.tspeed, ctx / max(spent, 1e-9))
        self.dirty = True

    # ---- этап 499: многоядерный сон ----
    def tower_wake(self) -> None:
        """Главная нить перед паузой диалога: создать работников многоядерного сна (процесс — только из главной нити)."""
        if self._tower_pool is not None or self._tower_pool_off:
            return
        import threading
        if threading.current_thread() is not threading.main_thread():
            return
        workers = self.config.tower_workers
        if workers < 0:
            workers = towerpool.auto_workers()
        if workers == 0:
            self._tower_pool_off = True
            return
        try:
            self._tower_pool = towerpool.TowerPool(self.tower.rows, self.tower.cfg, workers)
        except Exception:  # noqa: BLE001 — любые аварии создания процессов: сон в одной нити
            self._tower_pool_off = True

    def tower_sleep_end(self) -> None:
        """Прощание: закрыть работников (до записи модели на диск)."""
        pool, self._tower_pool = self._tower_pool, None
        if pool is not None:
            try:
                pool.close()
            except Exception:  # noqa: BLE001
                pass
        self._tower_pool_off = True

    def _tower_pool_turn(self, pool) -> None:
        """Один оборот с работниками: собрать готовый круг (среднее весов -> башня), затем раздать новый."""
        done = pool.poll()
        if done:
            self._tower_merge(pool, done)
        if pool.busy() or self.background.stopping or not pool.live():
            return
        ctx = self.config.tower.ctx
        live = pool.live()
        need = towerpool.POOL_TOKENS
        if len(self.history) < ctx + 1:
            return
        start = self.tcursor
        if start + need * live + ctx > len(self.history):
            start, self.tepochs = 0, self.tepochs + 1
        names = sorted(self.tower.p)
        jobs, weights = [], [self.tower.p[n] for n in names]
        for _ in range(live):
            chunk = self._tower_rows(self.history[start:start + need + ctx])
            start += need
            jobs.append([chunk[s:s + ctx + 1] for s in range(0, len(chunk) - ctx, ctx)])
        if not pool.dispatch(weights, jobs):
            return
        self.tcursor = min(start, len(self.history))
        self._tower_job_tokens = sum(len(j) * ctx for j in jobs)

    def _tower_merge(self, pool, done: list) -> None:
        """Готовый круг: среднее весов работников -> башня; счётчик шагов += шаги круга; скорость; доля на первом круге."""
        parts = [dict(zip(sorted(self.tower.p), r["weights"])) for r in done if r is not None]
        if not parts:
            return
        towerpool.mean_into(self.tower, parts, self.tower._addv, self.tower._mulv)
        self.tower.t += pool.steps
        spent = max(pool.elapsed(), 1e-9)
        self.ttokens += self._tower_job_tokens
        self.tspeed = self._ema(self.tspeed, self._tower_job_tokens / spent)
        first = [r["before"] for r in done if r is not None and r["before"] is not None]
        if first:
            self.tretention = self._ema(self.tretention, sum(first) / len(first))
            if self.tepochs == 0 and self._tower_other is not None:
                self._learn_tshare(self.tretention, self._tower_other)
        self.dirty = True

    def _learn_tshare(self, tloss: float, other: float) -> None:
        """Доля Башни в смеси: чья потеря меньше на одном материале (как у Мотора и Внимания)."""
        weight = 1.0 / (1.0 + pow(2.718281828, min(50.0, tloss - other)))
        self.tshare = weight if self.tshare == 0.0 else 0.9 * self.tshare + 0.1 * weight

    def _tower_view(self, ctx: List[int], syms) -> Dict[int, float]:
        """Вероятности слов-кандидатов по полному словарю Башни для следующего токена после ctx."""
        cfg = self.config.tower
        seq = self._tower_rows(ctx[-cfg.ctx:])
        if not seq:
            return {}
        try:
            each = self.tower.probs_last(seq)
        except NUMERIC:
            return {}
        return {sym: each[min(self._tower_rows([sym])[0], len(each) - 1)] for sym in syms}

    def _tower_line(self) -> str:
        """Часть строки состояния о Башне: шаги, потеря, доля, круги сна, скорость."""
        if self.tower.t == 0 and self.tretention is None:
            return ", башня: ещё не училась ({})".format("эталон Python" if self.tower.errors else "машинный код")
        loss = self.tretention
        speed = "" if self.tspeed is None else ", {:,.0f} т/с".format(self.tspeed).replace(",", " ")
        return ", башня: шагов {}, потеря сна {} (перплексия {:.0f}), доля в смеси {:.0%}, кругов сна {}{}, {}".format(
            self.tower.t, "—" if loss is None else "{:.2f}".format(loss),
            pow(2.718281828, loss) if loss is not None else 0.0,
            self.tshare, self.tepochs, speed, "эталон Python" if self.tower.errors else "машинный код")

    def _tower_save(self) -> None:
        """Записать Башню (авария диска не рвёт запись остального)."""
        try:
            if self.folder is not None:
                tstorage.save(self.tower, str(self.folder / "stream.tower"))
        except OSError:
            pass

    def _tower_load(self) -> None:
        """Прочитать Башню; нет файла или другой размер — Башня остаётся новой."""
        try:
            if self.folder is not None:
                loaded = tstorage.load(str(self.folder / "stream.tower"))
                if loaded.rows == self.tower.rows and loaded.cfg == self.tower.cfg:
                    self.tower = loaded
        except (OSError, ValueError):
            pass
