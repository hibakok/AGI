# -*- coding: utf-8 -*-
"""ГОЛОС МОЗГА: порог уверенности, выученный исходами оборотов (этап 550).

Зачем: собственный голос Башни требовал, чтобы каждое слово продолжения было
не ниже 0,55 (streammind.MIN_PROB) — рукописное число, один на всю жизнь. Модель
с перплексией сотни такое слово почти не рождает: «не говорит -> нет исходов ->
не говорит» (круг, признанный этапом 521). Порог должен расти и падать САМ из
исходов: ответ мозга прозвучал, человек переспросил или поправил — порог
подрос (говорить труднее); разговор пошёл дальше — порог упал (мозгу верят
больше). По мере учёбы модели всё больше её ответов проходит порог — поведение
меняется без правки кода: это и есть свойство, которого не хватало программе.

Вход — исход оборота, где звучал голос мозга (рука «башня» политики голоса);
выход — порог 0..1 и строка «статуса». Функция — один порог для всех голосов
обучаемой модели (apprentice.tower_voice), переживает перезапуск
(data/brainvoice.json). Хранение — договор формата {"floor": f, "tried": n,
"won": m, "spoken": k}; нет файла или чужой формат — порог стартовый (0,45:
лепет живого размера — p 0,20–0,45 на слове, копия показанного — 0,9+).

Правила: порог всегда в [FLOOR_MIN, FLOOR_MAX]; неудача поднимает умножением
на UP, удача опускает умножением на DOWN (порядок считчиков не важен — важно
отношение: две удачи подряд стоят одной неудачи при UP·DOWN² ≈ 1).
"""
from __future__ import annotations

import json
import os
from typing import Dict, Optional

from ..system import files
from ..system.files import PathLike

FLOOR_START = 0.45    # стартовый порог слова: лепет живого размера идёт с p 0,20–0,45 (замер scripts/probe550_ground.py), копия — 0,9
FLOOR_MIN = 0.05      # ниже любого осмысленного слова модель не доверяют
FLOOR_MAX = 0.90      # выше — мозг молчит, пока не поумнеет
UP = 1.25             # множитель после неудачи
DOWN = 0.9            # множитель после удачи (UP·DOWN² = 1,01 — равновесие)


class BrainVoice:
    """Порог голоса мозга, выученный исходами оборотов (ОЗУ или data/brainvoice.json)."""

    def __init__(self, path: Optional[PathLike] = None) -> None:
        """path=None — только в ОЗУ (проверки); иначе — долговременный (переживает перезапуск)."""
        self._path = path
        self.floor = FLOOR_START
        self.tried = 0        # оборотов, где голос мозга звучал и был судим
        self.won = 0          # из них удачных (разговор пошёл дальше)
        self.spoken = 0       # сколько раз голос мозга прозвучал (счёт с рождения папки)
        if path is not None:
            self._load()

    def sure(self, probs) -> bool:
        """Уверено ли продолжение: каждое слово после первого — не ниже выученного порога
        (первое слово — выбор формы начала, с ним соперничают другие начала)."""
        inner = list(probs[1:]) if len(probs) > 1 else list(probs)
        return bool(inner) and min(inner) >= self.floor

    def note(self, won: bool) -> None:
        """Исход оборота, где звучал голос мозга: неудача поднимает порог, удача опускает."""
        self.tried += 1
        if won:
            self.won += 1
            self.floor = max(FLOOR_MIN, self.floor * DOWN)
        else:
            self.floor = min(FLOOR_MAX, self.floor * UP)
        self._save()

    def spoke(self) -> None:
        """Голос мозга показан человеку."""
        self.spoken += 1
        self._save()

    def line(self) -> str:
        """Строка «статуса»: порог, судимо, удачно, звучал."""
        return "мозг: порог слова {:.2f}; судимых оборотов {} (удачных {}); звучал {} раз".format(
            round(self.floor, 2), self.tried, self.won, self.spoken)

    def _load(self) -> None:
        raw = files.read_text(self._path)
        if not raw:
            return
        try:
            data = json.loads(raw)
        except ValueError:
            return
        if not isinstance(data, dict):
            return
        floor = data.get("floor")
        self.floor = min(FLOOR_MAX, max(FLOOR_MIN, float(floor))) if isinstance(floor, (int, float)) else FLOOR_START
        for name in ("tried", "won", "spoken"):
            value = data.get(name)
            if isinstance(value, int):
                setattr(self, name, value)

    def _save(self) -> None:
        if self._path is None:
            return
        try:
            files.write_text(self._path, json.dumps(self.to_json()))
        except OSError:
            pass   # авария диска не рвёт диалог

    def to_json(self) -> Dict[str, object]:
        """Словарь формата файла."""
        return {"floor": round(self.floor, 4), "tried": self.tried, "won": self.won, "spoken": self.spoken}


def line(state) -> str:
    """Строка «статуса» о мозге: порог голоса, судимые обороты, сколько звучал; тревоги
    фона (застрявший шаг) — здесь же, чтобы человек видел, что учёба выключена."""
    brain = getattr(state, "brainvoice", None)
    if brain is None:
        return ""
    parts = [brain.line()]
    for name, obj in (("поток", getattr(getattr(state, "stream", None), "background", None)),
                      ("ум", getattr(state, "mind_sleeper", None))):
        error = getattr(obj, "error", None)
        if error:
            parts.append("ВНИМАНИЕ, {}: {}".format(name, error))
    return "; ".join(parts)


def floor_of(state) -> float:
    """Порог голоса мозга состояния (состояния проверок без склада — прежний рукописный порог)."""
    brain = getattr(state, "brainvoice", None)
    return brain.floor if brain is not None else None
