# -*- coding: utf-8 -*-
"""ПРОЦЕСС ЖИЗНИ УМА (этап 564): python -m agi.life — ум живёт без человека, пока консоль закрыта.

Зачем: ум (agi/mind) учился только в паузах диалога, пока открыта консоль; после прощания
программа переставала расти — кора, которой нужны сотни миллионов строк опыта, видела их
секунды в день. Теперь прощание консоли (mind/voice.live_on -> life.spawn) рождает этот
отсоединённый процесс: он захватывает папку data/ум замком (mind/life.py), читает ум с диска,
добывает опыт искателем (core/seeker: та же диета, что у консоли; нить добычи идёт и без сети —
локальные источники, код стандартной библиотеки и документация репозитория) и кормит кору;
этап 565: между порциями школа чтения (mind/school.py) учит кору выбору ответа в заземлении —
уроками из пар «вопрос -> ответ» самой памяти чтения, чистыми окнами;
спит тем же фоновым сном, что в паузе диалога (mind/deepsleep.Sleeper, работники на ядрах − 1),
только ОДНОЙ корой — второй Башни старого Потока здесь нет.

Правка слуха (урок этапа 564): нить сна держит замок глубины на весь шаг и тут же берёт его
снова, поэтому слух во время сна почти не получает замка (проверка висела 90 с без одного
удара). Как в обороте диалога (deep_pause перед репликой): слух порции и запись ума идут ПОД
ПАУЗОЙ сна — pause (ждёт конца шага в полёте), услышать, resume.

Запись ума — раз в SAVE_EVERY секунд и при остановке; удар замка — сердцебиение; дневник —
итоги жизни для баннера. Остановка: флаг life.stop от консоли (life.take_over), сигнал
завершения или чужой замок — процесс записывает ум (если замок ещё его), пишет дневник и
снимает замок. Авария — журнал life.log, замок снимается.

Кирпичики: _Sink — замена Потока для искателя (считает услышанное, не учит: второй Башни нет);
feed — порция опыта уму (mind/voice.material); under_pause(saver, дело) — выполнить дело под
паузой сна; _save(mind, folder, saver, итоги) -> 1/0 — запись ума и дневника под паузой;
live(folder) -> итоги жизни (шаги, предметы, порции, записи, секунды); main() -> вход процесса
(0 — жизнь окончена или папка занята).
"""
from __future__ import annotations

import json
import os
import signal
import sys
import time
import traceback
from pathlib import Path
from types import SimpleNamespace

from .core import seeker as hunting
from .mind import deepsleep, life
from .mind import voice as mind_voice
from .mind.mind import Mind
from .mind.school import LIFE_SHARE
from .stream.config import DEFAULT
from .system import paths

TICK = 1.0            # пауза кольца жизни, когда есть работа
IDLE_TICK = 2.0       # пауза кольца, когда нового опыта нет (просьба об остановке слышится не дольше)
BEAT_EVERY = 2.0      # удар замка (сердцебиение) каждые столько секунд
SAVE_EVERY = 300.0    # запись ума на диск каждые столько секунд жизни

_signalled = False    # сигнал завершения получен: кольцо останавливается и записывает ум


def _on_term(*_args) -> None:
    """SIGTERM/SIGINT: не рвать запись — остановиться кольцом."""
    global _signalled
    _signalled = True


class _Sink:
    """Замена Потока для искателя в жизни ума: считает услышанное, ничего не учит — второй
    Башни нет. Искатель спрашивает у Потока токены жизни (потолки добычи) и кормит его
    текстом и школьными парами — здесь их слышит только ум (feed)."""

    def __init__(self, tokens: int) -> None:
        self.config = SimpleNamespace(nodes=DEFAULT.nodes)   # полная программа: самочтение новорождённому разрешено
        self.tokens = tokens
        self.dirty = False

    def text(self, text: str) -> None:
        self.tokens += max(1, len(text) // 4)

    def school(self, ask: str, reply: str) -> None:
        """Школьные пары Потока в жизни ума не нужны: живой диалог ум слышит по ролям."""


def under_pause(saver, work):
    """Выполнить дело под паузой сна (нить сна уступает замок глубины до конца дела)."""
    saver.pause()
    try:
        return work()
    finally:
        saver.resume()


def _save(mind, folder: Path, saver, totals) -> int:
    """Записать ум и дневник под паузой сна — только пока замок наш. -> 1 — записано, 0 — нет."""
    if not life.owns(folder):
        return 0

    def work() -> int:
        life.beat(folder)              # продлить удар на время записи
        mind.save()
        life.diary(folder, **totals())
        return 1

    return under_pause(saver, work) if saver is not None else work()


def live(folder: Path) -> dict:
    """Кольцо жизни: добытый опыт — уму (пока буфер коры не полон; слух — под паузой сна),
    удар замка, запись раз в SAVE_EVERY секунд; просьба об остановке, сигнал или чужой замок —
    выход с записью ума и дневника. -> итоги жизни."""
    mind = Mind(str(folder))
    mind.load()
    sink = _Sink(mind.tokens)
    hunter = hunting.Seeker(sink, paths.data_dir() / "сеть", allow_net=os.environ.get("AGI_NONET") != "1")
    hunter.allow_code = True            # код стандартной библиотеки — локальный файл, не сеть
    holder = SimpleNamespace(mind=mind)

    def feed(text) -> None:
        mind_voice.material(text, holder)

    if mind.tokens < hunting.OWN_FRESH:
        hunter.read_own(hunting.root(), (feed,))   # новорождённый ум: первая порция документации о себе
    hunter.start(force=True)           # и без сети: код и документация — локальные источники
    began = time.time()
    steps0, items0 = mind.deep.steps, mind.tokens
    saver = deepsleep.Sleeper(mind.deep)
    saver.resume()
    portions = saves = lessons = 0
    seen_error = None
    last_beat = last_save = time.monotonic()

    def totals() -> dict:
        return {"steps": mind.deep.steps - steps0, "tokens": mind.tokens - items0, "portions": portions,
                "lessons": lessons, "saves": saves, "seconds": round(time.time() - began, 1)}

    try:
        while life.owns(folder) and not life.stop_asked(folder) and not _signalled:
            busy = False
            try:
                if mind_voice.material_ready(holder):
                    saver.pause()                     # слух требует замка глубины — нить сна уступает до конца порции
                    try:
                        got = hunter.drain((feed,), wait=None)
                    finally:
                        saver.resume()
                    portions += got
                    busy = got > 0
                lessons += mind.school.teach(TICK * LIFE_SHARE)   # этап 565: школа чтения — уроки из пар чтения чистыми окнами
                if saver.error is not None and saver.error != seen_error:
                    seen_error = saver.error
                    print("сон: " + saver.error, file=sys.stderr, flush=True)
                now = time.monotonic()
                if now - last_beat >= BEAT_EVERY:
                    life.beat(folder, steps=mind.deep.steps, tokens=mind.tokens, portions=portions)
                    last_beat = now
                if mind.dirty and now - last_save >= SAVE_EVERY:
                    saves += _save(mind, folder, saver, totals)
                    last_save = time.monotonic()
            except OSError as error:            # диск не рвёт жизнь: причина — в журнал, кольцо идёт
                print("кольцо: {}: {}".format(type(error).__name__, error), file=sys.stderr, flush=True)
            time.sleep(TICK if busy else IDLE_TICK)
    finally:
        saver.stop()
        hunter.stop()
        if life.owns(folder):
            saves += 1
            if not _save(mind, folder, None, totals):
                saves -= 1
        life.release(folder)
    return totals()


def main() -> int:
    """Вход процесса: захватить папку ума (занята — тихо уйти) и жить до остановки."""
    folder = paths.data_dir() / "ум"
    if not life.enabled():
        return 0
    if not life.claim(folder, life.LIFE):
        return 0
    try:
        signal.signal(signal.SIGTERM, _on_term)
        signal.signal(signal.SIGINT, _on_term)
    except (ValueError, OSError, AttributeError):   # не главная нить или платформа без сигналов
        pass
    try:
        life.clear_stop(folder)
        totals = live(folder)
        print("жизнь окончена: " + json.dumps(totals, ensure_ascii=False), file=sys.stderr, flush=True)
        return 0
    except Exception:  # noqa: BLE001 — авария жизни: журнал, замок снят, ум прежний остаётся
        print(traceback.format_exc(), file=sys.stderr, flush=True)
        return 1
    finally:
        life.release(folder)


if __name__ == "__main__":
    sys.exit(main())
