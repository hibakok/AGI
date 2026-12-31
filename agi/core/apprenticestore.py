# -*- coding: utf-8 -*-
"""Склад ученика: дословные воспроизведения ответов учителя по видам (этап 490).

Хранение — договор формата файла data/apprentice.json; склад живёт
здесь, предложение и сверка — в apprentice.py (модуль поведения);
меняют их разные шаги (прецедент — twinstorage.py для absorbtwin.py).

Формат: {"kinds": {вид: {"exact": n, "totals": n, "firsts": n, "led": n}}}
- exact — сколько ответов вида Поток воспроизвёл ДОСЛОВНО (до учителя);
- totals — сколько ответов вида сверенено;
- firsts — сколько раз совпало хотя бы первое слово (мягкий сигнал);
- led — сколько оборотов вид ответил сам Поток (готовый вид).
Нет файла или чужой формат — пустой склад (мера начинает с нуля).

Кирпичики (вход → выход → функция):
- ApprenticeStore(path) — path None: склад только в ОЗУ (проверки),
  иначе — долговременный (переживает перезапуск);
- note(kind, exact, first, led) → None — учесть один свереный оборот;
- row(kind) → счётчики вида (нули, если вида не было);
- share(kind) → float — дословная доля вида (0, если ответов нет);
- ready(kind) → bool — готов ли вид (доля ≥ READY_SHARE, ответов ≥ READY_MIN);
- leading() → [вид] — виды, которые Поток ведёт сам (led ≥ LED_MIN);
- kinds() → [вид] — сверененные виды (по убыванию числа ответов);
- totals()/exact() → int — все свереные / все дословные обороты.
"""
from __future__ import annotations

import json
from typing import Dict, List, Optional

from ..system import files
from ..system.files import PathLike

READY_MIN = 3        # ответов вида, прежде чем его доля что-то доказывает
READY_SHARE = 0.75   # дословная доля вида, с которой вид считается готовым
LED_MIN = 3          # передач вида, после которых вид называется «ведёт сам»
ZERO = {"exact": 0, "totals": 0, "firsts": 0, "led": 0}


class ApprenticeStore:
    """Склад ученика: счётчики дословных воспроизведений по видам ответа."""

    def __init__(self, path: Optional[PathLike] = None) -> None:
        """path=None — склад только в ОЗУ (проверки); иначе — долговременный."""
        self._path = path
        self._rows: Dict[str, Dict[str, int]] = {}
        self.spoken = 0             # сколько раз Башня говорила собственным голосом (этап 510)
        if path is not None:
            self._load()

    def spoke(self) -> None:
        """Башня показала собственный голос (этап 510): счёт и запись."""
        self.spoken += 1
        self._save()

    def note(self, kind: str, exact: bool, first: bool, led: bool) -> None:
        """Учесть свереный оборот вида (пустой вид не учится вовсе)."""
        if not kind:
            return
        row = self._rows.setdefault(kind, dict(ZERO))
        row["totals"] += 1
        row["exact"] += int(exact)
        row["firsts"] += int(first)
        row["led"] += int(led)
        self._save()

    def row(self, kind: str) -> Dict[str, int]:
        """Счётчики вида (нули, если вида не сверяли)."""
        return self._rows.get(kind, dict(ZERO))

    def share(self, kind: str) -> float:
        """Дословная доля вида (0, если ответов вида не было)."""
        row = self._rows.get(kind)
        if not row or not row["totals"]:
            return 0.0
        return row["exact"] / row["totals"]

    def ready(self, kind: str) -> bool:
        """Готов ли вид: доля не ниже READY_SHARE и ответов не меньше READY_MIN."""
        row = self._rows.get(kind)
        return (bool(row) and row["totals"] >= READY_MIN
                and self.share(kind) >= READY_SHARE)

    def leading(self) -> List[str]:
        """Виды, которые Поток ведёт сам (по убыванию числа передач)."""
        kinds = [kind for kind, row in self._rows.items() if row["led"] >= LED_MIN]
        return sorted(kinds, key=lambda kind: -self._rows[kind]["led"])

    def kinds(self) -> List[str]:
        """Сверенные виды по убыванию числа ответов."""
        return sorted(self._rows, key=lambda kind: -self._rows[kind]["totals"])

    def totals(self) -> int:
        """Все свереные обороты."""
        return sum(row["totals"] for row in self._rows.values())

    def exact(self) -> int:
        """Все дословно воспроизведённые обороты."""
        return sum(row["exact"] for row in self._rows.values())

    def _save(self) -> None:
        """Сохраняет склад; тихая ошибка не роняет меру (ОЗУ жив)."""
        if self._path is None:
            return
        try:
            files.write_text(
                self._path,
                json.dumps({"kinds": self._rows, "spoken": self.spoken}, ensure_ascii=False))
        except (OSError, ValueError):
            pass

    def _load(self) -> None:
        """Чтение файла склада: битый или чужой формат — пустой склад."""
        raw = files.read_text(self._path)
        if not raw:
            return
        try:
            data = json.loads(raw)
        except ValueError:
            return
        if isinstance(data, dict):
            self.spoken = int(data.get("spoken", 0) or 0)
        kinds = data.get("kinds") if isinstance(data, dict) else None
        if not isinstance(kinds, dict):
            return
        for kind, row in kinds.items():
            if isinstance(row, dict):
                clean = {key: int(row.get(key, 0)) for key in ZERO}
                self._rows[str(kind)] = clean
