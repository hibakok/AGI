# -*- coding: utf-8 -*-
"""Диагностика этапа 435: где теряется правда — префикс или дыра."""
import sys
sys.path.insert(0, "/home/z/my-project/repo_AGI")

from agi.core.state import AppState
from agi.core import forge_meta, forge_search, forge_describe

SUBJECT = "сумма цифр чётного произведения"
PAIRS = [("2 4 3 6", "6"), ("1 4 5 8", "5"),
         ("9 8 3 6", "12"), ("7 3 8 2", "8")]
train = PAIRS[:3]
consts = forge_search.consts_of(SUBJECT, list(PAIRS))
givens = [g for g, _ in train]
answers = [a for _, a in train]
print("consts:", consts)

prefixes = forge_meta._prefixes(givens, consts, answers)
print("префиксов-кандидатов:", len(prefixes))
for steps, values in prefixes:
    mark = " <== ПРАВДА" if forge_describe.apply(
        steps, givens[0]) is not None else ""
    print("  ", forge_describe.describe(steps), "->",
          [forge_search.to_text(v) for v in values])

print()
print("=== суффиксы ===")
suffixes = forge_meta._suffixes(answers)
for steps, values in suffixes:
    print("  ", steps or "(пусто)", "->",
          [forge_search.to_text(v) for v in values])

print()
print("=== дыра на истинном материале ===")
# истинный префикс: числа -> больше(2): [4,6],[4,8],[8,6]
hole_inputs = []
for g in givens:
    from agi.core.forge_lang import apply_steps
    hole_inputs.append(apply_steps(
        (("числа", ()), ("больше", (2,))), g))
print("входы дыры:", hole_inputs)
holes = forge_meta._hole_search(tuple(hole_inputs),
                                tuple(answers), consts)
print("найдено дыр:", len(holes))
for one in holes:
    print("  ", forge_describe.describe(one))
