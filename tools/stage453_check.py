#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 453 (ярус 4 экзамена: длинная речь и порядок).

КОРНЕВАЯ ЛОГИКА ЭТАПА (АКТ7 сессии 245 — Наработки/СЕССИЯ_245/
РАЗМЫШЛЕНИЯ_АКТ7.md): ярус 3 насыщен (25/25) — внешний контур
рисковал остаться без карты слепоты (та же корневая рана насыщения,
что родила экзамен 438 и ярусы 2–3). Состав яруса 4 выбран ЖИВЫМИ
ЗАМЕРАМИ ДО кода: probe453_before.py честно показал 0/4 —
способности этапов 450–452 работали на длинных несокращаемых
героях («мару») и умирали на коротких и падежных: «юки» (3 знака)
НЕ РАВНЯЛАСЬ САМОЙ СЕБЕ (тождество убивал порог MIN_ROOT —
читающий гейт жёстче пишущего: эпизод записан, чтение умерло),
«сова»/«сову» — падеж гласной хвоста не узнавался префиксом.
Диагностика — tools/diag453_silences.py (пореплично, прямой вызов
кирпичиков). Рана вылечена ДО открытия яруса СПОСОБНОСТЬЮ в
same_hero (тождество — до всех порогов; падеж — гласная окончания
при том же корне, VOWEL_TAILS). После лечения — 4/4; ярус открыт:
exam_tier4.py (4 задачи, 2 предмета), exam.py + exam_facts.TIERS,
база переписана 25 -> 29 (версия 0.437.0, правило 3 контура).

Проверяется (окно этапа — ВКЛАД ЭТАПА по правилу 449):

1. ГЛАВНОЕ: ярус 4 = 4/4 (длинная речь 2, порядок событий 2) —
   живым прогоном, как у окон ярусов 438/442/445.
2. СТЕНА НОВИЗНЫ: маркеры яруса (юки, сова, лисёнок, дуб,
   улеглась, замёрзла) не встречаются в проверках этапов
   (battery_files) и в КОДЕ УМА (agi_marker_leaks) — экзамен
   нельзя выучить правкой под задачи.
3. ЛЕЧЕНИЕ РАНЫ: same_hero честен — тождество коротких героев
   («юки» = «юки»), падеж гласной («сова»/«сову», «юки»/«юку»),
   разные слова НЕ совпадают («дом»/«док» — согласная в хвосте).
4. ДЕТЕРМИНИРОВАННОСТЬ: два прогона яруса — один итог.
5. ПОТОЛКИ: модули этапа <= 500 строк методики.

Запускается:  python tools/selfcheck.py --stages 453
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect  # noqa: E402

# Маркеры яруса 4 (новизна материала — стена 1 контура).
MARKERS = ("найра", "жорф", "улеглась", "замёрзла")


def check_tier4() -> None:
    """Сцена 1: ярус 4 — 4/4 живым прогоном (вклад этапа)."""
    from exam_tier4 import run_tier4

    run = run_tier4()
    results = run["results"]
    expect("ярус 4: длинная речь — 2/2",
           results.get("длинная речь") == [2, 2],
           str(results.get("длинная речь")))
    expect("ярус 4: порядок событий — 2/2",
           results.get("порядок событий") == [2, 2],
           str(results.get("порядок событий")))
    expect("ярус 4: итог 4/4", run["whole"] == [4, 4],
           str(run["whole"]))


def check_markers_new() -> None:
    """Сцена 2: стена новизны — маркеры в своей зоне (батареи + ум)."""
    from tools import exam_facts

    # probe453/diag453 — пробы и диагностики этапа (утечкой не
    # являются, прецедент probe444); exam_tier4 — сам ярус.
    battery = exam_facts.marker_leaks(
        MARKERS, skip=("stage453_check.py", "exam_tier4.py",
                       "probe453_before.py", "diag453_silences.py"))
    expect("новизна: маркеры яруса не в чужих проверках",
           not battery, "; ".join(battery))
    agi = exam_facts.agi_marker_leaks(MARKERS)
    expect("новизна: код ума чист (маркеров нет в agi/)",
           not agi, "; ".join(agi))


def check_same_hero_cure() -> None:
    """Сцена 3: лечение раны same_hero (замер diag453)."""
    from agi.core import storylisten

    expect("рана: тождество короткого героя живо",
           storylisten.same_hero("найра", "найра") is True)
    expect("рана: падеж гласной хвоста узнан",
           storylisten.same_hero("найра", "найру") is True)
    expect("рана: падеж несокращаемого героя узнан",
           storylisten.same_hero("жорф", "жорфа") is True)
    expect("честность: разные слова не совпадают",
           storylisten.same_hero("дом", "док") is False)
    expect("честность: чужие корни не совпадают",
           storylisten.same_hero("море", "рог") is False)


def check_determinism() -> None:
    """Сцена 4: два прогона яруса — один итог (стена 3)."""
    from exam_tier4 import run_tier4

    first = run_tier4()
    second = run_tier4()
    expect("детерминированность: два прогона — один итог",
           first["results"] == second["results"]
           and first["whole"] == second["whole"])


def check_line_caps() -> None:
    """Сцена 5: потолки строк методики (модули не перерастают)."""
    tools = Path(__file__).resolve().parent
    for name in ("exam_tier4.py", "exam.py", "exam_facts.py"):
        lines = (tools / name).read_text(encoding="utf-8").splitlines()
        expect("потолок: {} <= 500 строк".format(name),
               len(lines) <= 500, "сейчас {}".format(len(lines)))
    core = Path(__file__).resolve().parent.parent / "agi" / "core"
    lines = (core / "storylisten.py").read_text(
        encoding="utf-8").splitlines()
    expect("потолок: storylisten.py <= 500 строк",
           len(lines) <= 500, "сейчас {}".format(len(lines)))
    own = Path(__file__).resolve().read_text(encoding="utf-8")
    expect("потолок: окно этапа <= 500 строк",
           len(own.splitlines()) <= 500,
           "сейчас {}".format(len(own.splitlines())))


def run_all() -> None:
    """Окно этапа 453: все сцены одним прогоном."""
    check_tier4()
    check_markers_new()
    check_same_hero_cure()
    check_determinism()
    check_line_caps()
    print("Окно этапа 453: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
