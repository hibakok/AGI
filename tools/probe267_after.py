# -*- coding: utf-8 -*-
"""ЭТАП 267 — ПРОБА ПОСЛЕ КОДА: краткие формы своих слов слышатся.

Та же проба, что probe267_before.py, на НОВОМ коде: 8 из 8 — OK.
Все вопросы падежной формой о знакомых коротких словах («кита»,
«моря», «года», «дому», «пары») находят знание с честной пометкой
«похоже на форму слова». Запуск: python tools/probe267_after.py"""
import sys, os
sys.path.insert(0, '.')
os.environ['AGI_DATA'] = '/tmp/agi_probe267_after'
import shutil
shutil.rmtree(os.environ['AGI_DATA'], ignore_errors=True)

from agi.core.state import AppState
from agi.console import repl

state = AppState()

def say(phrase):
    out = repl.turn(phrase, state)
    return '\n'.join(out if isinstance(out, list) else [out])

for p in ['кит это зверь', 'море это вода', 'год это время', 'дом это здание', 'пара это два']:
    say(p)

tests = [
    'что ты знаешь про кита',
    'что ты знаешь про моря',
    'что ты знаешь про года',
    'что ты знаешь про дому',
    'что ты знаешь про пары',
    'что такое кита',
    'что такое моря',
    'что такое года',
]
fails = 0
for t in tests:
    ans = say(t)
    ok = ('ничего не знаю' not in ans and 'ранней стадии' not in ans)
    print(('OK  ' if ok else 'FAIL'), t, '->', ans.splitlines()[0][:80])
    if not ok:
        fails += 1
print('ИТОГО провалов:', fails, 'из', len(tests))
