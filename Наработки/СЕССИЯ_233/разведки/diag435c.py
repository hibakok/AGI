# -*- coding: utf-8 -*-
"""Диагностика-3: дыра на истинном материале с узкими константами."""
import sys
import time
sys.path.insert(0, "/home/z/my-project/repo_AGI")

from agi.core import forge_meta, forge_search, forge_describe
from agi.core.forge_lang import apply_steps

# истинный префикс: числа -> больше(2) над входами примеров
PREFIX = (("числа", ()), ("больше", (2,)))
TRAIN = ["2 4 3 6", "1 4 5 8", "9 8 3 6"]
ANSWERS = ["6", "5", "12"]
hole_inputs = tuple(apply_steps(PREFIX, one) for one in TRAIN)
print("входы дыры:", hole_inputs)

for beam, consts in ((16, (1, 2, 3)), (48, (1, 2, 3)),
                     (16, (1, 2, 3, 4, 5, 6, 7, 8))):
    forge_meta.HOLE_BEAM = beam
    started = time.monotonic()
    holes = forge_meta._hole_search(hole_inputs, tuple(ANSWERS), consts)
    seconds = time.monotonic() - started
    print("луч {} константы {}: дыр найдено {} за {:.2f} с: {}".format(
        beam, consts, len(holes), seconds,
        [forge_describe.describe(one) for one in holes[:3]]))
