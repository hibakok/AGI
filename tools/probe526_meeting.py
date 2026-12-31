# -*- coding: utf-8 -*-
"""Проба 526 — ЖИВАЯ ВСТРЕЧА с самошколой: уроки, сон, вопросы; доля ответов голосом модели (сессия 305).

Что меряет (полный профиль — настоящая Башня d128×4, ОЗУ/временная папка, без сети):
1. встреча: человеку принадлежат N фактов (живые обороты — Башня шагает их синхронно);
2. сон: фон учится T секунд (искатель без сети молчит; крючок сна зовёт самошколу — уроки и пробы);
3. допрос: те же вопросы задаются живым оборотом; ответ, чья причина содержит «как учитель» или
   «по предсказанию башни», — голос модели (политика допустила её).
Печатает строку самошколы, строку Башни и итог «голос модели: k из n». Мера главного фронта
«БАШНЯ — ВОДИТЕЛЬ» (доля голосов «как учитель» на живой встрече).
Запуск: python3 tools/probe526_meeting.py [--sleep 60] [--facts 3] (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["AGI_NONET"] = "1"
os.environ["AGI_PRACTICE"] = "0"
os.environ.setdefault("AGI_DATA", tempfile.mkdtemp(prefix="agi526_"))
os.environ.pop("AGI_STREAM_TINY", None)

from agi.core import streammind  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from checklib import repl_learn, repl_turn  # noqa: E402

FACTS = (("киты это звери", "что такое киты?"), ("вороны живут в парке", "где живут вороны?"),
         ("пчёлы делают мёд", "что делают пчёлы?"), ("мой кота зовут барсик", "как зовут моего кота?"))


def main() -> int:
    sleep = float(sys.argv[sys.argv.index("--sleep") + 1]) if "--sleep" in sys.argv else 60.0
    count = int(sys.argv[sys.argv.index("--facts") + 1]) if "--facts" in sys.argv else 3
    state = AppState()
    began = time.monotonic()
    for fact, _ in FACTS[:count]:
        repl_learn(fact, state)
    print("встреча: {} фактов за {:.1f} с; {}".format(count, time.monotonic() - began, state.stream._tower_line()))
    streammind.background_resume(state)
    began = time.monotonic()
    steps0, lessons0 = state.stream.background.steps, state.selfschool.lessons
    while time.monotonic() - began < sleep:
        time.sleep(1.0)
    streammind.background_pause(state)
    spent = time.monotonic() - began
    school = state.selfschool
    print("сон {:.0f} с: шагов сна {}, уроков самошколы {}, {}; {}".format(
        spent, state.stream.background.steps - steps0, school.lessons - lessons0, school.line(), state.stream._tower_line()))
    print("ошибка фона: {}".format(state.stream.background.error) if state.stream.background.error else "ошибки фона нет")
    voice = 0
    for fact, question in FACTS[:count]:
        reply = repl_turn(question, state)
        reason = state.last_reason or ""
        mine = "как учитель" in reason or "по предсказанию башни" in reason or "голос ученика" in reason
        voice += mine
        print("  {} -> {} [{}]".format(question, str(reply)[:90].replace("\n", " "), "МОДЕЛЬ" if mine else "учитель"))
    print("итог: голос модели {} из {}; доля руки «башня» в политике: {}".format(
        voice, count, state.streamtalk.arms.line() if hasattr(state.streamtalk.arms, "line") else state.streamtalk.arms.tries))
    streammind.farewell(state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
