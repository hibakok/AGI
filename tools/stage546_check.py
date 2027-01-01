# -*- coding: utf-8 -*-
"""Проверки этапа 546 — ИСКАТЕЛЬ КОРМИТ НОВЫЙ УМ; безопасная фоновая подача.

Что доказывает (секунды, ОЗУ, без сети):
1. автономный текст всегда идёт быстрым путём: счёт и глубина, без эпизодов,
   векторов и связей; обычный короткий файл по-прежнему слышит полный слух;
2. одна порция искателя попадает и старому Потоку, и новому уму;
3. заполненный буфер глубины останавливает выборку очереди без потери порций;
4. мера автономного опыта переживает запись и чтение;
5. при одновременной подаче и учёбе не теряется ни один предмет.

Запуск: python3 tools/stage546_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.core.seeker import Seeker  # noqa: E402
from agi.mind import text, voice  # noqa: E402
from agi.mind.deep import Deep  # noqa: E402
from agi.mind.deepsleep import Sleeper  # noqa: E402
from agi.mind.lexicon import Lexicon  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.stream.transformer.config import TOWER_TINY  # noqa: E402

FAILED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Печать одной проверки и накопление провалов."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


class Stream:
    """Минимальный старый Поток: записывает полученные порции."""

    def __init__(self) -> None:
        self.parts = []
        self.dirty = False

    def text(self, body: str) -> None:
        self.parts.append(body)


class State:
    """Минимальное состояние для моста ума."""

    def __init__(self) -> None:
        self.mind = Mind()


def material_path() -> None:
    """1. Быстрый путь автономного опыта и контроль обычного файла."""
    state = State()
    body = "кит дышит лёгкими. дельфин живёт в океане."
    items = text.tokens(body)
    voice.material(body, state)
    check("автономный текст услышан счётом и глубиной",
          state.mind.tokens == len(items) and len(state.mind.deep.buf) >= len(items),   # этап 551: кусков не меньше предметов
          "предметов {}".format(state.mind.tokens))
    check("короткий автономный текст не вытесняет диалог из эпизодов",
          len(state.mind.episodes) == 0 and state.mind.embed.step == 0 and state.mind.structure.pairs == 0)
    check("мера самостоятельного опыта растёт", state.mind.material == len(items))
    ordinary = State()
    voice.file("кит дышит лёгкими.", ordinary)
    check("контроль: обычный короткий файл по-прежнему слышит полный слух", len(ordinary.mind.episodes) == 1)


def shared_drain() -> None:
    """2–3. Общая порция и обратная связь без потери очереди."""
    stream = Stream()
    folder = tempfile.TemporaryDirectory(prefix="agi546_")
    seeker = Seeker(stream, Path(folder.name), False)
    state = State()
    consumer = lambda body: voice.material(body, state)
    seeker.ready = ["кит дышит лёгкими", "птица летает"]
    count = seeker.drain((consumer,))
    check("одна порция достаётся обоим ученикам", count == 1 and len(stream.parts) == 1
          and state.mind.material == len(text.tokens("кит дышит лёгкими")))
    before = len(stream.parts)
    count = seeker.drain((consumer,), wait=lambda: True)
    check("занятая глубина не забирает порцию", count == 0 and len(seeker.ready) == 1
          and len(stream.parts) == before and state.mind.material == 3)
    count = seeker.drain((consumer,), wait=lambda: False)
    check("после освобождения очередь продолжает читаться", count == 1 and not seeker.ready
          and len(stream.parts) == before + 1 and state.mind.material == 5)
    folder.cleanup()


def storage() -> None:
    """4. Мера переживает перезапуск."""
    mind = Mind()
    mind.material = 17
    folder = tempfile.TemporaryDirectory(prefix="agi546store_")
    mind.folder = folder.name
    mind.save()
    again = Mind(folder.name)
    check("самостоятельный опыт переживает запись и чтение", again.load() and again.material == 17)
    folder.cleanup()


def threads() -> None:
    """5. Инвариант: поданные предметы равны изученным окнам и остатку буфера."""
    lex = Lexicon()                                # этап 551: предметы — номера словаря
    deep = Deep(lex, TOWER_TINY)
    for number in range(3000):
        deep.push(lex.id("w:%d" % (number % 40)))
    sleeper = Sleeper(deep)
    sleeper.resume()
    for number in range(6000):
        deep.push(lex.id("w:%d" % (number % 40)))
    time.sleep(0.2)
    sleeper.stop()
    expected = (deep.steps - deep.replayed) * deep.cfg.ctx + len(deep.buf)   # этап 551: только свежие шаги; поток — строки (куски)
    check("одновременная подача и учёба не теряют предметы", expected == deep.heard and sleeper.error is None,
          "изучено {}, ждёт {}, всего {}".format(deep.steps - deep.replayed, len(deep.buf), expected))


def run_all() -> None:
    """Все проверки этапа 546."""
    material_path()
    shared_drain()
    storage()
    threads()
    print("итог: провалов {}".format(len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
