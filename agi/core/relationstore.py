# -*- coding: utf-8 -*-
"""Склад выученных связей и фраз-кандидатов: data/relations.json.

Гигиена этапа 257 (потолок 500 строк, прецеденты — viewstore.py
из opinion.py этапа 113, embedstatus.py из embed.py этапа 239):
класс Relations жил в relationlisten.py со дня рождения этапа 177
и дотянул файл до 499 строк — методика требует делить до упора.
Перенесено без изменения смысла: ключи, счётчики, потолки и формат
файла прежние до байта; relationlisten переэкспортирует Relations
(старый код и state.py зовут relationlisten.Relations как раньше);
новые кирпичи этапа 257 — предикаты свидетеля — живут
в relationwitness.py (своё место у своей ветви: склад — хранение,
предикаты — проверка, ветвь — слух).

Потолки честности (прежние, этап 177): кандидаты и связи не растут
бесконечно — старшие вытесняются (знание живёт в памяти; склад —
только строительные леса научения). Числа честны и названы
в проверках (tools/stage177_check.py, tools/stage257_check.py).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ..system import files
from ..system.files import PathLike
from . import text

# Повтор связи: сколько фраз с общим внутренним куском нужно, чтобы
# кусок стал связью. Одна встреча — совпадение, две — закономерность
# (прецеденты: MIN_SUPPORT meaninglisten, MIN_PEERS аналогии).
MIN_REPEAT = 2

# Потолки склада: кандидаты и связи не растут бесконечно — старшие
# вытесняются (знание живёт в памяти; склад — только строительные
# леса научения). Числа честны и названы в проверках.
MAX_CANDIDATES = 200
MAX_RELATIONS = 100


def stored_words(phrase: str) -> List[str]:
    """Нормализованные слова фразы склада (общая валюта text.normalize).

    Свой маленький кирпичик вместо приватного relationlisten._words
    (перенос без изменения смысла): склад чистит фразу сам, не тянуть
    же выслушивание ради одной строки (прецедент: viewstore не знает
    opinionhear).
    """
    return text.normalize(phrase).split()


class Relations:
    """Кандидаты (фразы) и связи (куски): переживает перезапуск.

    Кандидат — фраза без связи «это», которую не понял ни один
    механизм выслушивания: она ждёт повторения своей структуры.
    Связь — выученный внутренний кусок: слова связи, счёт встреч
    и фраза-свидетель (для честной строки «повторилась в «…»»).
    path=None — склад только в ОЗУ (проверки, «статус»: файлы
    не трогаются — тот же договор, что у всех частей состояния).
    """

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — склад только в ОЗУ; иначе — долговременный."""
        self._path = path
        self._candidates: Dict[str, int] = {}
        self._relations: Dict[str, Dict[str, object]] = {}
        if self._path is not None:
            self._load()

    def _load(self) -> None:
        """Чтение файла склада: тихая ошибка = пустой склад."""
        raw = files.read_text(self._path)
        if not raw:
            return
        try:
            data = json.loads(raw)
        except ValueError:
            return
        if not isinstance(data, dict):
            return
        candidates = data.get("candidates")
        if isinstance(candidates, dict):
            self._candidates = {
                str(phrase): 1 for phrase in candidates
                if isinstance(phrase, str)}
        relations = data.get("relations")
        if isinstance(relations, dict):
            for key, value in relations.items():
                if (isinstance(key, str) and isinstance(value, dict)
                        and isinstance(value.get("count"), int)
                        and value["count"] >= MIN_REPEAT):
                    self._relations[key] = {
                        "count": value["count"],
                        "example": str(value.get("example", "")),
                    }

    def _save(self) -> None:
        """Сохранение склада; тихая ошибка не роняет научение."""
        if self._path is None:
            return
        files.write_text(
            self._path,
            json.dumps({"candidates": self._candidates,
                        "relations": self._relations},
                       ensure_ascii=False))

    def remember(self, phrase: str) -> None:
        """Фраза — кандидат: ждёт повторения своей структуры."""
        key = text.normalize(phrase)
        if not key or key in self._candidates:
            return
        self._candidates[key] = 1
        while len(self._candidates) > MAX_CANDIDATES:
            oldest = next(iter(self._candidates))
            del self._candidates[oldest]
        self._save()

    def forget(self, phrase: str) -> None:
        """Кандидат понят (стал фактом) — уходит из склада."""
        if self._candidates.pop(text.normalize(phrase), None) is not None:
            self._save()

    def candidates(self) -> List[str]:
        """Кандидаты в порядке прихода (старшие первыми)."""
        return list(self._candidates)

    def learn(self, relation: Tuple[str, ...], example: str) -> None:
        """Выучить связь: рождение = повторы двух фраз-свидетелей.

        Рождение связи уже есть встреча в MIN_REPEAT фразах (текущая
        и свидетель повтора — обе приняты одной проверкой), счёт
        растёт с каждого нового разбора (reinforce); фраза-свидетель
        хранится для честной строки «повторилась в «…»». Дубль фразы
        отсеян раньше (кандидаты не дублируются), разобранная фраза
        уходит из склада — счёт не накручивается повтором одного
        высказывания.
        """
        key = " ".join(relation)
        entry = self._relations.get(key)
        if entry is None:
            if len(self._relations) >= MAX_RELATIONS:
                oldest = next(iter(self._relations))
                del self._relations[oldest]
            entry = {"count": MIN_REPEAT - 1, "example": ""}
            self._relations[key] = entry
        entry["count"] = int(entry["count"]) + 1
        entry["example"] = text.normalize(example)
        self._save()

    def reinforce(self, relation: Tuple[str, ...]) -> None:
        """Разбор фразы известной связью — тоже встреча связи."""
        entry = self._relations.get(" ".join(relation))
        if entry is not None:
            entry["count"] = int(entry["count"]) + 1
            self._save()

    def list_relations(self) -> List[Tuple[str, ...]]:
        """Выученные связи списками слов (алфавит — детерминизм)."""
        return sorted(tuple(key.split()) for key in self._relations)

    def count_relations(self) -> int:
        """Сколько связей выучено (для «статуса» и проверок)."""
        return len(self._relations)

    def count_candidates(self) -> int:
        """Сколько кандидатов ждёт повтора (для «статуса» и проверок)."""
        return len(self._candidates)
