# -*- coding: utf-8 -*-
"""Проверки этапа 540 — БЫСТРАЯ ПОДАЧА: громоздкий текст слышат только счёт и глубина (mind.hear_items(bulk)).

Что доказывает (секунды, только ОЗУ):
1. Громоздкий текст (>= BULK_MIN предметов) через bulk: счёт знает его порядок, глубина
   получила все предметы; векторы, смысл, связи и эпизоды НЕ учились (они дороже шага
   глубины и рассчитаны на диалог).
2. Отрицательный контроль: без bulk (тот же текст полным слухом) эпизоды и связи растут.
3. Скорость: bulk быстрее полного слуха минимум вдвое.
4. Живой путь: voice.file с длинным текстом — bulk; с коротким — полный слух.
Запуск: python3 tools/stage540_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import text  # noqa: E402
from agi.mind import voice  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from agi.mind.mind import BULK_MIN, Mind  # noqa: E402
from agi.stream.transformer.config import TOWER_TINY  # noqa: E402

FAILED = []
PASSED = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печатает строку, помечает провал."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    (PASSED if ok else FAILED).append(name)
    return ok


def _long_text() -> str:
    return "кит дышит лёгкими. дельфин живёт в океане. ворона откладывает яйца. " * 400


def run_all() -> None:
    """Все проверки этапа 540."""
    items = text.tokens(_long_text())
    bulk = Mind()
    start = time.perf_counter()
    bulk.hear_items(items, "файл", bulk=True)
    spent_bulk = time.perf_counter() - start
    count_knows = bulk.assoc.predict(bulk.history[-3:], (), 1)[0][1] > 0.9
    check("bulk: счёт выучил порядок текста", count_knows and bulk.tokens == len(items),
          "P {:.2f}, предметов {}".format(bulk.assoc.predict(bulk.history[-3:], (), 1)[0][1], bulk.tokens))
    check("bulk: глубина получила все предметы (этап 551: кусков не меньше предметов)", len(bulk.deep.buf) >= len(items),
          str(len(bulk.deep.buf)))
    check("bulk: векторы, смысл, связи и эпизоды не учились",
          bulk.embed.step == 0 and bulk.meaning.protos == {} and bulk.structure.pairs == 0 and len(bulk.episodes) == 0,
          "векторы {}, прототипы {}, связей {}, эпизодов {}".format(bulk.embed.step, len(bulk.meaning.protos), bulk.structure.pairs, len(bulk.episodes)))
    full = Mind()
    start = time.perf_counter()
    full.hear_items(items, "файл")
    spent_full = time.perf_counter() - start
    check("контроль: полный слух того же текста растит эпизоды и связи", len(full.episodes) > 100 and full.structure.pairs > 0,
          "эпизодов {}, связей {}".format(len(full.episodes), full.structure.pairs))
    check("bulk быстрее полного слуха минимум вдвое", spent_full > 2 * spent_bulk,
          "{:.2f} с против {:.2f} с на {} предметов".format(spent_bulk, spent_full, len(items)))
    state = AppState(ram=True)
    state.mind.deep = __import__("agi.mind.deep", fromlist=["Deep"]).Deep(state.mind.lex, TOWER_TINY)
    try:
        before = len(state.mind.episodes)
        voice.file(_long_text(), state)
        check("живой путь: длинный файл — bulk (эпизоды не растут)", len(state.mind.episodes) == before and state.mind.deep.steps > 0,
              "шагов глубины {}".format(state.mind.deep.steps))
        voice.file("кит дышит лёгкими.", state)
        check("живой путь: короткий файл — полный слух (эпизод записан)", len(state.mind.episodes) == before + 1)
    finally:
        streammind = __import__("agi.core.streammind", fromlist=["farewell"])
        streammind.farewell(state)
    print("stage540: проверок {}, провалов {}".format(len(PASSED) + len(FAILED), len(FAILED)))
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
