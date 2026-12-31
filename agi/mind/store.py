# -*- coding: utf-8 -*-
"""Сохранение и восстановление ума на диске (папка data/ум).

Файлы: state.json — меры и хвосты истории; lexicon.json — строки предметов;
assoc.txt — таблицы «контекст -> что дальше»; episodes.json — эпизоды;
meaning.txt — прототипы смысла. Каждый файл пишется через временную копию и
замену, поэтому прерванная запись не портит прежнее состояние.

Кирпичики: save(mind, folder) -> None; load(mind, folder) -> bool (False —
на диске нет ума, он остаётся новорождённым).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional


def _write(path: Path, data: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(data, encoding="utf-8")
    os.replace(tmp, path)


def _json(path: Path, data) -> None:
    _write(path, json.dumps(data, ensure_ascii=False))


def save(mind, folder: Optional[str]) -> None:
    """Записать все части ума в папку folder."""
    if folder is None:
        return
    path = Path(folder)
    path.mkdir(parents=True, exist_ok=True)
    _json(path / "state.json", {"tokens": mind.tokens, "phrases": mind.phrases, "surprise": mind.surprise,
                                "history": mind.history, "words": mind.words, "rehearsed": mind.rehearsed,
                                "hits": mind.hits, "last_role": mind.last_role, "order": mind.assoc.order})
    _json(path / "lexicon.json", mind.lex.to_json())
    _write(path / "assoc.txt", "\n".join(mind.assoc.to_lines()))
    _json(path / "episodes.json", mind.episodes.to_json())
    _write(path / "meaning.txt", "\n".join(mind.meaning.to_lines()))


def load(mind, folder: Optional[str]) -> bool:
    """Восстановить ум из папки folder. Нет папки или файл повреждён — False."""
    if folder is None:
        return False
    path = Path(folder)
    if not (path / "state.json").exists():
        return False
    try:
        state = json.loads((path / "state.json").read_text(encoding="utf-8"))
        mind.lex.load_json(json.loads((path / "lexicon.json").read_text(encoding="utf-8")))
        mind.assoc.load_lines((path / "assoc.txt").read_text(encoding="utf-8").splitlines())
        mind.episodes.load_json(json.loads((path / "episodes.json").read_text(encoding="utf-8")))
        mind.meaning.load_lines((path / "meaning.txt").read_text(encoding="utf-8").splitlines())
    except (ValueError, KeyError, IndexError, OSError):
        return False
    mind.tokens = state.get("tokens", 0)
    mind.phrases = state.get("phrases", 0)
    mind.surprise = state.get("surprise")
    mind.history = list(state.get("history", []))
    mind.words = list(state.get("words", []))
    mind.rehearsed = state.get("rehearsed", 0)
    mind.hits = state.get("hits", 0)
    mind.last_role = state.get("last_role", "")
    mind.assoc.tokens = mind.tokens
    mind.last_row = len(mind.episodes.rows) - 1
    return True
