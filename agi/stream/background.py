# -*- coding: utf-8 -*-
"""Фоновая учёба Потока: модель учится, пока человек печатает.

Прежде опыт входил в модель одним шагом на оборот — всё время между
репликами (секунды и минуты) пропадало. Теперь в паузе между репликами
рабочий поток перечитывает случайные окна истории опыта и делает шаги
обучения; когда человек прислал реплику, работа останавливается ДО того,
как основной поток коснётся модели (протокол «пауза»).

Вход — поток опыта (Stream); выход — счётчик фоновых шагов; функция —
обратить всё время ожидания в обучение без команд и режимов.

Кирпичики: Background.resume (разрешить учёбу), Background.pause
(остановить и дождаться конца шага), Background.start (рабочий поток),
Background.stop (завершить поток; прежде — закрыть работников сна Внимания,
этап 497), Background._loop (тело потока).
"""
from __future__ import annotations

import threading
import time
from typing import Optional

FLUSH_EVERY = 600     # фоновых шагов между записями модели на диск (веса крупнее счёта)
PACE = 0.1            # пауза после шага «сна»: сон учит веса на окне истории —
                      # 10 шагов в секунду хватает (процессор почти свободен)
IDLE_SLEEP = 0.2      # секунд сна, когда опыта ещё мало для окна
JOIN_SECONDS = 5.0    # сколько ждать рабочий поток при завершении
NUMERIC = (FloatingPointError, OverflowError, ZeroDivisionError, ValueError)


class Background:
    """Рабочий поток фоновой учёбы одного потока опыта."""

    def __init__(self, stream) -> None:
        self.stream = stream
        self.steps = 0
        self.error: Optional[str] = None   # текст последней аварии (для диагностики)
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._run = threading.Event()      # установлено — учиться можно
        self._stop = threading.Event()
        self._idle = threading.Event()     # установлено — модель не трогается
        self._idle.set()
        self._since_flush = 0

    def alive(self) -> bool:
        """Рабочий поток создан и не завершён."""
        return self._thread is not None and self._thread.is_alive()

    @property
    def stopping(self) -> bool:
        """Программа прощается: тяжёлую учёбу не начинать (этап 488 — прощание не ждёт шага Глубины)."""
        return self._stop.is_set()

    def resume(self) -> None:
        """Разрешить учёбу (и создать рабочий поток при первом вызове)."""
        with self._lock:
            if self._stop.is_set():
                return
            if self._thread is None:
                wake = getattr(self.stream, "attn_wake", None)   # этап 497: работники сна рождаются в ГЛАВНОЙ нити
                if wake is not None:                               # (породить процесс из нити фона небезопасно)
                    wake()
                wake2 = getattr(self.stream, "tower_wake", None)   # этап 499: работники сна башни — тоже из главной нити
                if wake2 is not None:
                    wake2()

                self._thread = threading.Thread(target=self._loop,
                                                name="поток-учёба", daemon=True)
                self._thread.start()
            self._run.set()

    def pause(self) -> None:
        """Остановить учёбу и дождаться конца текущего шага."""
        with self._lock:
            self._run.clear()
        self._idle.wait()

    def stop(self) -> None:
        """Завершить рабочий поток (программа прощается).

        СНАЧАЛА дождаться конца текущего шага (этап 488): прежде join с потолком
        5 секунд возвращался при долгом шаге (пересчёт классов смысла на полной
        модели дольше), и прощание писало модель на диск, пока фон ещё учил —
        RuntimeError «словарь изменился» и несогласованный снимок на диске."""
        with self._lock:
            self._stop.set()
            self._run.set()          # разбудить ожидание, чтобы поток увидел стоп
        if self._thread is not None:
            self._idle.wait()        # шаг в полёте закончится — модель свободна
            self._thread.join(JOIN_SECONDS)
        end = getattr(self.stream, "attn_sleep_end", None)   # этап 497: работники сна закрыть ДО записи модели
        if end is not None:
            end()
        end2 = getattr(self.stream, "tower_sleep_end", None)   # этап 499: работники башни — тоже до записи
        if end2 is not None:
            end2()

    def _loop(self) -> None:
        """Тело потока: шаг «сна» (удержание, обрезка памяти), пока разрешено.

        Счёт усваивает опыт в момент оборота, а обучаемые веса учатся
        на окнах истории (эпоха за эпохой); здесь же замер удержания счёта,
        обрезка памяти и пересчёт классов слов.
        """
        stream = self.stream
        while True:
            with self._lock:
                if self._stop.is_set():
                    break
                if not self._run.is_set():
                    self._idle.set()
                    waiting = True
                else:
                    self._idle.clear()
                    waiting = False
            if waiting:
                self._run.wait(IDLE_SLEEP)
                continue
            try:
                loss = stream.replay_step()
            except NUMERIC:
                loss = None
            except Exception as error:  # noqa: BLE001 — аварийный стоп с записью причины
                self.error = "{}: {}".format(type(error).__name__, error)
                break
            if loss is not None:
                self.steps += 1
                self._since_flush += 1
                if self._since_flush >= FLUSH_EVERY:
                    self._since_flush = 0
                    try:
                        stream.flush()
                    except OSError:
                        pass
            hook = getattr(stream, "hook", None)   # побочная работа сна (этап 487: добытый текст в поток)
            if hook is not None and not self._stop.is_set():   # ВНУТРИ окна «модель занята» (этап 488: прежде
                try:                                       # hook шёл после idle.set — главная нить трогала модель,
                    hook()                                  # пока фон писал); при прощании — не начинать
                except OSError:
                    pass
            self._idle.set()
            if loss is None:
                self._run.wait(IDLE_SLEEP)
                continue
            time.sleep(PACE)   # модель свободна; темп сна — 5 шагов в секунду
        self._idle.set()
