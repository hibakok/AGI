# -*- coding: utf-8 -*-
"""Диагностика-2 этапа 435: мета-глубина в лоб."""
import sys
import time
sys.path.insert(0, "/home/z/my-project/repo_AGI")

from agi.core import forge_search

SUBJECT = "сумма цифр чётного произведения"
PAIRS = [("2 4 3 6", "6"), ("1 4 5 8", "5"),
         ("9 8 3 6", "12"), ("7 3 8 2", "8")]

# правда шестью шагами, канон должен найтись глубиной 7
for depth, beam in ((5, 1920), (6, 1920), (7, 1920), (7, 1920 * 4)):
    started = time.monotonic()
    status, payload = forge_search.find(
        SUBJECT, list(PAIRS), budget=(depth, beam))
    seconds = time.monotonic() - started
    print("глубина {} луч {} -> {} ({:.1f} с) {}".format(
        depth, beam, status, seconds,
        payload if payload else ""))
    if status == "ок":
        break
