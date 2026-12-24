# -*- coding: utf-8 -*-
"""Профиль тяжёлого модуля: где время (cProfile по stage156)."""
import cProfile
import pstats
import io
import sys

sys.path.insert(0, "tools")

import stage156_check  # noqa: E402

pr = cProfile.Profile()
pr.enable()
stage156_check.run_all()
pr.disable()

s = io.StringIO()
pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(25)
print(s.getvalue())
