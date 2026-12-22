# -*- coding: utf-8 -*-
"""Хранение рекуррентного субстрата в файл: data/recurrent.json
(этап 387).

Вынесено из recurrent.py по потолку строк методики (раздел 2;
прецеденты — neurostore.py у символьной модели, embedstore.py
у нейро-основы). Кирпичики (вход, выход, функция):

- flush() — пишет модель в файл при прощании (ленивая запись);
- _save() — модель и счётчики в JSON (квантование четыре знака —
  прецедент neurostore; файл несёт ЁМКОСТЬ: dim/hid/vocab_cap —
  смена констант не роняет файл, модель живёт своей ёмкостью,
  прецедент neurosize этапа 307);
- _load() — читает файл; битый или чужой формат — пустая модель
  (учится заново из живой речи, потеря не роняет программу);
- _reset() — пустая модель той же ёмкости (честный сброс).

Класс Storage — миксин: Recurrent наследует его одной строкой
(прецедент neurostore). Хранение знает про файлы (system.files)
и формат; про консоль и мышление — ничего.
"""
from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ..system import files

if TYPE_CHECKING:  # только для типов: импорта recurrent здесь нет
    from .recurrent import Recurrent

# Формат файла: чужой формат читается пустой моделью (молчаливая
# честность — прецедент neurogen.FORMAT).
FORMAT = "рекуррентный субстрат 1"


class Storage:
    """Хранимая половина Recurrent: файл переживает рестарт."""

    def flush(self) -> None:
        """Пишет модель в файл при прощании (ленивая запись)."""
        if self._dirty and self._path is not None:
            self._save()

    def _save(self) -> None:
        """Сохраняет модель и счётчики (квантование — четыре знака;
        битая запись не роняет программу — файлы.write_text)."""
        payload = {
            "формат": FORMAT,
            "dim": self.dim,
            "leak": self.leak,
            "vocab_cap": self.vocab_cap,
            "слова": list(self._words),
            "вх": [[round(value, 4) for value in row]
                   for row in self._e_in],
            "вых": [[round(value, 4) for value in row]
                    for row in self._e_out],
            "продолжения": {word: dict(nexts)
                            for word, nexts in self._follows.items()},
            "реплик": self._total,
            "позиций": self._tried,
            "попаданий": self._hits,
            "пар": self._trainer.pairs,
        }
        if not files.write_text(self._path,
                                json.dumps(payload, ensure_ascii=False)):
            return
        self._dirty = False

    def _load(self) -> None:
        """Читает модель из файла; битый файл — пустая модель."""
        raw = files.read_text(self._path)
        if not raw:
            return
        try:
            payload = json.loads(raw)
        except ValueError:
            return
        if not isinstance(payload, dict) \
                or payload.get("формат") != FORMAT:
            return
        words = payload.get("слова")
        e_in = payload.get("вх")
        e_out = payload.get("вых")
        if not all(isinstance(item, list) for item in
                   (words, e_in, e_out)):
            return
        if len(words) != len(e_in) or len(words) != len(e_out):
            return
        # Ёмкость файла главнее констант модуля: модель живёт
        # своей размерностью (прецедент neurosize, этап 307).
        dim = payload.get("dim")
        if not isinstance(dim, int) or dim <= 0 \
                or any(len(row) != dim for row in e_in) \
                or any(len(row) != dim for row in e_out):
            return
        leak = payload.get("leak")
        if not isinstance(leak, (int, float)) \
                or not 0.0 < leak < 1.0:
            return
        cap = payload.get("vocab_cap")
        if isinstance(cap, int) and cap > 0:
            self.vocab_cap = cap
        self.dim = dim
        self.leak = float(leak)
        self._vocab = {word: index
                       for index, word in enumerate(words)}
        self._words = list(words)
        self._e_in = [[float(value) for value in row]
                      for row in e_in]
        self._e_out = [[float(value) for value in row]
                       for row in e_out]
        follows = payload.get("продолжения")
        if isinstance(follows, dict):
            self._follows = {
                word: {other: int(count) if isinstance(count, int)
                       else 1 for other, count in nexts.items()}
                for word, nexts in follows.items()
                if isinstance(nexts, dict)}
        self._total = _int_or(payload.get("реплик"), 0)
        self._tried = _int_or(payload.get("позиций"), 0)
        self._hits = _int_or(payload.get("попаданий"), 0)
        self._trainer.pairs = _int_or(payload.get("пар"), 0)
        self._dirty = False

    def _reset(self) -> None:
        """Пустая модель той же ёмкости (честный сброс весов)."""
        from . import recutrain

        self._vocab = {}
        self._words = []
        self._e_in = []
        self._e_out = []
        self.leak = recutrain.LEAK
        self._follows = {}
        self._total = 0
        self._tried = 0
        self._hits = 0
        self._trainer.pairs = 0
        self._dirty = False


def _int_or(value, default: int) -> int:
    """Честное число из файла: не число — честный ноль/умолчание."""
    return value if isinstance(value, int) and value >= 0 else default
