# -*- coding: utf-8 -*-
"""ФОНОВЫЙ СОН ГЛУБИНЫ: нить, которая учит Башню ума, пока человек молчит (этап 539).

Зачем: глубина ума (deep.py) учится только во сне, а сон ума получал десятую долю
секунды на шаг паузы старого потока — большой файл опыта или текст искателя
доучивался бы часами, а синхронная учёба после чтения файла замораживала диалог.
Теперь, пока человек печатает реплику (секунды и минуты), отдельная нить делает
шаги учёбы Башни на свободном ядре; реплика пришла — нить останавливается ДО
мышления (ждёт конца шага в полёте — не дольше одного шага), и глубина свободна
для прогноза. Так диалог не замедляется, а опыт ума учится весь.

Устройство: Sleeper(deep) держит события «учиться можно» и «нить свободна».
resume() разрешает учёбу (нить рождается при первом вызове — из главной нити);
pause() снимает разрешение и ждёт свободной нити; stop() завершает нить (перед
записью ума на диск). Нить учит порциями по SLICE секунд и после каждой сверяется
с разрешением — пауза диалога не ждёт дольше одного шага. Авария учёбы не рвёт
диалог: текст ошибки хранится в error, учёба останавливается до нового разрешения.
Шаги идут под замком глубины (deep.lock), поэтому главная нить между шагами
спрашивает прогноз без помех.

Кирпичики: Sleeper(deep); resume(); pause(); stop(); steps — сколько шагов сделала
нить; alive() — нить жива; error — текст последней аварии или None. Этап 551: нить
засыпает по deep.done() (новое выучено И круги повтора исчерпаны), а не по пустому buf.
"""
from __future__ import annotations

import threading
from typing import Optional

SLICE = 0.05          # секунд учёбы между проверками разрешения (пауза ждёт не дольше шага)
JOIN_SECONDS = 5.0    # потолок ожидания нити при завершении
PAUSE_SECONDS = 60.0  # потолок ожидания шага в полёте при паузе: дольше — нить застряла, учёба глубины
                      # выключается до конца встречи; диалог не замирает (этап 550)
STOP_SECONDS = 15.0   # то же при прощании: шаг в полёте короткий, прощание не ждёт вечно (этап 550)


class Sleeper:
    """Нить фонового сна глубины."""

    def __init__(self, deep) -> None:
        self.deep = deep
        self.steps = 0
        self.error: Optional[str] = None
        self._thread: Optional[threading.Thread] = None
        self._run = threading.Event()       # установлено — учиться можно
        self._stop = threading.Event()
        self._idle = threading.Event()      # установлено — шага в полёте нет
        self._idle.set()

    def alive(self) -> bool:
        """Нить создана и не завершена."""
        return self._thread is not None and self._thread.is_alive()

    def resume(self) -> None:
        """Разрешить учёбу; нить рождается при первом вызове (из главной нити)."""
        if self._stop.is_set():
            return
        if self._thread is None:
            self._thread = threading.Thread(target=self._loop, name="нить-глубины", daemon=True)
            self._thread.start()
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
        """Завершить нить (перед записью ума): дождаться конца шага и конца нити (с потолком)."""
        self._stop.set()
        self._run.set()                     # разбудить ожидание разрешения — нить увидит стоп
        if not self._idle.wait(STOP_SECONDS):
            self._stuck("прощание")
        if self._thread is not None:
            self._thread.join(JOIN_SECONDS)

    def _loop(self) -> None:
        while not self._stop.is_set():
            self._run.wait()
            if self._stop.is_set():
                return
            self._idle.clear()
            try:
                self.steps += self.deep.learn(SLICE)
            except Exception as error:  # noqa: BLE001 — авария учёбы не рвёт диалог
                self.error = "{}: {}".format(type(error).__name__, error)
                self._run.clear()           # до нового разрешения — без горячего цикла ошибок
            finally:
                self._idle.set()
            if self.deep.done():                        # этап 551: нового нет и круги повтора исчерпаны — спать до нового опыта
                self._run.clear()
