# -*- coding: utf-8 -*-
"""Диагностика-9: дыра с рангом, сцепленным через якорь (сумма_цифр)."""
import sys
import time
sys.path.insert(0, "/home/z/my-project/repo_AGI")

from agi.core import forge_search, forge_describe
from agi.core.forge_lang import apply_step, to_text

# истинный префикс (числа, больше 2) над входами примеров
HOLE_INPUTS = ([4, 3, 6], [4, 5, 8], [9, 8, 3, 6])
ANSWERS = ["6", "5", "12"]
CONSTS = (1, 2, 3)


def anchor_text(value):
    """Текст значения сквозь якорь: к_строке -> сумма_цифр."""
    text = to_text(value)
    if text is None:
        return None
    return to_text(apply_step("сумма_цифр", (), text))


def kind_of(values):
    kinds = set()
    for v in values:
        if isinstance(v, str):
            kinds.add("строка")
        elif isinstance(v, list):
            kinds.add("список")
        elif isinstance(v, int):
            kinds.add("число")
    return kinds.pop() if len(kinds) == 1 else "любой"


def key_of(values):
    return tuple(tuple(v) if isinstance(v, list) else v for v in values)


def anchor_beam(depth, width):
    """Перебор с круговым отбором по родам; ранг и сверка — якорем."""
    level = [HOLE_INPUTS]
    seen = {key_of(HOLE_INPUTS)}
    found = []
    for _ in range(depth):
        grown = []
        for state in level:
            kind = kind_of(state)
            for name, const in forge_search._variants(kind, CONSTS):
                new = tuple(apply_step(name, const, v) for v in state)
                if any(v is None for v in new):
                    continue
                key = key_of(new)
                if key in seen:
                    continue
                seen.add(key)
                grown.append(new)
        if not grown:
            break
        # ранг: полный якорный матч 100, частичный 10 (детерминизм вставки)
        by_kind = {}
        for state in grown:
            hits = sum(1 for v, a in zip(state, ANSWERS)
                       if anchor_text(v) == a)
            rank = -(hits * 100 if hits == len(ANSWERS) else hits * 10)
            by_kind.setdefault(kind_of(state), []).append((rank, state))
        picked = []
        while len(picked) < width:
            took = False
            for kind in sorted(by_kind):
                pool = by_kind[kind]
                if pool:
                    _rank, state = pool.pop(0)
                    picked.append(state)
                    took = True
                    if len(picked) >= width:
                        break
            if not took:
                break
        level = picked
        for state in level:
            if all(anchor_text(v) == a for v, a in zip(state, ANSWERS)):
                # дыра найдена: вернуть шаги? — пока просто факт
                found.append(state)
    return found, len(grown or [])


for width in (48, 96, 240):
    started = time.monotonic()
    found, grown = anchor_beam(4, width)
    print("ширина {}: якорных состояний-правд {} за {:.2f} с".format(
        width, len(found), time.monotonic() - started))
    for state in found[:4]:
        print("   значение:", [to_text(v) for v in state])
