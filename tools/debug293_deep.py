#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Диагностика этапа 293: переживает ли DEEP-ключ окна файл embed.json.

Строит живую модель с q3-ключами (3 встречи сводки), сохраняет файл,
перечитывает и сравнивает DEEP-части. Также печатает структуру слота.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))



from checklib import repl_learn  # noqa: E402


def deep_count(tnexts):
    """Сколько DEEP-ключей живёт в индексе (и сколько внутри целей)."""
    total = 0
    inner = 0
    for l1, part in tnexts.items():
        for l2, part2 in part.items():
            for l3, bucket in part2.items():
                if "::→" in bucket:
                    deep = bucket["::→"]
                    total += 1
                    for key, val in deep.items():
                        inner += len(val)
    return total, inner


def main() -> None:
    import checklib
    from agi.core.state import AppState

    tmp = checklib.isolated_data_dir()
    try:
        state = AppState(ram=False)
        repl_learn("мурена — это рыба", state)
        repl_learn("мурена живёт в реке", state)
        for _ in range(6):
            repl_learn("что ты знаешь про мурену", state)
        before = deep_count(state.embed._tnexts)
        print("до файла: DEEP-ключей={}, внутренних целей={}".format(*before))
        state.embed.flush()
        # Перезапуск: новое состояние на ТОЙ ЖЕ папке (AGI_DATA не тронут)
        state2 = AppState(ram=False)
        after = deep_count(state2.embed._tnexts)
        print("после файла: DEEP-ключей={}, внутренних целей={}".format(*after))
        ok = before == after and before[0] > 0
        print("ИТОГ:", "DEEP переживает файл" if ok else "DEEP ПОТЕРЯН")
        # Дамп одного DEEP-ведра для контроля формы
        for l1, part in state2.embed._tnexts.items():
            for l2, part2 in part.items():
                for l3, bucket in part2.items():
                    if "::→" in bucket:
                        print("пример: tnexts[{}][{}][{}][DEEP] = {}".format(
                            l1, l2, l3, bucket["::→"]))
                        return
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
