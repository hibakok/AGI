# -*- coding: utf-8 -*-
"""Структура экзамена ума — единый источник для окон проверок.

ЭТАП 449 (сессия 243; лечение корня «самоломающиеся окна»): окна
этапов 438–445 зашивали глобальные снимки базы («18 задач», «6/7»,
«25/25») — открытие яруса 3 оставило семь красных проверок, а окно
445 сломалось бы при первом же ярусе 4. ПРАВИЛО ЭТАПА 449: окно
этапа N меряет ВКЛАД этапа N (свой ярус, свой предмет, свой
механизм) и постоянные скелеты (регистрация, потолки строк);
глобальные итоги базы растут и выводятся ТОЛЬКО отсюда — из явной
структуры ярусов. Открытие нового яруса = одна строка в TIERS,
старые окна не правятся вовсе.

Запускается как модуль мастерской (tools/, не программа): окна
импортируют его функции, сам он ничего не запускает.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
BASELINE = TOOLS / "exam_baseline.json"

# Каким ярусом какие предметы открыты. Постоянная структура: растёт
# только открытием нового яруса (одна строка); предметы яруса —
# навсегда (ярусы заморожены правилом 4 контура, docs/Экзамен ума.md).
TIERS: Dict[str, Tuple[str, ...]] = {
    "ярус 1": ("память", "обучение в диалоге", "аналогия",
               "вычисление", "нить разговора", "честность",
               "цепочка", "программирование"),
    "ярус 2": ("восприятие", "миры", "рассуждение"),
    "ярус 3": ("звук", "совместная игра", "длинное рассуждение"),
    # ЭТАП 453 (открытие яруса 4 — одна строка, правило этапа 449):
    # длинная речь (рассказ из разговора, второй герой) и порядок
    # событий (начало истории, хронология в рассказе) — состав
    # живыми замерами ДО кода (probe453/diag453, сессия 245).
    "ярус 4": ("длинная речь", "порядок событий"),
}


def load_base() -> dict:
    """Живая база экзамена (пустая — если нет/битая)."""
    try:
        data = json.loads(BASELINE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def results() -> dict:
    """Предметы базы: {имя: [взято, всего]}."""
    return load_base().get("run", {}).get("results", {})


def tier_subjects(tier: str) -> List[str]:
    """Предметы яруса, живые в базе (вклад яруса цел)."""
    live = results()
    return [name for name in TIERS[tier] if name in live]


def tier_totals(tier: str) -> List[int]:
    """Суммы яруса по живой базе: [взято, всего]."""
    live = results()
    pair = [0, 0]
    for name in TIERS[tier]:
        if name in live:
            pair[0] += int(live[name][0])
            pair[1] += int(live[name][1])
    return pair


def whole() -> List[int]:
    """Глобальный итог базы [взято, всего].

    Растёт с ярусами — зашивать его в окно ЗАПРЕЩЕНО (правило
    этапа 449): допустимы только пороги «не меньше» для факта
    «база несёт все открытые ярусы».
    """
    return load_base().get("run", {}).get("whole", [0, 0])


def battery_files() -> List[Path]:
    """Файлы батарей этапов и их инфраструктура — зона стен маркеров.

    Правило этапа 449: стена маркеров сканирует БАТАРЕИ (модули
    проверок этапов, selfcheck, golden, checklib, stages) и КОД
    ПРОГРАММЫ (agi_marker_leaks). Пробы, разведки и диагностики
    мерят программу своими словами и утечкой не являются: проба
    фронта экзамена — преднамеренное взятие яруса (прецедент —
    probe444 мерил красную «форму» этапа 444).
    """
    files = [p for p in TOOLS.glob("stage*_check.py")]
    files += [TOOLS / name for name in
              ("selfcheck.py", "golden.py", "checklib.py", "stages.py")]
    return [p for p in files if p.exists()]


def marker_leaks(markers: Iterable[str],
                 skip: Iterable[str] = ()) -> List[str]:
    """Утечки маркеров в батареях: ['файл: маркер', ...].

    skip — имена файлов-владельцев: окно, ведущее стену, легально
    хранит маркеры СВОЕГО яруса в тексте (список маркеров яруса).
    """
    skipped = set(skip)
    leaks: List[str] = []
    for path in battery_files():
        if path.name in skipped:
            continue
        text = path.read_text(encoding="utf-8").lower()
        for marker in markers:
            if marker.lower() in text:
                leaks.append("{}: {}".format(path.name, marker))
    return leaks


def agi_marker_leaks(markers: Iterable[str]) -> List[str]:
    """Утечки маркеров в КОДЕ ПРОГРАММЫ (agi/, только исходники).

    Главный путь утечки стены — программа, подогнанная под материал
    задач: маркер в исходнике ума — красный. Замер этапа 449 нашёл
    три комментария эпохи 446–447 (иллюстрации лечения в докстрингах)
    — вычищены тем же этапом: заменены нейтральными словами,
    поведение не тронуто (комментарии, не код).
    """
    leaks: List[str] = []
    for path in sorted(ROOT.glob("agi/**/*.py")):
        if "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8").lower()
        for marker in markers:
            if marker.lower() in text:
                leaks.append("{}: {}".format(
                    path.relative_to(ROOT).as_posix(), marker))
    return leaks
