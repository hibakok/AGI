# -*- coding: utf-8 -*-
"""Хранение Потока: словарь и счётчики — JSON, веса — сжатый float32.

Два файла в папке данных: stream.json (размеры, словарь, статистика,
счётчик шагов) и stream.bin (все веса подряд: позиционные, финальная
норма, слои, вложение — float32, zlib). Число весов при загрузке
сверяется с ожидаемым: не сошлось (другой размер модели) — веса честно
игнорируются, словарь и счётчики живут.

Кирпичики: weights_of (сеть -> плоский список), save (всё в папку),
load (из папки -> словарь, статистика, веса или None).
"""
from __future__ import annotations

import json
import zlib
from array import array
from pathlib import Path
from typing import List, Optional, Tuple

from .config import Config
from .tokens import Vocab

NAME_JSON = "stream.json"
NAME_BIN = "stream.bin"


def weights_of(net) -> List[float]:
    """Все веса сети плоским списком (порядок — как при загрузке)."""
    flat: List[float] = []
    for param in net.params:
        for row in param.w:
            flat.extend(row)
    for row in net.emb.w:
        flat.extend(row)
    for row in net.bias.w:            # этап 477: смещение головки — после вложения
        flat.extend(row)
    return flat


def weights_into(net, flat: List[float]) -> bool:
    """Разложить плоский список по весам; False — число не сошлось.

    Файл без смещения (записан до этапа 477) читается тоже: смещение
    остаётся нулями — прежний опыт не пропадает.
    """
    expected = 0
    for p in net.params:
        expected += len(p.w) * len(p.w[0])
    expected += len(net.emb.w) * net.emb.cols
    plain = len(flat) == expected
    if not plain and len(flat) != expected + len(net.bias.w):
        return False
    at = 0
    for param in net.params:
        for row in param.w:
            for j in range(len(row)):
                row[j] = flat[at]
                at += 1
        param.refresh()
    for row in net.emb.w:
        for j in range(len(row)):
            row[j] = flat[at]
            at += 1
    if not plain:
        for row in net.bias.w:
            row[0] = flat[at]
            at += 1
    return True


def save(folder: Path, config: Config, vocab: Vocab, net, step: int,
         stats: dict) -> None:
    """Записать модель в папку (пустая сеть — только словарь и счётчики)."""
    folder.mkdir(parents=True, exist_ok=True)
    data = {"config": list(config), "vocab": vocab.to_json(),
            "step": step, "stats": stats}
    if net is not None:
        packed = array("f", weights_of(net))
        (folder / NAME_BIN).write_bytes(zlib.compress(packed.tobytes(), 6))
    (folder / NAME_JSON).write_text(
        json.dumps(data, ensure_ascii=False), encoding="utf-8")


def load(folder: Path, config: Config
         ) -> Tuple[Vocab, int, dict, Optional[List[float]]]:
    """Прочитать модель: (словарь, шаг, статистика, веса или None)."""
    empty = (Vocab(config), 0, {}, None)
    path = folder / NAME_JSON
    if not path.exists():
        return empty
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        vocab = Vocab.from_json(data["vocab"], config)
        step = int(data.get("step", 0))
        stats = dict(data.get("stats", {}))
    except (OSError, ValueError, TypeError):
        return empty
    flat = None
    if list(data.get("config", [])) == list(config):
        try:
            packed = array("f")
            packed.frombytes(zlib.decompress((folder / NAME_BIN).read_bytes()))
            flat = packed.tolist()
        except (OSError, ValueError, zlib.error):
            flat = None
    return vocab, step, stats, flat
