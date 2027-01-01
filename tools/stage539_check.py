# -*- coding: utf-8 -*-
"""Проверки этапа 539 — ФОНОВЫЙ СОН ГЛУБИНЫ (agi/mind/deepsleep.py, deep.py — замок).

Что доказывает (секунды, только ОЗУ, мелкая Башня TOWER_TINY):
1. Пауза диалога: нить учит глубину — буфер опустевает, шаги растут; после pause()
   шаги не растут (отрицательный контроль); pause() возвращается быстро.
2. Потокобезопасность: пока нить учит, главная нить спрашивает прогноз и слушает
   поток — без аварий и с честными вероятностями (контроль: прогноз под замком).
3. Авария учёбы не рвёт диалог: ошибка записана, нить жива, горячего цикла нет.
4. stop() завершает нить; повторный resume() после stop() нить не воскрешает.
5. Живой путь: AppState в ОЗУ — пауза диалога (streammind.background_resume) слушает
   файл опыта, нить доучивает глубину; реплика (background_pause) освобождает
   глубину; прощание останавливает нить. Скорость нити на живом размере — печать.
Запуск: python3 tools/stage539_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.core.state import AppState  # noqa: E402
from agi.core import streammind  # noqa: E402
from agi.mind import voice  # noqa: E402
from agi.mind.deep import Deep  # noqa: E402
from agi.mind.deepsleep import Sleeper  # noqa: E402
from agi.mind.lexicon import Lexicon  # noqa: E402
from agi.stream.transformer.config import TOWER_LIVE, TOWER_TINY  # noqa: E402

FAILED = []
PASSED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    (PASSED if ok else FAILED).append(name)
    return ok


def _tiny(items: int) -> Deep:
    """Мелкая глубина с items предметов в буфере учёбы."""
    lex = Lexicon()                                # этап 551: предметы — номера словаря
    deep = Deep(lex, TOWER_TINY)
    for k in range(items):
        deep.push(lex.id("w:%d" % (k % 40)))
    return deep


def check_sleep() -> None:
    """Пауза диалога: учёба идёт; реплика: остановлена."""
    deep = _tiny(3000)
    sleeper = Sleeper(deep)
    sleeper.resume()
    time.sleep(0.6)
    learned = sleeper.steps > 0 and len(deep.buf) < 3000
    check("в паузе диалога нить учит глубину (буфер опустошается, шаги растут)", learned,
          "шагов {}, ждёт {}".format(sleeper.steps, len(deep.buf)))
    start = time.perf_counter()
    sleeper.pause()
    waited = (time.perf_counter() - start) * 1000
    quick = waited < 300.0
    steps = sleeper.steps
    time.sleep(0.3)
    check("реплика получена: pause() быстр и шаги остановлены (отрицательный контроль)",
          quick and sleeper.steps == steps and sleeper.alive(), "{:.0f} мс, шагов {}".format(
              waited, sleeper.steps - steps))
    for k in range(600):                      # новый опыт за реплику
        deep.push(k % 40)
    sleeper.resume()
    time.sleep(0.6)
    check("новая пауза — учёба продолжается", sleeper.steps > steps, "шагов {}".format(sleeper.steps))
    sleeper.stop()
    check("stop() завершает нить", not sleeper.alive() and sleeper._idle.is_set())
    sleeper.resume()
    time.sleep(0.1)
    check("после stop() resume() нить не воскрешает", not sleeper.alive())


def check_threads() -> None:
    """Главная нить спрашивает прогноз, пока фоновая нить учит."""
    deep = _tiny(6000)
    sleeper = Sleeper(deep)
    sleeper.resume()
    bad = 0
    for _ in range(400):
        try:
            top = deep.forecast(deep.tail(8), 3)
            if top and not (0.0 < sum(p for _, p in top) <= 1.0001):
                bad += 1
            deep.push(7)
        except Exception as error:  # noqa: BLE001 — любая авария здесь — провал
            bad += 1
            print("   авария:", repr(error))
            break
    sleeper.stop()
    check("прогноз и слух во время фоновой учёбы — без аварий, вероятности честные",
          bad == 0 and sleeper.steps > 0 and sleeper.error is None, "шагов {}, аварий {}".format(sleeper.steps, bad))
    deep.lock.acquire()
    try:
        deep.learn(0.2)                      # учиться под чужим замком нельзя — но RLock своей нити пускает
        ok = True
    finally:
        deep.lock.release()
    check("замок глубины повторно берётся своей нитью (RLock)", ok)


def check_error() -> None:
    """Авария учёбы ловится, нить жива, цикла ошибок нет."""
    deep = _tiny(500)

    def broken(budget):
        raise RuntimeError("проба аварии")

    deep.learn = broken
    sleeper = Sleeper(deep)
    sleeper.resume()
    time.sleep(0.3)
    check("авария учёбы записана, нить жива, разрешение снято (нет горячего цикла)",
          sleeper.error is not None and "проба аварии" in sleeper.error and sleeper.alive() and not sleeper._run.is_set(),
          str(sleeper.error))
    sleeper.stop()


def check_live() -> None:
    """Живой путь: пауза диалога и реплика через streammind, прощание через voice."""
    state = AppState(ram=True)
    state.mind.deep = Deep(state.mind.lex, TOWER_TINY)
    try:
        streammind.background_resume(state)
        voice.file("кит дышит лёгкими. кит живёт в океане. дельфин дышит лёгкими. " * 20, state)
        time.sleep(0.8)
        learned = state.mind.deep.steps > 0 and getattr(state, "mind_sleeper") is not None
        check("пауза диалога: нить глубины родилась и доучивает файл опыта", learned,
              "шагов {}, ждёт {}".format(state.mind.deep.steps, len(state.mind.deep.buf)))
        streammind.background_pause(state)
        steps = state.mind.deep.steps
        time.sleep(0.3)
        check("реплика: фоновый сон глубины остановлен", state.mind.deep.steps == steps)
        reply = voice.first("кит дышит чем?", "учитель", "по связи слов", state)
        check("после паузы глубина отвечает прогнозом без аварии", isinstance(reply, str), reply[:40])
        voice.farewell(state)
        check("прощание останавливает нить глубины", not state.mind_sleeper.alive())
    finally:
        streammind.background_pause(state)
        if getattr(state, "mind_sleeper", None) is not None:
            state.mind_sleeper.stop()
        streammind.farewell(state)
    lex = Lexicon()                                # этап 551: предметы — номера словаря
    live = Deep(lex, TOWER_LIVE)
    for k in range(8000):
        live.push(lex.id("p:%d" % (k % 2000)))
    live.learn(0.3)                          # разогрев: рождение Башни (сборка машинного кода)
    sleeper = Sleeper(live)
    before = sleeper.steps
    start = time.perf_counter()
    sleeper.resume()
    time.sleep(1.0)
    sleeper.pause()
    spent = time.perf_counter() - start
    print("   нить на живом размере (d128×4): {:.0f} предметов/с".format(
        (sleeper.steps - before) * live.cfg.ctx / max(1e-9, spent - 0.0)))
    sleeper.stop()


def run_all() -> None:
    """Все проверки этапа 539."""
    check_sleep()
    check_threads()
    check_error()
    check_live()
    print("stage539: проверок {}, провалов {}".format(len(PASSED) + len(FAILED), len(FAILED)))
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
