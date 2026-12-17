#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Диагност: стоимость яруса 298 на живом круге (чистый против яруса).

Профилирует круг 12 реплик дважды: чистый код (stash) и с правками
этапа 298. Показывает, что остаточная разница времени круга — НЕ
в twinmentor (ярус после оптимизаций ~0.03 с на круг), а в общем
шуме таймингов (embedvocab._refresh живёт в обоих прогонах).
Запуск: python tools/debug298_timing.py [rounds]
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

CODE = '''
import sys, time, cProfile, pstats, io
sys.path.insert(0, ".")
sys.path.insert(0, "..")
from checklib import repl_turn
from agi.core.state import AppState
round_phrases = (
    "привет", "что такое флюгер",
    "флюгер это прибор для определения направления ветра",
    "что ты знаешь про флюгер", "сколько будет 14 + 27",
    "считай римские числа", "сколько будет XIV + VI",
    "чем ты слышишь мнения", "как ты ищешь факты",
    "какой у тебя модуль памяти", "какая у тебя структура",
    "что изменится если убрать модуль memory",
)
state = AppState(ram=True)
for phrase in round_phrases:
    repl_turn(phrase, state)
t0 = time.monotonic()
for phrase in round_phrases:
    repl_turn(phrase, state)
print("круг2: {:.3f} с".format(time.monotonic() - t0))
pr = cProfile.Profile()
pr.enable()
for phrase in round_phrases:
    repl_turn(phrase, state)
pr.disable()
s = io.StringIO()
pstats.Stats(pr, stream=s).sort_stats("tottime").print_stats(5)
print(s.getvalue())
'''


def main() -> int:
    """Прогон: с правками 298, затем чистый код (stash/pop)."""
    for label, stash in (("ЯРУС 298", False), ("ЧИСТЫЙ", True)):
        if stash:
            subprocess.run(["git", "stash"], cwd=str(ROOT),
                          capture_output=True, text=True)
        result = subprocess.run([sys.executable, "-c", CODE], cwd="tools",
                                capture_output=True, text=True)
        print("=== {} ===".format(label))
        print(result.stdout or result.stderr)
        if stash:
            subprocess.run(["git", "stash", "pop"], cwd=str(ROOT),
                          capture_output=True, text=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
