# -*- coding: utf-8 -*-
"""ФОНОВЫЙ СОН ГЛУБИНЫ: нить, которая учит Башню ума, пока человек молчит (этап 539; работники — этап 554).

Зачем: глубина ума (deep.py) учится только во сне, а сон ума получал десятую долю
секунды на шаг паузы старого потока — большой файл опыта или текст искателя
доучивался бы часами, а синхронная учёба после чтения файла замораживала диалог.
Теперь, пока человек печатает реплику (секунды и минуты), отдельная нить делает
шаги учёбы Башни на свободном ядре; реплика пришла — нить останавливается ДО
мышления (ждёт конца шага в полёте — не дольше одного шага), и глубина свободна
для прогноза. Так диалог не замедляется, а опыт ума учится весь.

Работники (этап 554): на ПК с тремя и более ядрами нить не считает сама, а обслуживает
круг работников-процессов (deeppool.PoolSleep): раздаёт окна, собирает среднее весов,
повторяет живые шаги. Круг неблокирующий — пауза ждёт не дольше одного опроса; круг в
полёте доучивается в работниках и собирается при следующем разрешении или при закрытии.
Работников меньше двух (мало ядер или памяти) — сон одной нитью, как прежде. Авария круга
не рвёт диалог: работники закрываются, ошибка записана, сон продолжает одна нить.

Устройство: Sleeper(deep, workers=None) держит события «учиться можно» и «нить свободна».
resume() разрешает учёбу (нить и работники рождаются при вызове — из главной нити);
pause() снимает разрешение и ждёт свободной нити; stop() завершает нить и работников
(перед записью ума на диск). Авария учёбы одной нити: текст ошибки в error, учёба
останавливается до нового разрешения. Шаги идут под замком глубины (deep.lock),
поэтому главная нить между шагами спрашивает прогноз без помех.

Рост коры (этап 566): перед каждым шагом нить спрашивает, пора ли коре расти (deep.ripe), и видит
перестроенную кору (PoolSleep.stale): круг работников в полёте собирается и закрывается, кора
перестраивается с сохранением выученного (deepgrow.py), работники рождаются под новый размер.

Кирпичики: Sleeper(deep, workers=None); resume(); pause(); stop(); steps — сколько шагов
учтено (своих и усреднённых из кругов); alive() — нить жива; error — текст последней аварии
или None; workers — сколькими работниками спит (0–1 — одна нить). Этап 551: нить
засыпает по deep.done() (новое выучено И круги повтора исчерпаны), а не по пустому buf.
"""
from __future__ import annotations

import threading
import time
from typing import Optional

from . import deeppool

SLICE = 0.05          # секунд учёбы между проверками разрешения (пауза ждёт не дольше шага)
JOIN_SECONDS = 5.0    # потолок ожидания нити при завершении
PAUSE_SECONDS = 60.0  # потолок ожидания шага в полёте при паузе: дольше — нить застряла, учёба глубины
                      # выключается до конца встречи; диалог не замирает (этап 550)
STOP_SECONDS = 15.0   # то же при прощании: шаг в полёте короткий, прощание не ждёт вечно (этап 550)
POLL_SECONDS = 0.02   # пауза между опросами круга работников: круг идёт в своих процессах, нить не крутится


class Sleeper:
    """Нить фонового сна глубины (с работниками-процессами или одна)."""

    def __init__(self, deep, workers: Optional[int] = None) -> None:
        self.deep = deep
        self.workers = deeppool.auto_workers(deep) if workers is None else workers   # 0–1 — сон одной нитью
        self.pool: Optional[deeppool.PoolSleep] = None
        self.steps = 0
        self.error: Optional[str] = None
        self._thread: Optional[threading.Thread] = None
        self._run = threading.Event()       # установлено — учиться можно
        self._stop = threading.Event()
        self._idle = threading.Event()      # установлено — шага в полёте нет
        self._idle.set()
        self._no_grow = False          # этап 566: рост коры не удался — больше не пробовать до нового разрешения

    def alive(self) -> bool:
        """Нить создана и не завершена."""
        return self._thread is not None and self._thread.is_alive()

    def resume(self) -> None:
        """Разрешить учёбу; нить и работники рождаются при вызове (из главной нити)."""
        if self._stop.is_set():
            return
        self._no_grow = False
        if self._thread is None:
            self._thread = threading.Thread(target=self._loop, name="нить-глубины", daemon=True)
            self._thread.start()
        self._ensure_pool()
        self._run.set()

    def pause(self) -> None:
        """Снять разрешение и дождаться конца шага в полёте (с потолком — этап 550:
        застрявшая нить выключается до конца встречи, диалог не замирает)."""
        self._run.clear()
        if not self._idle.wait(PAUSE_SECONDS):
            self._stuck("пауза")

    def _stuck(self, where: str) -> None:
        """Шаг не кончился за потолок: причина записана, нить завершается, учёба выключена."""
        self.error = "глубина застряла ({}): шаг не кончился за {:.0f} с — фоновая учёба выключена до конца встречи".format(
            where, PAUSE_SECONDS)
        self._stop.set()
        self._run.set()

    def stop(self) -> None:
        """Завершить нить и работников (перед записью ума): дождаться конца шага и конца нити (с потолком)."""
        self._stop.set()
        self._run.set()                     # разбудить ожидание разрешения — нить увидит стоп
        if not self._idle.wait(STOP_SECONDS):
            self._stuck("прощание")
        if self._thread is not None:
            self._thread.join(JOIN_SECONDS)
        self._drop_pool()

    # ---- работники (этап 554) ----

    def _ensure_pool(self) -> None:
        """Создать работников сна (только из главной нити): при первом разрешении и заново после
        перестройки Башни. Не создались — ошибка записана, сон одной нитью."""
        if self.workers < 2:
            return
        if self.pool is not None:
            if not self.pool.stale() and self.pool.live() == self.pool.workers:
                return
            self._drop_pool()                          # Башня перестроена или работник погиб — работники новые
        want = deeppool.auto_workers(self.deep, self.workers)
        if want < 2:
            self.workers = want
            return
        try:
            self.deep.engine()                          # Башня рождена — работникам нужен её размер
            self.pool = deeppool.PoolSleep(self.deep, want)
        except Exception as error:  # noqa: BLE001 — процессы не создались: сон одной нитью
            self.error = "работники сна не созданы ({}: {}) — сон одной нитью".format(type(error).__name__, error)
            self.workers = 1
            self.pool = None

    def _drop_pool(self) -> None:
        """Закрыть работников: круг в полёте собрать (с потолком), живые шаги не терять."""
        pool, self.pool = self.pool, None
        if pool is not None:
            pool.close()

    def _grow(self) -> None:
        """Рост коры (этап 566): работники закрыты (круг в полёте собран с потолком — его среднее в прежнюю
        кору), кора перестроена с сохранением выученного (deep.grow), работники — новые, под её размер;
        перестроенную слухом кору работники тоже видят (PoolSleep.stale). Авария роста (например, не хватило
        памяти на выросшую кору) не рвёт сон: кора остаётся прежней, причина — в error, рост больше не
        пробуют до нового разрешения (чтобы не крутить неудачу в горячем цикле)."""
        self._drop_pool()
        try:
            self.deep.grow()
        except Exception as error:  # noqa: BLE001 — рост не удался: сон продолжается с прежней корой
            self.error = "рост коры не удался ({}: {}) — кора прежнего размера до нового разрешения".format(type(error).__name__, error)
            self._no_grow = True
        self._ensure_pool()

    # ---- нить ----

    def _loop(self) -> None:
        while not self._stop.is_set():
            self._run.wait()
            if self._stop.is_set():
                return
            if not self._no_grow and (self.deep.ripe() or (self.pool is not None and self.pool.stale())):   # этап 566: рост коры — до шага, без круга в полёте
                self._grow()
            self._idle.clear()
            finished = True
            try:
                pool = self.pool
                if pool is None:
                    self.steps += self.deep.learn(SLICE)
                else:
                    self.steps += pool.turn()
                    if pool.lost and self.error is None:   # работник погиб: причина — в статусе, круг доучен живыми
                        self.error = pool.lost[-1]
                    if pool.errors:
                        raise RuntimeError(pool.errors[0])
                finished = self.deep.done() and (pool is None or not pool.busy())
            except Exception as error:  # noqa: BLE001 — авария учёбы не рвёт диалог
                self.error = "{}: {}".format(type(error).__name__, error)
                if self.pool is not None:           # авария круга: работники закрыты, сон продолжает одна нить
                    self._drop_pool()
                    self.workers = 1
                    finished = self.deep.done()
                else:
                    self._run.clear()               # до нового разрешения — без горячего цикла ошибок
            finally:
                self._idle.set()
            if finished:                            # этап 551: нового нет и круги повтора исчерпаны — спать до нового опыта
                self._run.clear()
            elif self.pool is not None and self.pool.busy():
                time.sleep(POLL_SECONDS)            # круг идёт в работниках — опрос без горячего цикла
