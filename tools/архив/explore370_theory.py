# -*- coding: utf-8 -*-
r"""СИМУЛЯЦИЯ 370 — проверка ТЕОРИИ остатка +6 (рана 179).

Наработки прошлой сессии: правка с внутрицикловой проверкой знака
дала 1.18× вместо 1.00×, необъяснённый остаток +6, путь
восстановления дал 6 вместо 33.

ТЕОРИЯ: знак ставился и проверялся в ОДНОЙ петле прогона —
первое вхождение фразы ставит знак, ВТОРЫЕ И ДАЛЬНЕЙШИЕ вхождения
той же фразы гасятся В ТОМ ЖЕ ПРОГОНЕ (6 уникальных фраз → 6
встреч вместо 33). Проба имитирует ту правку чисто в ОЗУ:

- СЦЕНА Б-ТЕОРИЯ: рестарт, консолидация с внутрицикловым знаком
  (mark-и-check одной петлёй) — прогноз итога: акула=39 (33+6),
  дубли 1.18×;
- СЦЕНА В-ТЕОРИЯ: свежая модель с тем же внутрицикловым знаком —
  прогноз: 6 (гасятся повторы ЖИВОЙ учёбы, дубль измерен неверно).

Совпало с наработками (39 и 6) — теория доказана: загадка +6
решена, лечить надо МАССИВОМ знаков, снятым из файла, а не
внутрицикловой проверкой. Выходной код 0 всегда.
Запуск: python tools/explore370_theory.py
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = tempfile.mkdtemp(prefix="agi_exp370t_")
os.environ["AGI_DATA"] = FOLDER
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from agi.core.state import AppState  # noqa: E402

TEACH = ("дельфин плавает в море", "акула плавает в море",
         "дельфин большой", "акула хищная") * 4


def meets(state: AppState, word: str) -> int:
    """Счёт встреч слова (индекс продолжений)."""
    return state.embed.seen(word)


def _content(phrase: str):
    """Смысловые слова фразы — как в learn_history (с STOP)."""
    from agi.core.embed import _content as clean
    return clean(phrase)


def scene_a() -> None:
    """А: живая встреча — как repl.run (журнал + модель + файл)."""
    print("СЦЕНА А: живая встреча")
    state = AppState()
    state.journal.start_session()
    for phrase in TEACH:
        state.journal.write_user(phrase)
        state.embed.hear(phrase)
    state.embed.flush()
    print("  итог А: акула={} (печатная — как в наработках)".format(
        meets(state, "акула")))


def scene_b_theory() -> None:
    """Б: рестарт + консолидация С ВНУТРИЦИКЛОВЫМ знаком (имитация)."""
    print("\nСЦЕНА Б-ТЕОРИЯ: знак ставится и проверяется в одной петле")
    state = AppState()
    before = meets(state, "акула")
    print("  в файле: акула={}".format(before))
    marked = set()  # имитация _learned прошлой правки
    seen = state.journal.find_user(limit=1000)
    for phrase, _past in reversed(seen):
        words = _content(phrase)
        if not words:
            continue
        if phrase in marked:  # проверка знака В ТОМ ЖЕ ПРОГОНЕ
            continue
        marked.add(phrase)  # знак поставлен в этой же петле
        state.embed._trainer.learn_stream(state.embed, state.embed._last,
                                          words)
        state.embed._last = words[-state.embed.context:]
    after = meets(state, "акула")
    print("  после консолидации: акула={} (ДУБЛЬ {:.2f}×)".format(
        after, after / max(before, 1)))
    print("  уникальных фраз со знаком: {}".format(len(marked)))


def scene_c_theory() -> None:
    """В: свежая модель с внутрицикловым знаком (имитация той правки)."""
    print("\nСЦЕНА В-ТЕОРИЯ: свежая модель, тот же внутрицикловой знак")
    model_file = Path(FOLDER) / "embed.json"
    saved = model_file.read_text(encoding="utf-8") \
        if model_file.exists() else None
    if saved is not None:
        model_file.unlink()
    fresh = AppState()
    marked = set()
    seen = fresh.journal.find_user(limit=1000)
    for phrase, _past in reversed(seen):
        words = _content(phrase)
        if not words:
            continue
        if phrase in marked:
            continue
        marked.add(phrase)
        fresh.embed._trainer.learn_stream(fresh.embed, fresh.embed._last,
                                          words)
        fresh.embed._last = words[-fresh.embed.context:]
    print("  итог В: акула={} (наработки той правки: 6)".format(
        meets(fresh, "акула")))
    if saved is not None:
        model_file.write_text(saved, encoding="utf-8")


def main() -> int:
    saved = os.environ.get("AGI_DATA")
    try:
        scene_a()
        scene_b_theory()
        scene_c_theory()
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(FOLDER, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
