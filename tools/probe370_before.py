# -*- coding: utf-8 -*-
r"""ЖИВАЯ ПРОБА 370 ДО КОДА — «ДУБЛЬ КОНСОЛИДАЦИИ ПРИ СТАРТЕ»
(открытая рана полного яруса, найдена ревизией 160: stage179_check
«нейро: живой перезапуск — модель пережила рестарт» падает — сосед
«акула» выпадает из топ-5 после рестарта; улика: «72 встречи»
после рестарта против 36 живьём).

КОНТЕКСТ ПО КОДУ. Живой оборот (repl.run) делает ДВА дела: фраза
пишется в ЖУРНАЛ (journal.write_user) и учит модель
(embed.hear); модель переживает перезапуск файлом data/embed.json
(ленивая запись FLUSH_EVERY и прощание). Консолидация при старте
(main.run -> state.embed.learn_history) перечитывает фразы
журнала тем же шагом — не зная, что файл УЖЕ содержит живую
учёбу ТЕХ ЖЕ фраз: старт учит их ВТОРОЙ раз, счёт встреч
(индекс продолжений) удваивается — 72 = 36 × 2, геометрия
искажается, сосед живого опыта падает из топ-5.

Проба меряет дубль напрямую, изолированной папкой (AGI_DATA):

- СЦЕНА А: «живая встреча» — фразы пишутся в журнал И учат
  модель (как repl.run), модель сохраняется;
- СЦЕНА Б: «рестарт» — новая модель читает файл, стартовая
  консолидация перечитывает журнал, счёт меряется снова
  (дубль = после / до);
- СЦЕНА В: контроль — свежая модель БЕЗ файла учится журналом
  (назначение консолидации: восстановление после потери файла)
  — путь обязан жить и после правки.

Проба — измерение, не экзамен: выходной код всегда 0.
Запуск: python tools/probe370_before.py
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = tempfile.mkdtemp(prefix="agi_probe370_")
os.environ["AGI_DATA"] = FOLDER
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from agi.core.state import AppState  # noqa: E402

# Материал (как проверка 179): живой опыт о двух морских словах.
TEACH = ("дельфин плавает в море", "акула плавает в море",
         "дельфин большой", "акула хищная") * 4


def meets(state: AppState, word: str) -> int:
    """Счёт встреч слова моделью (индекс продолжений)."""
    return state.embed.seen(word)


def scene_a() -> None:
    """А: живая встреча — журнал + модель, как repl.run."""
    print("Сцена А: ЖИВАЯ ВСТРЕЧА (журнал + модель)")
    state = AppState()
    state.journal.start_session()
    for phrase in TEACH:
        state.journal.write_user(phrase)  # repl.run пишет ДО оборота
        state.embed.hear(phrase)          # живая учёба
    state.embed.flush()
    print("  фраз в журнале: {}".format(
        len(state.journal.find_user(limit=1000))))
    print("  встреч «акула» живьём: {}".format(meets(state, "акула")))


def scene_b() -> None:
    """Б: рестарт — консолидация перечитывает журнал поверх файла."""
    print("Сцена Б: РЕСТАРТ (файл модели + консолидация журнала)")
    state = AppState()
    before = meets(state, "акула")
    print("  встреч в файле модели: {}".format(before))
    state.embed.learn_history(state.journal, state.bookmarks)
    after = meets(state, "акула")
    print("  встреч после консолидации: {}".format(after))
    print("  ДУБЛЬ: {:.2f}× (улика раны: 72 = 36 × 2)".format(
        after / max(before, 1)))


def scene_c() -> None:
    """В: контроль — свежая модель без файла учится журналом."""
    print("Сцена В: КОНТРОЛЬ (свежая модель — журналом)")
    model_file = Path(FOLDER) / "embed.json"
    saved = model_file.read_text(encoding="utf-8") \
        if model_file.exists() else None
    if saved is not None:
        model_file.unlink()
    fresh = AppState()
    fresh.embed.learn_history(fresh.journal, fresh.bookmarks)
    print("  встреч «акула» из журнала: {}".format(meets(fresh, "акула")))
    if saved is not None:
        model_file.write_text(saved, encoding="utf-8")
    print("  (назначение консолидации — восстановление: путь жив)")


def main() -> int:
    saved = os.environ.get("AGI_DATA")
    try:
        scene_a()
        print()
        scene_b()
        print()
        scene_c()
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(FOLDER, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
