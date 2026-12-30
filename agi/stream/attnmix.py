# -*- coding: utf-8 -*-
"""Шов ВНИМАНИЯ в Поток: живой замер, учёба во сне, доля в смеси, запись на диск (этап 495).

Фасад Stream наследует эти методы. Состояние: attn (сеть «Внимание» — вложения,
вход-тройка соседей, многоголовое внимание по окну ctx, скрытый слой, выход на
весь словарь; agi/stream/motor/attn.py), aloss (потеря на живой речи по ПОЛНОМУ
словарю), aretention (потеря сна до учёбы), ashare (доля в смеси — учится по
потерям против счёта и весов: хуже — доля честно к нулю), absorb_a (доля живой
речи, предсказанной вниманием уверенно), acursor и aepochs (свой курсор по
истории: окно batch токенов за шаг сна; первый круг — токены ещё не слышаны,
замер до учёбы честный).

Кирпичики: _attn_init (сеть, частоты, стартовые смещения), _attn_feed
(таблица соперников по выросшему словарю), _attn_measure (оборот -> средняя
потеря без учёбы), _attn_sleep (окно истории -> замер до учёбы, шаг обучения),
_learn_ashare (доля в смеси), _attn_view (контекст, кандидаты -> вероятности),
_attn_line (строка «статуса»), _attn_save/_attn_load (файл stream.attn).
Номера строк и частоты общие с Мотором (_motor_rows, _motor_counts, _motor_priors).

Этап 497 — МНОГОЯДЕРНЫЙ СОН: workers сна — процессы (agi/stream/motor/attnpool.py).
attn_wake (главная нить, из Background.resume) создаёт их; тогда _attn_sleep
РАЗДАЁТ работникам куски истории (POOL_TOKENS токенов каждому) и не ждёт —
остальной сон идёт дальше; готовый круг собирает _attn_merge: среднее весов
работников, потеря первого круга, доля в смеси. config.attn_workers: -1 — по
числу ядер (все, кроме одного), 0 — сон в одной нити (прежний путь), k — k
работников. attn_sleep_end (из Background.stop) закрывает работников до записи
модели на диск.
"""
from __future__ import annotations

import random
import threading
import time
from typing import Dict, Optional

from .attnmix_config import ATTN_MEASURE, NUMERIC
from .motor.attn import Attn
from .motor import attnpool, attnstore
from .weights import SURE_LOG

__all__ = ["AttnMix", "ATTN_MEASURE", "NUMERIC"]


class AttnMix:
    """Примесь фасада: всё, что соединяет Внимание с потоком опыта."""

    def _attn_init(self) -> None:
        """Создать Внимание заданного размера; частоты — в таблицу соперников и стартовые смещения."""
        self.attn = Attn(self.config.vocab_max + 1, self.config.attn)
        self.ashare = 0.0
        self.aloss: Optional[float] = None
        self.aretention: Optional[float] = None
        self.absorb_a: Optional[float] = None
        self.acursor = self.config.attn.ctx
        self.aepochs = 0
        self._attn_pool = None                 # работники сна (этап 497) или None
        self._attn_pool_off = False            # работников не будет (выключено или недоступно)
        self._attn_feedgen = 0                 # поколение частот (меняется с ростом словаря)
        self.atokens = 0                       # токенов, выученных работниками
        self.aspeed: Optional[float] = None    # их скорость, т/с (живая: с паузами диалога)
        self._attn_feed()
        self.attn.set_priors(self._motor_priors())

    def _attn_feed(self) -> None:
        """Обновить таблицу соперников (словарь растёт — частоты меняются)."""
        self._attn_feedgen += 1
        try:
            self.attn.set_counts(self._motor_counts())
        except NUMERIC:
            pass

    # ---- этап 497: работники сна ----
    def attn_wake(self) -> None:
        """Главная нить перед паузой диалога: создать работников многоядерного сна.

        Породить процесс из нити фона небезопасно — поэтому только главная нить;
        повторные вызовы ничего не делают. Работники недоступны (платформа, квота)
        — сон остаётся в одной нити, как прежде."""
        if self._attn_pool is not None or self._attn_pool_off:
            return
        if threading.current_thread() is not threading.main_thread():
            return
        workers = self.config.attn_workers
        if workers < 0:
            workers = attnpool.auto_workers()
        if workers == 0:
            self._attn_pool_off = True
            return
        try:
            self._attn_pool = attnpool.AttnPool(self.attn, workers)
        except Exception:  # noqa: BLE001 — любые аварии создания процессов: сон в одной нити
            self._attn_pool_off = True

    def attn_sleep_end(self) -> None:
        """Прощание: закрыть работников (до записи модели на диск)."""
        self._attn_pool_close()
        self._attn_pool_off = True

    def _attn_pool_close(self) -> None:
        pool, self._attn_pool = self._attn_pool, None
        if pool is not None:
            try:
                pool.close()
            except Exception:  # noqa: BLE001 — завершение не должно рвать прощание
                pass

    def _attn_merge(self, pool, done: list, loss_count: float, loss_weights: Optional[float]) -> None:
        """Готовый круг: среднее весов работников -> в модель; потеря первого круга -> доля в смеси; скорость."""
        results = [r for r in done if r is not None]
        if not results:
            return
        first = [r["before"] for r in results if r["before"] is not None]
        if first:
            self.aretention = self._ema(self.aretention, sum(first) / len(first))
        attnpool.mean_into(self.attn, [r["weights"] for r in results], [r["touch"] for r in results])
        self.attn.t = sum(r["t"] for r in results) // len(results)
        spent = max(pool.elapsed(), 1e-6)
        self.atokens += self._attn_job_tokens
        self.aspeed = self._ema(self.aspeed, self._attn_job_tokens / spent)
        if first and self.aretention is not None:
            other = loss_count if loss_weights is None else min(loss_count, loss_weights)
            self._learn_ashare(self.aretention, other)
        self.dirty = True

    def _attn_sleep_pool(self, pool, loss_count: float, loss_weights: Optional[float]) -> None:
        """Многоядерный сон: собрать готовый круг, затем раздать следующий (без ожидания)."""
        cfg = self.config.attn
        ctx_len, need = cfg.ctx, attnpool.POOL_TOKENS
        done = pool.poll()
        if done:
            self._attn_merge(pool, done, loss_count, loss_weights)
        if not pool.alive():
            self._attn_pool_close()
            return
        if pool.busy() or len(self.history) < cfg.batch + ctx_len:
            return
        jobs, start = [], self.acursor
        for _ in range(pool.live()):
            if start + need > len(self.history):
                start, self.aepochs = ctx_len, self.aepochs + 1
            jobs.append(self._motor_rows(self.history[start - ctx_len:start + need]))
            start += need
        self.acursor = start
        self._attn_job_tokens = sum(len(seq) - ctx_len for seq in jobs)
        try:
            counts = None if pool.gen == self._attn_feedgen else self._motor_counts()
        except NUMERIC:
            return
        pool.dispatch(self.attn, [(seq, self.aepochs == 0) for seq in jobs], counts,
                      self._attn_feedgen, random.getrandbits(28))

    # ---- замер и учёба ----
    def _attn_measure(self, lead, ids) -> Optional[float]:
        """Живой оборот: средняя потеря Внимания по полному словарю ДО учёбы (первые токены оборота)."""
        ctx_len = self.config.attn.ctx
        seq = self._motor_rows((lead + ids[:ATTN_MEASURE])[-(ctx_len + ATTN_MEASURE):])
        if len(seq) <= ctx_len:
            return None
        each = []
        try:
            for pos in range(ctx_len, len(seq)):
                each.append(self.attn.loss_full(seq[pos - ctx_len:pos], seq[pos]))
        except NUMERIC:
            return None
        mean = sum(each) / len(each)
        sure = sum(one <= SURE_LOG for one in each) / len(each)
        self.absorb_a = sure if self.absorb_a is None else 0.9 * self.absorb_a + 0.1 * sure
        self.aloss = mean if self.aloss is None else 0.9 * self.aloss + 0.1 * mean
        return mean

    def _attn_sleep(self, loss_count: float, loss_weights: Optional[float]) -> None:
        """Шаг сна: окно истории batch токенов от своего курсора; первый круг — замер до учёбы,
        затем учёба каждого токена; доля в смеси учится по замеру первого круга.
        Есть работники сна (этап 497) — то же делают они, каждое ядро — свой кусок."""
        pool = self._attn_pool
        if pool is not None:
            self._attn_sleep_pool(pool, loss_count, loss_weights)
            return
        cfg = self.config.attn
        need, ctx_len = cfg.batch, cfg.ctx
        if len(self.history) < need + ctx_len:
            return
        start = self.acursor
        if start + need > len(self.history):
            start, self.aepochs = ctx_len, self.aepochs + 1
        seq = self._motor_rows(self.history[start - ctx_len:start + need])
        try:
            if self.aepochs == 0:
                before = sum(self.attn.loss_full(seq[pos - ctx_len:pos], seq[pos]) for pos in range(ctx_len, len(seq))) / need
                self.aretention = self._ema(self.aretention, before)
            for pos in range(ctx_len, len(seq)):
                self.attn.step(seq[pos - ctx_len:pos], seq[pos])
        except NUMERIC:
            return
        self.acursor = start + need
        if self.aepochs == 0 and self.aretention is not None:
            other = loss_count if loss_weights is None else min(loss_count, loss_weights)
            self._learn_ashare(self.aretention, other)
        self.dirty = True

    def _learn_ashare(self, aloss: float, other: float) -> None:
        """Доля Внимания в смеси: чья потеря меньше на одном материале."""
        weight = 1.0 / (1.0 + pow(2.718281828, min(50.0, aloss - other)))
        self.ashare = weight if self.ashare == 0.0 else 0.9 * self.ashare + 0.1 * weight

    def _attn_view(self, ctx, syms) -> Dict[int, float]:
        """Вероятности слов-кандидатов по полному словарю Внимания."""
        cfg = self.config.attn
        seq = self._motor_rows(ctx[-cfg.ctx:])
        if not seq:
            return {}
        try:
            each = self.attn.probs(seq, list(syms))
        except NUMERIC:
            return {}
        return dict(zip(syms, each))

    def _attn_line(self) -> str:
        """Часть строки состояния о Внимании: шаги, потеря, доля, речь предсказана заранее, круги сна."""
        attn = self.attn
        kind = "эталон Python" if attn.errors else "машинный код"
        pool = self._attn_pool
        if pool is not None:
            speed = "" if self.aspeed is None else ", {:.0f} т/с".format(self.aspeed)
            kind += ", сон на {} работниках{}".format(pool.workers, speed)
        if attn.t == 0 and self.aloss is None:
            return ", внимание: ещё не училось ({})".format(kind)
        loss = self.aloss
        heard = "" if self.absorb_a is None else ", речь предсказана заранее {:.0%}".format(self.absorb_a)
        return ", внимание (окно {}): шагов {}, потеря {} (перплексия {:.0f}), доля в смеси {:.0%}, кругов сна {}{}, {}".format(
            attn.cfg.ctx, attn.t, "—" if loss is None else "{:.2f}".format(loss),
            pow(2.718281828, loss) if loss is not None else 0.0,
            self.ashare, self.aepochs, heard, kind)

    def _attn_save(self) -> None:
        """Записать Внимание (авария диска не рвёт запись остального)."""
        try:
            if self.folder is not None:
                attnstore.save(str(self.folder / "stream.attn"), self.attn)
        except OSError:
            pass

    def _attn_load(self) -> None:
        """Прочитать Внимание; нет файла или другой размер — Внимание остаётся новым."""
        try:
            if self.folder is not None:
                loaded = attnstore.load(str(self.folder / "stream.attn"))
                if loaded is not None and loaded.rows == self.attn.rows and loaded.cfg == self.attn.cfg:
                    self.attn = loaded
                    self._attn_feed()
        except OSError:
            pass
