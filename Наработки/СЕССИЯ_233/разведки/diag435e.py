# -*- coding: utf-8 -*-
"""Диагностика-5: семена луча и рост уровней в лоб."""
import sys
sys.path.insert(0, "/home/z/my-project/repo_AGI")

from agi.core import forge_meta, forge_search, forge_rank, forge_describe

SUBJECT = "сумма цифр чётного произведения"
PAIRS = [("2 4 3 6", "6"), ("1 4 5 8", "5"),
         ("9 8 3 6", "12"), ("7 3 8 2", "8")]
train = PAIRS[:3]
consts = forge_search.consts_of(SUBJECT, list(PAIRS))
givens = [g for g, _ in train]
answers = [a for _, a in train]

# 1) уровень 1 и его луч-семена
start = (tuple(givens), ())
seen = {forge_meta._key(start[0])}
level1 = forge_meta._grow([start], consts, seen)
print("уровень 1: состояний", len(level1))
for state, steps in level1[:40]:
    rank = forge_rank.score(state, answers) + forge_rank.lookahead(
        state, answers, {})
    print("   {:40s} ранг {:4d}  {}".format(
        forge_describe.describe(tuple(steps)), rank,
        [forge_search.to_text(v) for v in state][:2]))
beam1 = forge_rank.beam(
    [(forge_meta._key(s), s, st) for s, st in level1], answers, 32)
print("семян луча:", len(beam1))
for key, (state, steps) in beam1.items():
    print("   семя:", forge_describe.describe(tuple(steps)))

# 2) рост дыры в лоб от истинного префикса
print()
print("=== рост дыры от [4,3,6] ===")
hole_inputs = ([4, 3, 6], [4, 5, 8], [9, 8, 3, 6])
hseen = {forge_meta._key(hole_inputs)}
hole_level = [(hole_inputs, ())]
for depth in range(1, 5):
    grown = forge_meta._grow(hole_level, (1, 2, 3), hseen)
    names = [forge_describe.describe(tuple(st)) for _s, st in grown[:8]]
    match = [forge_describe.describe(tuple(st))
             for s, st in grown
             if all(forge_search.to_text(v) == t
                    for v, t in zip(s, answers))]
    print("уровень {}: состояний {}, совпадений {}".format(
        depth, len(grown), len(match)))
    if match:
        print("   СОВПАДЕНИЕ:", match[0])
    hole_level = grown[:64]
