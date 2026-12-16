# -*- coding: utf-8 -*-
"""Проверки этапа 295 (0.286.0): ФОРМА БЕЗ ИСТОРИИ.

Столп «Поглощение без заминок» (уровень 10 «Глобальных планов»;
живая проба ДО кода — tools/probe295_before.py, заморожена той же
сессией; честный остаток № 2 ревизии 92 — «смысл порождения»):
маршрут просьбы tales («расскажи о X») слышал предмет ТОЛЬКО
с вопросной историей (живой ask-ключ этапа 286 рождается
ответами, называвшими предмет) — и «расскажи о осётре»
при выученном осётре (два факта, ни одного вопроса о нём)
падало в ветвь формы ОДНИМ фактом вместо карты знания.

Закрыто этапом 295:

- ИНДЕКС ВОПРОСНОЙ ФОРМЫ (НОВЫЙ agi/core/embedform.py):
  «слово просьбы -> вид ответа» (встречи считаются) — форма
  просьбы («расскажи») обобщается между предметами, ключ этапа
  287 остаётся предметным. Запись — ownmodel.done тем же шагом
  (слово просьбы хранит ownask._ask_lead, НОВЫЙ agi/core/
  ownask.py — семья вопроса модели себя, гигиена потолка);
- ЯРУС ФОРМЫ (routekind._form_word): ключ мёртв — форма решает;
  врата знания (НОВЫЙ agi/core/wordknown.py — known_word,
  живое знание слова: факт, связь, синоним, правило, урок,
  упоминание, формы слова) держат выдумку: незнаемое слово
  молчит прежним путём;
- ПРЕДМЕТНАЯ ИСТОРИЯ ГЛАВНЕЕ ФОРМЫ: ключ жив, но ведёт к чужому
  виду или вничью — форма молчит (точное главнее угаданного);
- ХРАНЕНИЕ: индекс fforms переживает перезапуск файлом embed.json
  (старый файл без поля читается пустым — эволюция формата).

Что проверяется:

1. ПРАВДА ПРОБЫ (сцена Г): «расскажи о осётре» при выученном
   осётре — карта знания (сводка), не один факт ветви формы.
2. ВРАТА ЗНАНИЯ: девственный «жираф» — прежний путь (маршрут
   молчит); слово с фактом — знается; падеж просьбы («осётре»
   при факте «осётр») врата честно пробует формами.
3. ФОРМА ПИШЕТСЯ: живая просьба tales пишет индекс; оборот
   сводки («что ты знаешь про X») форму tales НЕ пишет (слово
   просьбы нет); «скажи» — отдельный ключ формы.
4. ПРЕДМЕТНАЯ ИСТОРИЯ ГЛАВНЕЕ: ключ, ведущий к «факту», — форма
   не переспоривает (прямое знание о предмете сильнее общей
   формы просьбы).
5. ПОГЛОЩЕНИЕ ЖИВО: кривая сводки не тронута ([0,1,2,...]
   прежняя), контрольные ответы поглощаются как раньше.
6. ХРАНЕНИЕ: fforms переживает перезапуск (папка данных),
   старый файл без поля читается пустым индексом.
7. ПУСТАЯ КАРТА ЖИВА: перенос wordempty — тексты «не знаю»
   с профилями прежние (знания нет — «знания нет» в причине).

Запуск: python tools/stage295_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, repl_turn  # noqa: E402

MEETS = 8


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _absorbed():
    """Мурена выучена и поглощена; форма tales жива одной просьбой."""
    state = _fresh()
    repl_turn("мурена — это рыба", state)
    repl_turn("мурена живёт в реке", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про мурену", state)
    repl_turn("расскажи о мурене", state)
    return state


def _taught_sturgeon(state):
    """Осётр выучен фактами, но не опрошен ни разу."""
    repl_turn("осётр — это рыба", state)
    repl_turn("осётр живёт в реке", state)


def check_form_map() -> None:
    """Сцена Г пробы: карта осётра вместо одного факта формы."""
    state = _absorbed()
    _taught_sturgeon(state)
    reply = repl_turn("расскажи о осётре", state)
    expect("295-карта: «расскажи о осётре» — сводка-карта",
           reply.startswith("Всё, что я знаю про"),
           reply[:60])
    # Карта несёт ЗНАНИЕ осётра (это-факт «рыба»); «живёт в реке» —
    # связь-глагол, показываемая разделом связей ТОЧНОЙ формы слова
    # (до этапа — один факт ветви формы, карты не было вовсе).
    expect("295-карта: это-факт осётра в карте",
           "рыба" in reply, reply[:120])


def check_gates() -> None:
    """Врата знания: девственное слово молчит, формы честны."""
    from agi.core import routekind, wordknown

    state = _absorbed()
    _taught_sturgeon(state)
    # Девственный предмет: маршрут молчит — прежний путь
    word = routekind.routed_word("расскажи о жирафе", state)
    expect("295-врата: девственный жираф — молчание",
           word is None, str(word))
    # Слово с фактом знается (предложный падеж — формой)
    expect("295-врата: осётре знается (форма слова)",
           wordknown.known_word("осётре", state))
    # Слово без знания не знается
    expect("295-врата: жираф не знается",
           not wordknown.known_word("жираф", state))


def check_form_writes() -> None:
    """Форма пишется живыми просьбами tales — и только ими."""
    from agi.core import embedform

    state = _fresh()
    repl_turn("мурена — это рыба", state)
    repl_turn("мурена живёт в реке", state)
    # Оборот сводки — НЕ просьба tales: форма не пишется
    for _ in range(MEETS):
        repl_turn("что ты знаешь про мурену", state)
    expect("295-запись: оборот сводки форму tales не пишет",
           embedform.row_form(state.embed, "расскажи") == {},
           str(state.embed._fforms))
    # Живая просьба tales пишет форму
    repl_turn("расскажи о мурене", state)
    expect("295-запись: просьба tales пишет форму",
           embedform.row_form(state.embed, "расскажи") == {"сводка": 1},
           str(state.embed._fforms))
    # «скажи» — отдельный ключ формы (другое слово просьбы)
    state2 = _fresh()
    repl_turn("мурена — это рыба", state2)
    repl_turn("мурена живёт в реке", state2)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про мурену", state2)
    repl_turn("скажи о мурене", state2)
    expect("295-запись: «скажи» — свой ключ формы",
           "скажи" in state2.embed._fforms
           and "расскажи" not in state2.embed._fforms,
           str(state2.embed._fforms))


def check_history_wins() -> None:
    """Предметная история главнее формы: чужой вид — молчание."""
    from agi.core import routekind

    state = _absorbed()
    _taught_sturgeon(state)
    # Ключ осётра: корневое разрешение этапа 286 сводит «осётре»
    # к ЖИВОМУ слову «отв:осётр» (программа называла осётра
    # в ответах) — ключ живой валютой живого оборота.
    state.embed.own.asked("расскажи о осётре")
    marked = state.embed.own.ask_words()
    expect("295-иерархия: ключ осётра жив", bool(marked), str(marked))
    state.embed._qkinds[marked[-1]] = {"факт": 5}
    word = routekind.routed_word("расскажи о осётре", state)
    expect("295-иерархия: предметная история главнее формы",
           word is None, str(word))


def check_absorption_alive() -> None:
    """Кривая поглощения не тронута; контрольные ответы живы."""
    state = _absorbed()
    # Контроль: приветствие живо (первые встречи — ветвь, рост —
    # поглощением; ярус формы его не трогает: слово просьбы нет)
    marks = []
    for _ in range(4):
        reply = repl_turn("привет", state)
        marks.append("здравствуй" in reply.lower())
    expect("295-контроль: приветствие живо и после роста",
           all(marks), str(marks))
    # Кривая сводки: склад растёт встречами (мера не сломана).
    # _absorbed: 8 оборотов + просьба tales (тоже сводка) = 9 total.
    row = state.twin.rows().get("сводка") or {}
    expect("295-контроль: склад сводки жив",
           row.get("totals", 0) >= MEETS + 1,
           str(row))


def check_storage() -> None:
    """Индекс fforms переживает перезапуск файлом embed.json."""
    import os
    import tempfile

    saved = os.environ.get("AGI_DATA")
    folder = tempfile.mkdtemp(prefix="agi_stage295_")
    os.environ["AGI_DATA"] = folder
    try:
        from agi.core.state import AppState

        state = AppState()
        repl_turn("мурена — это рыба", state)
        repl_turn("мурена живёт в реке", state)
        for _ in range(MEETS):
            repl_turn("что ты знаешь про мурену", state)
        repl_turn("расскажи о мурене", state)
        from agi.core import embedform

        expect("295-файл: форма записана",
               embedform.row_form(state.embed, "расскажи") ==
               {"сводка": 1})
        state.embed.flush()
        state2 = AppState()
        expect("295-файл: форма переживает перезапуск",
               embedform.row_form(state2.embed, "расскажи") ==
               {"сводка": 1},
               str(embedform.row_form(state2.embed, "расскажи")))
        # Старый файл без поля fforms — пустой индекс (эволюция)
        import json

        path = os.path.join(folder, "embed.json")
        data = json.loads(open(path, encoding="utf-8").read())
        del data["fforms"]
        open(path, "w", encoding="utf-8").write(
            json.dumps(data, ensure_ascii=False, sort_keys=True))
        state3 = AppState()
        expect("295-файл: старый файл без поля — пустая форма",
               embedform.row_form(state3.embed, "расскажи") == {},
               str(state3.embed._fforms))
    finally:
        if saved is None:
            os.environ.pop("AGI_DATA", None)
        else:
            os.environ["AGI_DATA"] = saved
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_empty_map_alive() -> None:
    """Перенос wordempty: пустая карта прежними текстами."""
    state = _fresh()
    reply = repl_turn("что ты знаешь про жирафа", state)
    expect("295-перенос: пустая карта «не знаю» прежняя",
           "я пока ничего не знаю" in reply, reply[:80])
    reply2 = repl_turn("что ты знаешь про жирафа", state)
    expect("295-перенос: причина «знания нет» прежняя",
           "знания нет" in state.last_reason or
           "я пока ничего не знаю" in reply2,
           state.last_reason[:60])


def run_all() -> None:
    """Все проверки этапа 295 одним запуском."""
    check_form_map()
    check_gates()
    check_form_writes()
    check_history_wins()
    check_absorption_alive()
    check_storage()
    check_empty_map_alive()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    sys.exit(1 if FAIL else 0)
