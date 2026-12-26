# -*- coding: utf-8 -*-
"""Диагностика-4: префиксы и дыра в новом дизайне."""
import sys
import time
sys.path.insert(0, "/home/z/my-project/repo_AGI")

from agi.core import forge_meta, forge_search, forge_describe
from agi.core.forge_lang import apply_steps

SUBJECT = "сумма цифр чётного произведения"
PAIRS = [("2 4 3 6", "6"), ("1 4 5 8", "5"),
         ("9 8 3 6", "12"), ("7 3 8 2", "8")]
train = PAIRS[:3]
consts = forge_search.consts_of(SUBJECT, list(PAIRS))
givens = [g for g, _ in train]
answers = [a for _, a in train]

prefixes = forge_meta._prefixes(givens, consts, answers)
print("префиксов-кандидатов:", len(prefixes))
truth_here = False
for steps, values in prefixes:
    mark = ""
    if list(steps) == [("числа", ()), ("больше", (2,))]:
        mark = " <=== ИСТИННЫЙ"
        truth_here = True
    print("  ", forge_describe.describe(steps), "->",
          [forge_search.to_text(v) for v in values], mark)
print("истинный префикс среди кандидатов:", truth_here)

print()
print("=== дыра на истинном материале (без луча) ===")
PREFIX = (("числа", ()), ("больше", (2,)))
hole_inputs = tuple(apply_steps(PREFIX, one) for one in givens)
started = time.monotonic()
holes = forge_meta._hole_search(hole_inputs, tuple(answers),
                                forge_meta.HOLE_CONSTS)
print("входы:", hole_inputs)
print("дыр найдено {} за {:.2f} с".format(len(holes),
                                          time.monotonic() - started))
for one in holes[:4]:
    print("  ", forge_describe.describe(one))
