# -*- coding: utf-8 -*-
"""ДИСК ГЛУБИНЫ: примесь Deep — сохранить и прочитать Башню ума (формат DP3; этапы 538, 551, 555, 559).

В файле deep.bin: словарь строк, произношение слов, счётчики, число услышанных строк,
шаги, Башня (веса и моменты Адама) и кольцо повтора. Этап 566: запись — кусками (parts),
без сборки файла в одно целое: выросшая кора до ~2 ГБ, целое утраивало бы память при записи.

Кирпичики: DeepStore.parts() -> куски файла (запись ума); DeepStore.to_bytes() -> байты файла
целым (пробы); DeepStore.load_bytes(данные) -> True,
если формат DP3 прочитан (иначе False — глубина новорождённая).
"""
from __future__ import annotations

import json
from array import array

from ..stream.subwords import MARK
from ..stream.transformer import store as tower_store
from .speller import NAME, Speller

ROWS0 = 1024           # строк Башни при рождении
MARGIN = 512           # запас пустых строк сверх словаря при перестройке
MAGIC = b"DP3"


class DeepStore:
    """Примесь Deep: запись и чтение глубины ума (формат DP3)."""

    # --- диск -------------------------------------------------------------------

    def to_bytes(self) -> bytes:
        """Словарь строк, произношение, Башня, кольцо и буфер — в байты одним целым (пробы, малая кора)."""
        return b"".join(self.parts())

    def parts(self) -> list:
        """Файл глубины КУСКАМИ (этап 566; формат DP3 тот же): Башня — своими массивами, без сборки
        в целое — выросшая кора тяжела, копии целого не лезут в память. Запись ума — из кусков."""
        with self.lock:
            tower = tower_store.chunks(self.engine()) if self.tower is not None else []
            head = json.dumps({"names": self.names, "speller": self.speller.to_json(), "heard": self.heard,
                               "buf": len(self.buf), "cursor": self._cursor},
                              ensure_ascii=False).encode("utf-8")
            counts = array("I", (self.counts.get(i, 0) for i in range(len(self.names)))).tobytes()
        return [MAGIC, len(head).to_bytes(4, "little"), head, len(counts).to_bytes(4, "little"), counts,
                self.steps.to_bytes(4, "little"), self.replayed.to_bytes(4, "little"),
                sum(len(part) for part in tower).to_bytes(4, "little"), *tower, self.ring.tobytes()]

    def load_bytes(self, data: bytes) -> bool:
        """Прочитать DP3; чужой формат — False, глубина новорождённая."""
        try:
            if data[:3] != MAGIC:
                return False
            pos = 3
            (n,) = int.from_bytes(data[pos:pos + 4], "little"),
            pos += 4
            head = json.loads(data[pos:pos + n].decode("utf-8"))
            pos += n
            (n,) = int.from_bytes(data[pos:pos + 4], "little"),
            pos += 4
            counts = array("I")
            counts.frombytes(data[pos:pos + n])
            pos += n
            self.steps = int.from_bytes(data[pos:pos + 4], "little")
            self.replayed = int.from_bytes(data[pos + 4:pos + 8], "little")
            pos += 8
            (n,) = int.from_bytes(data[pos:pos + 4], "little"),
            pos += 4
            tower = memoryview(data)[pos:pos + n]      # без копии: массивы читаются кусками из байтов файла
            pos += n
            ring = array("q")
            ring.frombytes(data[pos:])
        except (ValueError, IndexError, KeyError, TypeError):
            return False
        self.names = [str(x) for x in head["names"]]
        self.heard = int(head.get("heard", 0))                  # этап 559: счётчик услышанного переживает перезапуск
        self._rows = {name: i for i, name in enumerate(self.names)}
        self.counts = {i: int(c) for i, c in enumerate(counts) if c}
        self.speller = Speller.from_json(head["speller"])
        self._mid = {i for i, name in enumerate(self.names)
                     if name.startswith(NAME) and not name[len(NAME):].startswith(MARK)}
        self._cursor = int(head.get("cursor", 0))
        self._grant = -1
        self.ring = ring
        self.buf = array("q", ring[-int(head.get("buf", 0)):] if head.get("buf", 0) else [])
        self.recent = array("q", ring[-self.cfg.ctx:])
        self.last = []
        if tower:
            self.tower = tower_store.loads(tower)
            self.rows, self.cfg = self.tower.rows, self.tower.cfg
        else:
            self.tower = None
            self.rows = max(ROWS0, (len(self.names) + MARGIN + 3) & ~3)
        return True
