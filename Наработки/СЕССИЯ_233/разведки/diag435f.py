# -*- coding: utf-8 -*-
"""Диагностика-6: где именно выпадает истинный префикс."""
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

start = (tuple(givens), ())
seen = {forge_meta._key(start[0])}
level1 = forge_meta._grow([start], consts, seen)
print("L1 grown:", len(level1))

beam1 = forge_rank.beam(
    [(forge_meta._key(s), s, st) for s, st in level1], answers, 32)
seeds = [(s, st) for s, st in beam1.values()]
print("семян:", len(seeds))

level2 = forge_meta._grow(seeds, consts, seen)
print("L2 grown:", len(level2))
truth = [st for s, st in level2
         if forge_describe.describe(tuple(st)) == "числа -> больше 2"]
print("истина в L2 grown:", bool(truth))
for s, st in level2:
    text = forge_describe.describe(tuple(st))
    if text.startswith("числа ->"):
        print("   L2 числа-ребёнок:", text,
              "числовой:", all(forge_meta._is_number(v) for v in s),
              "совпадение:",
              any(forge_search.to_text(v) in answers for v in s))
kept = forge_meta._keep(level2, answers)
print("после _keep:", len(kept))
truth_kept = [st for s, st in kept
              if forge_describe.describe(tuple(st)) == "числа -> больше 2"]
print("истина после _keep:", bool(truth_kept))
print("первые 40 после _keep:")
for s, st in kept[:40]:
    print("   ", forge_describe.describe(tuple(st)))
