# -*- coding: utf-8 -*-
"""Диагностика-8: поиск со сцепкой через якорный шаг (сумма_цифр)."""
import sys
import time
sys.path.insert(0, "/home/z/my-project/repo_AGI")

from agi.core import forge_search, forge_rank, forge_describe
from agi.core.forge_lang import apply_step, apply_steps, to_text

SUBJECT = "сумма цифр чётного произведения"
PAIRS = [("2 4 3 6", "6"), ("1 4 5 8", "5"),
         ("9 8 3 6", "12"), ("7 3 8 2", "8")]
train = PAIRS[:3]
consts = forge_search.consts_of(SUBJECT, list(PAIRS))
answers = [a for _, a in train]
probes = forge_search._probes(train)
tracks = tuple(g for g, _ in train) + tuple(probes)


def anchor_value(value):
    """Значение сквозь якорный шаг (сумма_цифр после к_строке)."""
    text = to_text(value)
    if text is None:
        return None
    return apply_step("сумма_цифр", (), text)


def anchor_search(depth, beam_width):
    """Перебор цепочек, где сверка с ответом идёт СКВОЗЬ якорь."""
    level = {forge_search._key(tracks): (tracks, ())}
    seen = set(level)
    found = []
    spent = 0
    while spent < depth:
        grown = []
        for state_key, (state, steps) in level.items():
            kind = forge_search._kind_of_state(state)
            for name, const in forge_search._variants(kind, consts):
                new = tuple(apply_step(name, const, v) for v in state)
                if any(v is None for v in new[:len(answers)]):
                    continue
                key = forge_search._key(new)
                if key in seen:
                    continue
                seen.add(key)
                grown.append((key, new, steps + ((name, const),)))
        if not grown:
            break
        level = forge_rank.beam(grown, answers, beam_width, {})
        for state, steps in level.values():
            if all(to_text(anchor_value(v)) == a
                   for v, a in zip(state, answers)):
                found.append(tuple(steps))
        spent += 1
    return found


for width in (240, 480, 1920):
    started = time.monotonic()
    found = anchor_search(5, width)
    seconds = time.monotonic() - started
    print("луч {}: найдено программ {} за {:.2f} с".format(
        width, len(found), seconds))
    for one in found[:3]:
        full = tuple(one) + (("к_строке", ()), ("сумма_цифр", ()))
        ok = all(to_text(apply_steps(full, g)) == a for g, a in PAIRS)
        print("   P = {} | целая {} шагов | все примеры: {}".format(
            forge_describe.describe(one), len(full), ok))
