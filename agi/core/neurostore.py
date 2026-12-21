# -*- coding: utf-8 -*-
"""Хранение символьной нейро-модели в файл: вынесено из neurogen.py
гигиеной ЭТАПА 357 (потолок 500 строк модуля по методике, раздел 2;
прецедент — embedstore.py у нейро-основы и neurohear.py этапа 356).
Вырезано ДОСЛОВНО: порядок записи, формат файла и миграция ёмкости
(этап 307) не меняются вовсе — это те же кирпичики, в своём модуле.

Кирпичики (по методике: вход, выход, функция) — методы NeuroGen
(перемещены как есть):

- flush() — пишет модель в файл при прощании (ленивая запись);
- _maybe_flush() — раз в FLUSH_EVERY реплик живого оборота;
- _save() — модель и счётчики в JSON (квантование четыре знака,
  файл несёт ЁМКОСТЬ — смена переживается миграцией, этап 307);
- _load() — читает файл; битый или чужой — пустая модель (учится
  заново из живой речи, потеря не роняет программу);
- _reset() — пустая модель той же ёмкости (битые веса — сброс).

Класс Storage — миксин: те же методы, что жили в NeuroGen (код
перемещён ДОСЛОВНО), NeuroGen наследует их одной строкой
(прецедент — вынесение ветвей по методике). Хранение знает про
файлы (system.files) и формат; про консоль и мышление — ничего.
"""
from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ..system import files
from . import neurosize, neurotrain

if TYPE_CHECKING:  # только для типов: импорта neurogen здесь нет
    from .neurogen import NeuroGen


class Storage:
    """Хранимая половина NeuroGen: файл переживает рестарт."""

    def flush(self) -> None:
        """Пишет модель в файл при прощании (ленивая запись — честно)."""
        if self._dirty and self._path is not None:
            self._save()

    def _maybe_flush(self) -> None:
        """Ленивая запись: раз в FLUSH_EVERY реплик живого оборота."""
        from . import neurogen  # лениво: константы живого формата

        if (self._heard + self._answered + self._streamed) \
                % neurogen.FLUSH_EVERY == 0:
            if self._dirty and self._path is not None:
                self._save()

    def _save(self) -> None:
        """Сохраняет модель и счётчики (квантование — четыре знака,
        прецедент embedstore; битая запись не роняет программу).
        ЭТАП 307: файл несёт ЁМКОСТЬ (hidden/emb/context) — смена
        ёмкости переживается миграцией, а не сбросом модели."""
        from . import neurogen  # лениво: константы живого формата

        payload = {
            "формат": neurogen.FORMAT,
            "hidden": self._hidden,
            "emb": self._emb,
            "context": self._context,
            "chars": list(self._chars),
            "table": [[[round(value, 4) for value in row]
                       for row in place] for place in self._table],
            "w1": [[round(value, 4) for value in row]
                   for row in self._w1],
            "b1": [round(value, 4) for value in self._b1],
            "w2": [[round(value, 4) for value in row]
                   for row in self._w2],
            "b2": [round(value, 4) for value in self._b2],
            "steps": self._trainer.pairs,
            "heard": self._heard,
            "answered": self._answered,
            "streamed": self._streamed,
            "pairs": self._pairs,
        }
        files.write_text(self._path, json.dumps(payload, ensure_ascii=False))
        self._dirty = False

    def _load(self) -> None:
        """Читает модель из файла; битый или чужой файл — пустая
        модель (выучится заново из живой речи — потеря не роняет
        программу, прецедент embedstore.load).

        ЭТАП 307 (столп «Порождение смыслом», шаг (5) «ЁМКОСТЬ»;
        живая проба ДО кода — tools/probe307_before.py, сцена А):
        файл несёт ЁМКОСТЬ (hidden/emb/context; старый файл без
        полей читается стартовой — эволюция формата, не слом),
        и веса ДРУГОЙ ёмкости пересеиваются МИГРАЦИЕЙ (копия начала
        + малый шум — прецедент embedsize этапа 239), а не
        выбрасываются: подъём ёмкости больше не стоит пользователю
        всей выученной модели (до этапа смена HIDDEN 40 -> 64
        читала модель ПУСТОЙ — проба: пары 240 -> 0). Символы,
        счётчики и пары переживают смену ЦЕЛИКОМ.
        """
        from . import neurogen  # лениво: константы живого формата

        try:
            with open(self._path, encoding="utf-8") as stream:
                data = json.load(stream)
        except (OSError, ValueError):
            return
        if not isinstance(data, dict) or data.get("формат") != neurogen.FORMAT:
            return
        chars = data.get("chars")
        if not isinstance(chars, list):
            return
        # Ёмкость файла — данные модели (старый файл без полей —
        # стартовая: поведение прежних файлов побитово прежнее).
        try:
            hidden = int(data.get("hidden", self._hidden))
            emb = int(data.get("emb", self._emb))
            context = int(data.get("context", self._context))
        except (TypeError, ValueError):
            return
        if hidden <= 0 or emb <= 0 or context <= 0:
            return
        self._hidden, self._emb, self._context = hidden, emb, context
        # Символы заводятся честным путём remember (вложения —
        # детерминированные, потом перекрываются сохранёнными).
        for char in chars:
            if not self.remember(char):
                break
        try:
            table = [[[float(value) for value in row]
                      for row in place]
                     for place in data.get("table", [])]
            w1 = [[float(value) for value in row]
                  for row in data.get("w1", [])]
            b1 = [float(value) for value in data.get("b1", [])]
            w2 = [[float(value) for value in row]
                  for row in data.get("w2", [])]
            b2 = [float(value) for value in data.get("b2", [])]
        except (TypeError, ValueError):
            # Битые веса — модель честно пустая: учится заново,
            # а не падает на живом обороте (прежняя честность).
            self._reset()
            return
        # МИГРАЦИЯ (этап 307): старые формы пересеиваются в ёмкость
        # файла — копия начала + малый шум; символы и счётчики
        # переживают ЦЕЛИКОМ. Прежняя ёмкость весов читается их
        # собственными формами (table: места/вложения; w1: нейроны).
        # reset — засев миграции с одного начала: один файл даёт одни
        # веса при любой повторной загрузке (детерминизм).
        neurosize.reset()
        old_context = len(table) if table else context
        old_emb = len(table[0][0]) if table and table[0] else emb
        self._table = neurosize.migrate_context(
            neurosize.migrate_table(table, emb), context)
        while len(self._table) < context:
            self._table.append([])
        for place in self._table:
            while len(place) < len(self._chars):
                place.append(self._trainer.seed_vector(emb))
        self._w1, self._b1 = neurosize.migrate_w1(
            w1, b1, hidden, emb, context, old_emb, old_context)
        self._w2 = [neurosize.widen(row, hidden) for row in w2]
        while len(self._w2) < len(self._chars):
            self._w2.append(self._trainer.seed_vector(hidden))
            self._b2.append(0.0)
        self._b2 = list(b2[:len(self._chars)])
        self._trainer.pairs = int(data.get("steps", 0))
        self._heard = int(data.get("heard", 0))
        self._answered = int(data.get("answered", 0))
        # ЭТАП 306: старый файл без поля читается нулём — эволюция
        # формата, не слом (прецедент own_hits у модели себя).
        self._streamed = int(data.get("streamed", 0))
        self._pairs = int(data.get("pairs", 0))

    def _reset(self) -> None:
        """Пустая модель той же ёмкости (битые веса — честный сброс).

        Прямой сброс полей (повторный __init__ ушёл бы в бесконечный
        _load на том же кривом файле — прежний приём жив).
        """
        self._codes = {}
        self._chars = []
        self._table = []
        self._w1 = []
        self._b1 = []
        self._w2 = []
        self._b2 = []
        self._trainer = neurotrain.Trainer()
        self._heard = 0
        self._answered = 0
        self._streamed = 0
        self._pairs = 0
