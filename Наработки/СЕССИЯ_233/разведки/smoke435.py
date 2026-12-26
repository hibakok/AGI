# -*- coding: utf-8 -*-
"""Дымовой тест этапа 435 (вне репозитория): мета-поиск находит
правду шести шагов, невыразимую ночному бюджету."""
import sys
import time
sys.path.insert(0, "/home/z/my-project/repo_AGI")

from agi.core.state import AppState

SUBJECT = "сумма цифр чётного произведения"
PAIRS = [("2 4 3 6", "6"), ("1 4 5 8", "5"),
         ("9 8 3 6", "12"), ("7 3 8 2", "8")]

state = AppState()

# 1) прямой вызов мета-поиска
from agi.core import forge_meta

started = time.monotonic()
status, payload = forge_meta.find(SUBJECT, list(PAIRS))
seconds = time.monotonic() - started
print("meta.find ->", status, payload)
print("время: {:.2f} с".format(seconds))

# 2) через петлю кузницы с ночным бюджетом
from agi.core import forge, forge_night

state2 = AppState()
started = time.monotonic()
answer = forge.try_subject(SUBJECT, list(PAIRS), state2, "",
                           budget=forge_night.budget())
seconds = time.monotonic() - started
print("try_subject(night) ->",
      (answer[0][:120] if answer else None))
print("время: {:.2f} с".format(seconds))
print("смонтировано:", SUBJECT in state2.sandbox.subjects())

# 3) генерализация на свежих входах
if SUBJECT in state2.sandbox.subjects():
    module = state2.sandbox.mounted_module(SUBJECT)
    for given, expected in (("5 6 2 4", "6"), ("8 2 7 6", "12")):
        print("свежий вход {!r} -> {!r} (ждала {!r})".format(
            given, module.render(given), expected))
