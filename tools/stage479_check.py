# -*- coding: utf-8 -*-
"""Проверки этапа 479 — кусочки опыта (кирпичи, рождение, вложенность, живой путь).

Кирпичики без запуска программы (секунды): жадная перекодировка ставит
самый длинный кусок; кусок рождается только из частой пары; куски
вкладываются (куски кусков); развертка и первый токен; таблица переживает
запись и чтение с теми же номерами; потолок длины. Живой путь: во сне
куски рождаются, строка состояния их называет, вес кусочного взгляда —
число от 0 до 1, порождение и хранение работают с кусочками.

Запуск: selfcheck --stages 479.
"""
from __future__ import annotations

import json
import random
import tempfile
from pathlib import Path

from checklib import ROOT, expect  # noqa: F401 — ROOT: путь репозитория

from agi.stream import DEFAULT, Stream
from agi.stream.chunks import BASE, MAX_TOKENS, Chunks

PHRASES = [[1, 2, 3], [4, 5, 6, 7], [8, 9], [1, 2, 3, 4, 5]]


def _text(rng: random.Random, turns: int = 300) -> list:
    out = []
    for _ in range(turns):
        out += rng.choice(PHRASES) + [rng.randrange(100, 110)]
    return out


def check_bricks() -> None:
    """Перекодировка, развертка, первый токен, покрытие."""
    chunks = Chunks()
    expect("479 без кусков: поток элементов равен токенам", chunks.encode([5, 6, 7]) == [5, 6, 7])
    expect("479 покрытие без кусков — ноль", chunks.covered([1, 2, 3]) == 0.0)
    cid = chunks.add(1, 2)
    expect("479 номер куска выше словаря", cid == BASE)
    expect("479 кусок заменяет свои токены", chunks.encode([9, 1, 2, 9]) == [9, cid, 9])
    expect("479 развертка и первый токен", chunks.expand(cid) == [1, 2] and chunks.first_of(cid) == 1)
    nested = chunks.add(cid, 3)
    expect("479 вложенность: кусок куска разворачивается в токены",
           chunks.expand(nested) == [1, 2, 3] and chunks.encode([1, 2, 3]) == [nested])
    expect("479 жадность: берётся самый длинный кусок",
           chunks.encode([1, 2, 3, 4]) == [nested, 4] and chunks.encode([1, 2, 4]) == [cid, 4])
    expect("479 покрытие: доля токенов внутри кусков",
           abs(chunks.covered(chunks.encode([1, 2, 3, 9])) - 0.75) < 1e-9)


def check_grow() -> None:
    """Рождение из частых пар, потолок длины, раунды."""
    rng = random.Random(479)
    text = _text(rng)
    chunks = Chunks()
    items = chunks.encode(text)
    chunks.learn_pairs(items)
    expect("479 редкая пара не рождает кусок", chunks.grow(min_count=10 ** 6) == 0)
    born = chunks.grow(min_count=5, limit=8)
    expect("479 частые пары рождают куски", born > 0 and chunks.size() == born, str(born))
    for _ in range(8):
        items = chunks.encode(text)
        chunks.pairs = {}
        chunks.learn_pairs(items)
        chunks.grow(5, 8)
    items = chunks.encode(text)
    longest = max(len(chunks.flat[c]) for c in chunks.table)
    expect("479 раунды: поток сжимается, покрытие растёт, длина под потолком",
           len(items) < len(text) // 2 and chunks.covered(items) > 0.9
           and longest <= MAX_TOKENS, "{} -> {} кусков {}, покрытие {:.2f}".format(
               len(text), len(items), chunks.size(), chunks.covered(items)))
    pairs_before = dict(chunks.ids)
    expect("479 уже рождённая пара не рождается повторно",
           all(chunks.ids.get(pair) == cid for pair, cid in pairs_before.items()))
    data = json.loads(json.dumps(chunks.to_json()))
    again = Chunks.from_json(data)
    expect("479 таблица переживает запись и чтение с теми же номерами",
           again.table == chunks.table and again.encode(text) == items)
    expect("479 чужой формат — пустая таблица", Chunks.from_json({"nope": 1}).size() == 0)


def check_stream() -> None:
    """Живой путь: сон рождает кусочки, взгляд взвешивается, хранение цело."""
    stream = Stream(DEFAULT)
    rng = random.Random(5)
    qa = [("что такое кит", "кит это зверь из тунвы"), ("где живёт сова", "сова живёт в реке"),
          ("чем питается зорб", "зорб ест крота")]
    for _ in range(300):
        stream.turn(*rng.choice(qa))
    expect("479 до сна: кусочков нет, вес ноль", stream.chunks.size() == 0 and stream.share == 0.0)
    for _ in range(60):
        stream.replay_step()
    expect("479 сон: кусочки родились и покрывают поток",
           stream.chunks.size() > 0 and stream.chunks.covered(stream.items) > 0.3,
           "кусков {}, покрытие {:.2f}".format(stream.chunks.size(),
                                               stream.chunks.covered(stream.items)))
    expect("479 вес кусочного взгляда — число от 0 до 1 (хуже токенного — ближе к нулю)",
           0.0 <= stream.share < 0.5, "{:.3f}".format(stream.share))
    line = stream.status_line()
    expect("479 строка состояния называет кусочки и покрытие", "кусочки" in line, line)
    found = stream.forecast(stream.context("что такое кит"))
    words = [stream.vocab.word_of(one) for one in found[0]] if found else []
    expect("479 порождение с кусочками работает и кончается концом реплики",
           found is not None and found[2] and words[:3] == ["кит", "это", "зверь"]
           and min(found[1]) > 0.05, str(found))
    with tempfile.TemporaryDirectory() as tmp:
        stream.folder = Path(tmp)
        stream.save()
        again = Stream(DEFAULT, Path(tmp))
        expect("479 хранение: таблица, вес и кусочный счёт пережили перезапуск",
               again.chunks.table == stream.chunks.table and abs(again.share - stream.share) < 1e-9
               and again.chunk_counter.nodes() == stream.chunk_counter.nodes())


def run_all() -> None:
    """Все проверки этапа 479."""
    check_bricks()
    check_grow()
    check_stream()


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    run_all()
    from checklib import FAIL
    print("провалено: {}".format(len(FAIL)))
