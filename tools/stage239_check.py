#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 239: ёмкость субстрата — данные, миграция опыта.

Столп «Ёмкость субстрата» (ревизия 43, открыта по КОДУ; проба
насыщения tools/probe239_saturation.py — живые измерения ДО правок):
при словаре 1000 слов нормы входных векторов 0.05–0.23 — ни одно
слово не проходит ворота MIN_NORM=0.25, геометрия смысла запирается
целиком; причинная связь доказана серией (~10 пар/слово → ниже
порога; ~48 пар/слово → 0.79–1.56); обучение дольше не помогает
(9600 реплик — те же нормы); DIM=48/CONTEXT=5 зазор не поднимает.
Вывод пробы: сегодняшний ограничитель — не векторная ёмкость,
а схема шага; но ёмкость, захардкоженная в код, — потолок, который
нельзя поднять без обнуления опыта (хранилище отвергало файл
ЦЕЛИКОМ при любом несовпадении dim).

Этап 239 (эта сессия): ёмкость — ДАННЫЕ модели. Файл несёт «dim»
и «context»; смена ёмкости МИГРИРУЕТ опыт (векторы пересеиваются,
веса позиций добираются/обрезаются с нормировкой, проекции растут
вместе), а не выбрасывает его.

Что проверяется (живыми пробами):

1. ЁМКОСТЬ — ДАННЫЕ: новая модель рождается со стартовой ёмкостью
   embedsize.defaults(); файл несёт поля dim/context;
2. МИГРАЦИЯ ВВЕРХ: слова, счётчики, индекс продолжений переживают
   подъём 16->32 / 3->5; старые координаты копированы (допуск
   квантования 4 знака — прецедент этапа 232); новые — малый шум;
   веса позиций нормированы в 1; обучение продолжается;
3. МИГРАЦИЯ ВНИЗ: уменьшение 32->16 / 5->3 тоже сохраняет опыт;
4. ПРОЕКЦИИ РАСТУТ ВМЕСТЕ: матрицы space/sspace пересеиваются
   к новой dim;
5. СТАРЫЙ ФОРМАТ: файл до этапа (без «context») читается глубиной 3
   с миграцией к ожидаемой — эволюция формата, не слом;
6. ЖИВАЯ ПРОГРАММА: старт с наследованным файлом 16 читается,
   диалог проходит, файл перезаписывается с новой ёмкостью;
7. ПРОБА НАСЫЩЕНИЯ: скрипт пробы запускается и печатает кривые
   (проба — измерение, не экзамен).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect  # noqa: E402


def _isolated() -> tempfile.TemporaryDirectory:
    """Своя папка данных на проверку (AGI_DATA), как у всех этапов."""
    saved = os.environ.get("AGI_DATA")
    temp = tempfile.TemporaryDirectory(prefix="stage239_")
    os.environ["AGI_DATA"] = temp.name
    return temp, saved


def _drop(temp, saved) -> None:
    os.environ.pop("AGI_DATA", None)
    if saved is not None:
        os.environ["AGI_DATA"] = saved
    temp.cleanup()


def check_capacity_is_data() -> None:
    """Ёмкость живёт у модели; файл несёт dim и context."""
    from agi.core import embedsize
    from agi.core.embed import Embed

    model = Embed()
    expect("ёмкость: новая модель — стартовые данные",
           (model.dim, model.context) == embedsize.defaults(),
           "{}x{}".format(model.dim, model.context))
    model.hear("кит плавает в океане")
    model.hear("акула плавает в море")
    temp, saved = _isolated()
    try:
        from agi.core.state import AppState

        state = AppState()
        state.embed.hear("кит дышит лёгкими")
        state.embed.flush()
        raw = json.loads(Path(
            os.environ["AGI_DATA"], "embed.json").read_text())
        expect("ёмкость: файл несёт dim и context",
               raw.get("dim") == state.embed.dim
               and raw.get("context") == state.embed.context,
               "dim={} context={}".format(raw.get("dim"),
                                          raw.get("context")))
    finally:
        _drop(temp, saved)


def check_migration_up() -> None:
    """Подъём ёмкости 16->32 / 3->5 переживает опыт целиком."""
    temp, saved = _isolated()
    try:
        from agi.core.state import AppState
        import agi.core.embedsize as embedsize

        state = AppState()
        for phrase in ("кит это большое животное",
                       "кит плавает в океане",
                       "акула плавает в море",
                       "кит дышит лёгкими"):
            state.embed.hear(phrase)
        before = {word: list(state.embed._vec_in[
            state.embed._vocab[word]])
            for word in state.embed._words}
        counters = (state.embed._total, state.embed._tried,
                    state.embed._hits)
        follows = {word: dict(row) for word, row
                   in state.embed._follows.items()}
        state.embed.flush()
        del state

        embedsize.START_DIM = 32
        embedsize.START_CONTEXT = 5
        try:
            grown = AppState()
            model = grown.embed
            expect("миграция: ёмкость поднялась",
                   (model.dim, model.context) == (32, 5),
                   "{}x{}".format(model.dim, model.context))
            expect("миграция: слова пережили",
                   model._words == list(before.keys()),
                   str(model._words[:5]))
            kept = all(
                all(abs(model._vec_in[model._vocab[word]][j]
                        - before[word][j]) < 5e-5
                    for j in range(16))
                for word in before)
            expect("миграция: координаты копированы (допуск "
                   "квантования)", kept)
            sized = all(len(model._vec_in[index]) == 32
                        for index in range(len(model._words)))
            expect("миграция: векторы новой длины", sized)
            noise = all(
                all(abs(value) < 0.5 / 32 + 1e-9
                    for value in model._vec_in[index][16:])
                for index in range(len(model._words)))
            expect("миграция: добор — малый шум, не знание", noise)
            expect("миграция: веса позиций новой глубины",
                   len(model._posw) == 5,
                   str(model._posw))
            expect("миграция: веса нормированы в 1",
                   abs(sum(model._posw) - 1.0) < 1e-6,
                   str(sum(model._posw)))
            expect("миграция: счётчики пережили",
                   (model._total, model._tried, model._hits)
                   == counters,
                   str((model._total, model._tried, model._hits)))
            expect("миграция: индекс продолжений пережил",
                   model._follows == follows)
            model.hear("дельфин плавает в море")
            expect("миграция: обучение продолжается",
                   "дельфин" in model._vocab,
                   str(model._words[-3:]))
            model.flush()
            del grown
            again = AppState()
            expect("миграция: файл перезаписан новой ёмкостью",
                   (again.embed.dim, again.embed.context) == (32, 5),
                   "{}x{}".format(again.embed.dim,
                                  again.embed.context))
            expect("миграция: опыт пережил перезапуск",
                   again.embed._words == list(before.keys())
                   + ["дельфин"],
                   str(again.embed._words[-3:]))
            del again
        finally:
            embedsize.START_DIM = 16
            embedsize.START_CONTEXT = 3
    finally:
        _drop(temp, saved)


def check_migration_down() -> None:
    """Уменьшение ёмкости 32->16 / 5->3 тоже сохраняет опыт."""
    temp, saved = _isolated()
    try:
        from agi.core.state import AppState
        import agi.core.embedsize as embedsize

        state = AppState()
        state.embed.hear("кит плавает в океане")
        state.embed.hear("акула плавает в море")
        state.embed.flush()
        del state

        embedsize.START_DIM = 32
        embedsize.START_CONTEXT = 5
        try:
            grown = AppState()
            grown.embed.hear("дельфин плавает в море")
            grown.embed.flush()
            del grown
        finally:
            embedsize.START_DIM = 16
            embedsize.START_CONTEXT = 3
        shrunk = AppState()
        model = shrunk.embed
        expect("уменьшение: ёмкость вернулась",
               (model.dim, model.context) == (16, 3),
               "{}x{}".format(model.dim, model.context))
        expect("уменьшение: слова пережили",
               set(("кит", "плавает", "океане", "акула", "море",
                    "дельфин")).issubset(set(model._words)),
               str(model._words))
        expect("уменьшение: векторы прежней длины",
               all(len(row) == 16 for row in model._vec_in))
        model.hear("акула охотится в море")
        expect("уменьшение: обучение продолжается",
               "охотится" in model._vocab)
        del shrunk
    finally:
        _drop(temp, saved)


def check_projections_grow() -> None:
    """Матрицы space/sspace пересеиваются к новой ёмкости."""
    from agi.core import embedsize

    matrix = [[round(0.1 * row - 0.5, 4) for _ in range(4)]
              for row in range(16)]
    grown = embedsize.grow_matrix(matrix, 24)
    expect("проекции: старые строки копированы",
           grown[:16] == matrix, "")
    expect("проекции: новая высота", len(grown) == 24, str(len(grown)))
    expect("проекции: новые строки — малый шум",
           all(abs(value) < 0.5 / 24 + 1e-9
               for row in grown[16:] for value in row), "")
    cut = embedsize.grow_matrix(grown, 8)
    expect("проекции: укорачивание — начало",
           cut == grown[:8], "")
    weights = embedsize.context_weights([0.5, 0.5, 0.0], 5)
    expect("проекции: веса добором нормированы",
           len(weights) == 5 and abs(sum(weights) - 1.0) < 1e-6,
           str(weights))


def check_legacy_file() -> None:
    """Старый файл без поля context читается глубиной 3."""
    temp, saved = _isolated()
    try:
        from agi.core.state import AppState

        state = AppState()
        state.embed.hear("кит плавает в океане")
        state.embed.flush()
        del state
        path = Path(os.environ["AGI_DATA"], "embed.json")
        raw = json.loads(path.read_text())
        del raw["context"]
        path.write_text(json.dumps(raw, ensure_ascii=False,
                                   sort_keys=True))
        legacy = AppState()
        expect("старый формат: глубина без поля — 3",
               legacy.embed.context == 3,
               str(legacy.embed.context))
        expect("старый формат: опыт прочитан",
               "кит" in legacy.embed._vocab,
               str(legacy.embed._words[:4]))
        del legacy
    finally:
        _drop(temp, saved)


def check_live_restart() -> None:
    """Живая программа: наследованный файл читается, диалог жив."""
    temp, saved = _isolated()
    try:
        from agi.core.state import AppState

        state = AppState()
        state.embed.hear("кит дышит лёгкими")
        state.embed.hear("акула дышит жабрами")
        state.embed.flush()
        del state
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        first = subprocess.run(
            [sys.executable, "-m", "agi"],
            input="привет\nкит плавает чем\nвыход\n",
            capture_output=True, encoding="utf-8",
            errors="replace", cwd=str(ROOT), env=env, timeout=60)
        expect("живой перезапуск: старт и выход чисты",
               first.returncode == 0,
               first.stderr.strip()[:200])
        raw = json.loads(Path(
            os.environ["AGI_DATA"], "embed.json").read_text())
        expect("живой перезапуск: файл несёт новую ёмкость",
               raw.get("dim") == 16 and raw.get("context") == 3,
               "dim={} context={}".format(raw.get("dim"),
                                          raw.get("context")))
    finally:
        _drop(temp, saved)


def check_probe_runs() -> None:
    """Проба насыщения запускается и печатает кривые."""
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "probe239_saturation.py")],
        capture_output=True, encoding="utf-8", errors="replace",
        cwd=str(ROOT), timeout=600)
    expect("проба: скрипт жив",
           result.returncode == 0 and "насыщение" in result.stdout,
           result.stderr.strip()[:200])


CHECKS = (
    check_capacity_is_data,
    check_migration_up,
    check_migration_down,
    check_projections_grow,
    check_legacy_file,
    check_live_restart,
    check_probe_runs,
)


def run_all() -> None:
    """Все проверки этапа 239 (запускается из selfcheck)."""
    for check in CHECKS:
        check()


if __name__ == "__main__":
    run_all()
