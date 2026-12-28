# -*- coding: utf-8 -*-
# -*- coding: utf-8 -*-
"""ЭТАП 267 — ЖИВАЯ ПРОБА ДО КОДА: краткие формы своих слов.

Гипотеза (подтверждена): короткие корни (3 буквы после среза
окончания) не сводят формы СВОИХ слов — «кит»/«кита», «дом»/
«дома», «море»/«моря», «год»/«года» — порог MIN_STEM=4 держит
окончание на слове, и ни один канал (сводка, «что такое», уроки,
синонимы) не слышит вопрос формой. Все 8 проверок ДО правки —
FAIL (вывод пробы ниже). Запуск: python tools/probe267_before.py"""
import sys, os
sys.path.insert(0, '.')
os.environ['AGI_DATA'] = '/tmp/agi_probe267'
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
