# -*- coding: utf-8 -*-
"""Хранение Потока: запись и чтение модели из папки данных (вынесено из stream.py этапом 492).

Фасад Stream подошёл к потолку 500 строк методики; сохранение и чтение —
отдельный блок кирпичиков, который знает файлы данных и ничего не знает о
мышлении. Словарь и статистика — json, счёт — свой формат, веса — свой,
остальные взгляды — своими примесями (методы _*_save / _*_load); связи (слова,
сказанные вместе) — отдельным файлом stream.bind (bindmix.py).

Кирпичики: PersistMixin._stats (состояние -> словарь), PersistMixin.save
(модель -> файлы), PersistMixin.flush (ленивая запись после обучения),
PersistMixin.load (файлы -> модель; нет файлов или чужой профиль — пустая).
"""
from __future__ import annotations

import json

from .chunkmix import HISTORY
from .chunks import Chunks
from .config import PROFILE
from .features import HEAD_SCAN
from .meaning import Meaning
from .tokens import Vocab
from .wstore import load as load_weights, save as save_weights
from .cstore import dumps as dumps_count, loads as loads_count, load as load_count, save as save_count


class PersistMixin:
    """Примесь фасада Stream: запись и чтение модели."""

    def _stats(self) -> dict:
        """Числа состояния для файла (версия профиля, опыт, время, обрезка)."""
        return {"profile": PROFILE, "tokens": self.tokens, "wlearned": self.wlearned, "steps": self.steps,
                "loss": self.loss, "seconds": self.seconds, "speed": self.speed,
                "heard_lines": self.heard_lines, "talk_lines": self.talk_lines,
                "background_steps": self.background_steps, "pruned": self.pruned}

    def save(self) -> None:
        """Записать модель в папку данных (словарь и статистика — json, счёт — свой формат)."""
        if self.folder is None:
            return
        self.folder.mkdir(parents=True, exist_ok=True)
        tail = self._assoc_json()
        (self.folder / "stream.json").write_text(
            json.dumps({"vocab": self.vocab.to_json(), "stats": self._stats(),
                        "chunks": self.chunks.to_json(), "share": self.share,
                        "classes": self.classes.to_json(), "wshare": self.wshare,
                        "wcursor": self.wcursor, "wepochs": self.wepochs,
                        "wloss": self.wloss, "dshare": self.dshare,
                        "dcursor": self.dcursor, "depochs": self.depochs,
                        "dloss": self.dloss, "dretention": self.dretention,
                        "nshare": self.nshare, "ncursor": self.ncursor, "nepochs": self.nepochs,
                        "nloss": self.nloss, "nretention": self.nretention, "cshare": self.cshare,
                        "copyable": {str(k): v for k, v in self.copyable.items()},
                        "copygate": {"{},{}".format(*k): v for k, v in self.copygate.items()},
                        "wqueue": len(self.wqueue), "memory": self._episodes_json(),
                        "tshare": self.tshare, "tcursor": self.tcursor, "tepochs": self.tepochs, "tlap": self.tlap,
                        "tretention": self.tretention, "ttokens": self.ttokens, **tail},
                       ensure_ascii=False), encoding="utf-8")
        save_count(self.folder, self.counter)
        save_weights(self.folder, self.weights)
        (self.folder / "stream.meaning").write_bytes(self.classes.pack())   # векторы смысла и предсказатель классов
        self._deep_save()
        self._neuro_save()
        self._motor_save()
        self._attn_save()
        self._tower_save()
        self._rehearse_save()
        if self.history:      # история — корм сна: и после перезапуска весам есть что учить
            (self.folder / "stream.history").write_text(" ".join(map(str, self.history)), encoding="utf-8")
        (self.folder / "stream.chunks").write_bytes(dumps_count(self.chunk_counter))
        self._bind_save()   # этап 519: связи — свой файл stream.bind, только если менялись
        self.dirty = False

    def flush(self) -> None:
        """Ленивая запись: только если было обучение."""
        if self.dirty:
            self.save()

    def load(self) -> None:
        """Прочитать модель из папки данных (нет файлов или чужой профиль — пустая)."""
        try:
            data = json.loads((self.folder / "stream.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        stats = data.get("stats", {})
        if stats.get("profile") != PROFILE:
            return   # файл прежней (нейронной) модели: опыт счёта начинается заново
        self.vocab = Vocab.from_json(data.get("vocab", {}), self.config)
        counter = load_count(self.folder)
        if counter is None:
            return
        self.counter = counter
        self.chunks = Chunks.from_json(data.get("chunks", {}))
        self.share = float(data.get("share", 0.0))
        self.classes = Meaning.from_json(data.get("classes", {}))
        try:
            self.classes.unpack((self.folder / "stream.meaning").read_bytes())   # векторы смысла (нет файла — до первого сна)
        except OSError:
            pass
        self._episodes_load(data)
        self.wshare = float(data.get("wshare", 0.0))
        self.wcursor = int(data.get("wcursor", 0))
        self.wepochs = int(data.get("wepochs", 0))
        self.wqueue, self.wlead = [], []     # заполнится после чтения истории: хвост в wqueue токенов
        self.wloss = data.get("wloss")
        loaded = load_weights(self.folder, self.config.w_lr, self.config.w_cands)
        if loaded is not None:
            self.weights = loaded
        self.dshare = float(data.get("dshare", 0.0))
        self.dcursor = int(data.get("dcursor", 0))
        self.depochs = int(data.get("depochs", 0))
        self.dloss = data.get("dloss")
        self.dretention = data.get("dretention")
        self._deep_load()
        self.nshare = float(data.get("nshare", 0.0))
        self.ncursor = int(data.get("ncursor", 0))
        self.nepochs = int(data.get("nepochs", 0))
        self.nloss = data.get("nloss")
        self.nretention = data.get("nretention")
        self.cshare = float(data.get("cshare", 0.0))
        self.copyable = {int(k): float(v) for k, v in data.get("copyable", {}).items()}
        self.copygate = {tuple(int(x) for x in k.split(",")): float(v)
                         for k, v in data.get("copygate", {}).items()}
        self._assoc_load(data)
        self._neuro_load()
        self._motor_load()
        self._attn_load()
        self._tower_load()
        self._rehearse_load()
        self.tshare = float(data.get("tshare", 0.0))
        self.tcursor = int(data.get("tcursor", self.config.tower.ctx))
        self.tepochs = int(data.get("tepochs", 0))
        self.tlap = int(data.get("tlap", 0))
        self.tretention = data.get("tretention")
        self.ttokens = int(data.get("ttokens", 0))
        try:
            self.history = [int(one) for one in (self.folder / "stream.history").read_text(encoding="utf-8").split()][-HISTORY:]
            waiting = max(0, min(len(self.history), int(data.get("wqueue", 0))))
            self.wqueue = self.history[len(self.history) - waiting:]   # не выученное весами до выхода
            self.wlead = self.history[:len(self.history) - waiting][-HEAD_SCAN:]
        except (OSError, ValueError):
            self.history = []
        try:
            chunk_counter = loads_count((self.folder / "stream.chunks").read_bytes())
        except OSError:
            chunk_counter = None
        if chunk_counter is not None:
            self.chunk_counter = chunk_counter
        self.steps = int(stats.get("steps", 0))
        self.tokens = int(stats.get("tokens", 0))
        self.wlearned = int(stats.get("wlearned", 0))   # доля опыта, выученная весами, — за всю жизнь
        self.loss = stats.get("loss")
        self.seconds = float(stats.get("seconds", 0.0))
        self.speed = stats.get("speed")
        self.heard_lines = int(stats.get("heard_lines", 0))
        self.talk_lines = int(stats.get("talk_lines", 0))   # строки журнала, чьи исходы уже повторены (этап 514)
        self.background_steps = int(stats.get("background_steps", 0))
        self.pruned = int(stats.get("pruned", 0))
        self._bind_load()   # этап 519: связи читаются после словаря (нет файла — пустые)
