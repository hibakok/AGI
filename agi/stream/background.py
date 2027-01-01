# -*- coding: utf-8 -*-
"""Фоновая учёба Потока: модель учится, пока человек печатает.

Прежде опыт входил в модель одним шагом на оборот — всё время между
репликами (секунды и минуты) пропадало. Теперь в паузе между репликами
рабочий поток перечитывает случайные окна истории опыта и делает шаги
обучения; когда человек прислал реплику, работа останавливается ДО того,
как основной поток коснётся модели (протокол «пауза»).

Этап 504 — НИТЬ КРУГА БАШНИ. Рана по коду: круг работников Башни (опрос →
сбор среднего весов → раздача) обслуживался шагом «сна» — раз в шаг, а шаг
живой программы длится ~4,5 с (82 % — Кора-2), при круге работника 2,7 с:
работник простаивал ~40 %, главный двигатель ума недополучал опыт. Лечение:
круг обслуживает СВОЯ нить (короткие обороты, до 50 опросов в секунду), не
привязанная к медленному шагу. Протокол паузы расширен: главная нить ждёт
обеих нитей; общие данные круга — под замком Stream._tlock (towermix.py).

Вход — поток опыта (Stream); выход — счётчики фоновых шагов; функция —
обратить всё время ожидания в обучение без команд и режимов.

Кирпичики: Background.resume (разрешить учёбу; создать обе нити), Background.pause
(остановить и дождаться конца шага), Background.stop (завершить нити; прежде —
закрыть работников сна, этап 497), Background._loop (тело нити сна),
Background.tower_serving (жива ли нить круга), Background._tower_loop (тело
нити круга Башни).
"""
from __future__ import annotations

import threading
import time
from typing import Optional

FLUSH_EVERY = 600     # фоновых шагов между записями модели на диск (веса крупнее счёта)
PACE = 0.1            # пауза после шага «сна»: сон учит веса на окне истории —
                      # 10 шагов в секунду хватает (процессор почти свободен)
IDLE_SLEEP = 0.2      # секунд сна, когда опыта ещё мало для окна
TOWER_WAIT = 0.02     # пауза нити круга Башни между опросами (50/с): работник ждёт её ≤ 20 мс на круг
JOIN_SECONDS = 5.0    # сколько ждать рабочие нити при завершении
PAUSE_SECONDS = 60.0  # потолок ожидания шага в полёте при паузе: дольше — фон застрял,
                      # учёба выключается до конца встречи; диалог НЕ замирает (этап 550)
STOP_SECONDS = 15.0   # то же при прощании: шаг видит «стоп» и короткий, долгим бывает только
                      # шаг в полёте; прощание не ждёт вечно (этап 550)
NUMERIC = (FloatingPointError, OverflowError, ZeroDivisionError, ValueError)


class Background:
    """Рабочие нити фоновой учёбы одного потока опыта: шаг «сна» и круг работников Башни."""

    def __init__(self, stream) -> None:
        self.stream = stream
        self.steps = 0
        self.error: Optional[str] = None   # текст последней аварии (для диагностики)
        self._thread: Optional[threading.Thread] = None
        self._tthread: Optional[threading.Thread] = None   # нить круга работников Башни (этап 504)
        self._lock = threading.Lock()
        self._run = threading.Event()      # установлено — учиться можно
        self._resumed = False              # resume() звался: только тогда снятый флаг значит «пауза запрошена»
        self._stop = threading.Event()
        self._trun = threading.Event()     # установлено — нити круга Башни можно работать
        self._idle = threading.Event()     # установлено — модель не трогается
        self._tidle = threading.Event()    # то же — нить круга Башни
        self._idle.set()
        self._tidle.set()
        self._since_flush = 0

    def alive(self) -> bool:
        """Нить сна создана и не завершена."""
        return self._thread is not None and self._thread.is_alive()

    def tower_serving(self) -> bool:
        """Нить круга работников Башни создана и жива (шаг сна круг не обслуживает)."""
        return self._tthread is not None and self._tthread.is_alive()

    @property
    def paused(self) -> bool:
        """Пауза диалога запрошена (реплика пришла): тяжёлую учёбу в этом шаге не начинать.
        Этап 550: шаг «сна» видит запрос паузы ДО тяжёлых взглядов и возвращается рано —
        человек не ждёт конца круга (замер: шаг полной модели 2–5 с, под нагрузкой — 20 с)."""
        return self._resumed and not self._run.is_set()

    @property
    def stopping(self) -> bool:
        """Программа прощается: тяжёлую учёбу не начинать (этап 488 — прощание не ждёт шага Глубины)."""
        return self._stop.is_set()

    def resume(self) -> None:
        """Разрешить учёбу (и создать рабочие нити при первом вызове — из ГЛАВНОЙ нити:
        процессы работников рождаются только там)."""
        with self._lock:
            if self._stop.is_set():
                return
            self._resumed = True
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
                served = getattr(self.stream, "tower_served", None)   # этап 504: круг работников Башни — своя нить
                if served is not None and served():
                    self._tthread = threading.Thread(target=self._tower_loop,
                                                     name="нить-круга-башни", daemon=True)
                    self._tthread.start()
            self._run.set()
            self._trun.set()

    def pause(self) -> None:
        """Остановить учёбу и дождаться конца текущего шага (обеих нитей — этап 504).
        Этап 550: ожидание с потолком PAUSE_SECONDS — застрявший шаг выключает фон до
        конца встречи, диалог не замирает никогда."""
        with self._lock:
            self._run.clear()
            self._trun.clear()
        if not (self._idle.wait(PAUSE_SECONDS) and self._tidle.wait(PAUSE_SECONDS)):
            self._stuck("пауза")

    def _stuck(self, where: str) -> None:
        """Шаг в полёте не кончился за потолок: причина записана, фон выключен до конца встречи."""
        self.error = "фон застрял ({}): шаг не кончился за {:.0f} с — фоновая учёба выключена до конца встречи".format(
            where, PAUSE_SECONDS)
        with self._lock:
            self._stop.set()
            self._run.set()      # разбудить ожидания — нити увидят стоп
            self._trun.set()

    def stop(self) -> None:
        """Завершить рабочие нити (программа прощается).

        СНАЧАЛА дождаться конца текущих шагов (этап 488): прежде join с потолком
        5 секунд возвращался при долгом шаге (пересчёт классов смысла на полной
        модели дольше), и прощание писало модель на диск, пока фон ещё учил —
        RuntimeError «словарь изменился» и несогласованный снимок на диске.
        Нить круга Башни (этап 504) кончается прежде, чем закрываются её работники."""
        with self._lock:
            self._stop.set()
            self._run.set()          # разбудить ожидание, чтобы нити увидели стоп
        if not (self._idle.wait(STOP_SECONDS) and self._tidle.wait(STOP_SECONDS)):
            self._stuck("прощание")   # этап 550: застрявший шаг не держит прощание вечно
        if self._thread is not None:
            self._thread.join(JOIN_SECONDS)
        self._tidle.wait(STOP_SECONDS)   # нить круга Башни — тоже (прежде закрывать работников)
        if self._tthread is not None:
            self._tthread.join(JOIN_SECONDS)
        end = getattr(self.stream, "attn_sleep_end", None)   # этап 497: работники сна закрыть ДО записи модели
        if end is not None:
            end()
        end2 = getattr(self.stream, "tower_sleep_end", None)   # этап 499: работники башни — тоже до записи
        if end2 is not None:
            end2()

    def _tower_loop(self) -> None:
        """Тело нити круга работников Башни (этап 504): один оборот — собрать готовый круг и
        раздать новый (stream.tower_turn); обороты короткие, между ними пауза TOWER_WAIT.
        Пока пауза диалога снята (человек пишет) — нить модель не трогает. Авария круга —
        нить кончает с записью причины, шаг сна служит круг сам (как прежде)."""
        stream = self.stream
        try:
            while True:
                with self._lock:
                    if self._stop.is_set():
                        break
                    if not self._trun.is_set():
                        self._tidle.set()
                        waiting = True
                    else:
                        self._tidle.clear()
                        waiting = False
                if waiting:
                    self._trun.wait(IDLE_SLEEP)
                    continue
                try:
                    served = stream.tower_turn()
                except NUMERIC:
                    served = True
                except Exception as error:  # noqa: BLE001 — аварийный конец нити с записью причины
                    self.error = "круг башни: {}: {}".format(type(error).__name__, error)
                    break
                self._tidle.set()
                if not served:              # истории ещё мало: не крутить опрос вхолостую
                    self._trun.wait(IDLE_SLEEP)
                else:
                    time.sleep(TOWER_WAIT)
        finally:
            self._tidle.set()

    def _loop(self) -> None:
        """Тело нити: шаг «сна» (удержание, обрезка памяти), пока разрешено.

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
            if hook is not None and not self._stop.is_set() and not self.paused:   # этап 550: пауза — без подачи; ВНУТРИ окна «модель занята» (этап 488: прежде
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
