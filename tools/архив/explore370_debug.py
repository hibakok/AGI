# -*- coding: utf-8 -*-
r"""РАЗВЕДКА 370 — ЧИСТЫЙ ДЕБАГ ДУБЛЯ КОНСОЛИДАЦИИ (рана 179).

Материал Наработок: правка прошлой сессии откачена, загадки две:
(1) знак не переживал загрузку (поле не читалось из файла),
(2) необъяснённый остаток +6 (консолидация с нулём знаков
добавила +6 встреч вместо +33).

Эта разведка НЕ правит код — только ПЕЧАТАЕТ по фразам:
- порядок фраз в find_user (reversed или прямой);
- приращение встреч «акула» ПО КАЖДОЙ фразе консолидации;
- состояние _last модели до/после рестарта (переживает ли файл);
- счёт total/pairs/ipairs по фазам.

Выходной код всегда 0. Запуск: python tools/explore370_debug.py
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = tempfile.mkdtemp(prefix="agi_exp370_")
os.environ["AGI_DATA"] = FOLDER
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from agi.core.state import AppState  # noqa: E402

TEACH = ("дельфин плавает в море", "акула плавает в море",
         "дельфин большой", "акула хищная") * 4


def meets(state: AppState, word: str) -> int:
    """Счёт встреч слова (индекс продолжений)."""
    return state.embed.seen(word)


def phase_a() -> None:
    """А: живая встреча — фразы в журнал + модель, с печатью шагов."""
    print("СЦЕНА А: живая встреча (журнал + модель)")
    state = AppState()
    state.journal.start_session()
    for index, phrase in enumerate(TEACH):
        state.journal.write_user(phrase)
        state.embed.hear(phrase)
        if index % 4 == 3:
            print("  после фразы {:>2} «{}»: акула={}".format(
                index, phrase, meets(state, "акула")))
    state.embed.flush()
    print("  итог А: акула={}, total={}, pairs={}, ipairs={}".format(
        meets(state, "акула"), state.embed.total(),
        state.embed._trainer.pairs, state.embed._trainer.ipairs))
    print("  хвост _last модели: {}".format(state.embed._last))


def phase_b() -> None:
    """Б: рестарт — печать по фразам, ЧТО добавляет консолидация."""
    print("\nСЦЕНА Б: рестарт (файл + консолидация по фразам)")
    state = AppState()
    print("  старт Б: акула={}, total={}, pairs={}, ipairs={}".format(
        meets(state, "акула"), state.embed.total(),
        state.embed._trainer.pairs, state.embed._trainer.ipairs))
    print("  хвост _last после загрузки: {}".format(state.embed._last))
    # Повторяем ТЕЛО learn_history вручную с печатью по фразам:
    from agi.core import embedtext, embedwords, text
    from agi.core import passage  # noqa: F401
    seen = state.journal.find_user(limit=1000)
    print("  find_user вернул {} фраз, порядок:".format(len(seen)))
    for phrase, _past in seen[:6]:
        print("    «{}» (прошлая={})".format(phrase, _past))
    print("    ... и ещё {}".format(len(seen) - 6))
    before = meets(state, "акула")
    for phrase, _past in reversed(seen):
        step_before = meets(state, "акула")
        words = [word for word in text.normalize(phrase).split()]
        state.embed._trainer.learn_stream(state.embed, state.embed._last,
                                          words)
        state.embed._last = words[-state.embed.context:]
        delta = meets(state, "акула") - step_before
        if delta:
            print("  +{} акула после «{}» (прямые слова: {})".format(
                delta, phrase, words))
    print("  итог Б: акула={} (было {})".format(
        meets(state, "акула"), before))


def phase_c() -> None:
    """В: контроль — свежая модель без файла, консолидация журналом."""
    print("\nСЦЕНА В: контроль (свежая модель — журналом)")
    model_file = Path(FOLDER) / "embed.json"
    saved = model_file.read_text(encoding="utf-8") \
        if model_file.exists() else None
    if saved is not None:
        model_file.unlink()
    fresh = AppState()
    fresh.embed.learn_history(fresh.journal, fresh.bookmarks)
    print("  итог В: акула={}".format(meets(fresh, "акула")))
    if saved is not None:
        model_file.write_text(saved, encoding="utf-8")


def main() -> int:
    saved = os.environ.get("AGI_DATA")
    try:
        phase_a()
        phase_b()
        phase_c()
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(FOLDER, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
