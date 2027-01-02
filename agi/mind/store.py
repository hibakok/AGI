# -*- coding: utf-8 -*-
"""Сохранение и восстановление ума на диске (папка data/ум).

Файлы: state.json — меры, хвосты истории и счёт состязаний; lexicon.json —
строки предметов; assoc.txt — таблицы «контекст -> что дальше»; episodes.json —
эпизоды; meaning.txt — прототипы смысла; structure.txt — связи слов (agi/mind/structure.py);
embed.bin — обучаемые векторы
(формат — agi/mind/embed.py); deep.bin — глубина: Башня с моментами Адама и
буфер услышанного (agi/mind/deep.py; пишется, когда Башня родилась);
policy.json — оценки способов и пар ответов (agi/mind/policy.py, этап 545). Каждый
файл пишется через временную копию и замену, поэтому прерванная запись не
портит прежнее состояние.

Кирпичики: save(mind, folder) -> None; load(mind, folder) -> bool (False —
на диске нет ума, он остаётся новорождённым).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from .gate import Gate


def _write(path: Path, data: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(data, encoding="utf-8")
    os.replace(tmp, path)


def _write_bytes(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def _write_parts(path: Path, parts) -> None:
    """Записать байты КУСКАМИ через временную копию (этап 566: глубина выросшей коры — без сборки в целое)."""
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as handle:
        for part in parts:
            handle.write(part)
    os.replace(tmp, path)


def _json(path: Path, data) -> None:
    _write(path, json.dumps(data, ensure_ascii=False))


def save(mind, folder: Optional[str]) -> None:
    """Записать все части ума в папку folder."""
    if folder is None:
        return
    path = Path(folder)
    path.mkdir(parents=True, exist_ok=True)
    _json(path / "state.json", {"tokens": mind.tokens, "material": mind.material, "phrases": mind.phrases, "surprise": mind.surprise,
                                "history": mind.history, "words": mind.words, "rehearsed": mind.rehearsed,
                                "hits": mind.hits, "last_role": mind.last_role, "order": mind.assoc.order,
                                "self_questions": mind.self_questions, "self_misses": mind.self_misses,
                                "word_steps": mind.word_steps,
                                "mixer": list(mind.mixer.wins) + [mind.mixer.contests],
                                "gate": mind.gate.to_list(),
                                "link_answers": mind.link_answers, "analogies": mind.analogies,
                                "pictures": mind.pictures, "spoken": mind.spoken,
                                "games": mind.acting.games, "wins": mind.acting.wins, "judged": mind.judged})
    _json(path / "lexicon.json", mind.lex.to_json())
    _write(path / "assoc.txt", "\n".join(mind.assoc.to_lines()))
    _json(path / "episodes.json", mind.episodes.to_json())
    _write(path / "meaning.txt", "\n".join(mind.meaning.to_lines()))
    _write(path / "structure.txt", "\n".join(mind.structure.to_lines()))
    _write(path / "reading.txt", "\n".join(mind.reading.to_lines()))            # этап 563: память чтения
    if getattr(mind, "_reading_saved", -1) != len(mind.reading.texts):         # указатель тяжёлый — пишем, когда чтение росло
        _write_bytes(path / "reading.idx", mind.reading.to_index_bytes())
        mind._reading_saved = len(mind.reading.texts)
    _write_bytes(path / "embed.bin", mind.embed.to_bytes())
    _json(path / "policy.json", mind.policy.to_json())
    if mind.deep.tower is not None:
        _write_parts(path / "deep.bin", mind.deep.parts())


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
        structure_file = path / "structure.txt"
        if structure_file.exists():
            mind.structure.load_lines(structure_file.read_text(encoding="utf-8").splitlines())
        reading_text = path / "reading.txt"              # этап 563: нет файлов — чтение пустое
        if reading_text.exists():
            mind.reading.load_lines(reading_text.read_text(encoding="utf-8").split("\n"))
        reading_index = path / "reading.idx"
        if reading_index.exists():
            mind.reading.load_index_bytes(reading_index.read_bytes())
        policy_file = path / "policy.json"                 # этап 545: нет файла — политика без исходов
        if policy_file.exists():
            mind.policy.load_json(json.loads(policy_file.read_text(encoding="utf-8")))
    except (ValueError, KeyError, IndexError, OSError):
        return False
    mind.tokens = state.get("tokens", 0)
    mind.material = state.get("material", 0)
    mind.phrases = state.get("phrases", 0)
    mind.surprise = state.get("surprise")
    mind.history = list(state.get("history", []))
    mind.words = list(state.get("words", []))
    mind.rehearsed = state.get("rehearsed", 0)
    mind.hits = state.get("hits", 0)
    mind.self_questions = state.get("self_questions", 0)
    mind.self_misses = state.get("self_misses", 0)
    mind.last_role = state.get("last_role", "")
    mind.word_steps = state.get("word_steps", 0)
    mind.link_answers = state.get("link_answers", 0)
    mind.analogies = state.get("analogies", 0)
    mind.pictures = state.get("pictures", 0)
    mind.spoken = state.get("spoken", 0)
    mind.judged = state.get("judged", 0)
    mind.acting.games = state.get("games", 0)
    mind.acting.wins = state.get("wins", 0)
    mixer = state.get("mixer")
    if mixer:
        # записи прежних версий: победы всех бывших взглядов и счёт состязаний; новым взглядам — по победе заранее
        views = len(mind.mixer.wins)
        wins = [int(won) for won in mixer[:-1]][:views]
        mind.mixer.wins = wins + [1] * (views - len(wins))
        mind.mixer.contests = int(mixer[-1])
    gate = state.get("gate")                             # этап 556: нет записи — вентиль молодой
    if gate:
        mind.gate = Gate.from_list(gate, mind.deep.cfg.d)
    mind.assoc.tokens = mind.tokens
    mind.last_row = len(mind.episodes.rows) - 1
    vectors = path / "embed.bin"
    if vectors.exists():
        mind.embed.load_bytes(vectors.read_bytes())   # нет файла или другой формат — векторы новорождённые
    depth = path / "deep.bin"                         # этап 538: нет файла — глубина новорождённая, строки подогнаны под словарь
    if depth.exists():
        mind.deep.load_bytes(depth.read_bytes())
    mind.deep.fit()
    mind.holo.rebuild(mind.episodes)      # этап 543: голограммы и слова пробела восстанавливаются из эпизодов
    mind._rebuild_fanin()
    return True
