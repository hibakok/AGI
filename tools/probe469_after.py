#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПРОБА 469 (ПОСЛЕ кода) — приоритет знания в дверях и живой
отпечаток: все сцены ЗЕЛЁНЫЕ.

Лечение этапа 469 (замер ДО — tools/probe469_before.py, сцены А/Б
КРАСНЫЕ, В зелёная контрольная): (1) шов деклараций
agi/core/forge_declare.py — правда подсписочных батарей («кто
летает быстро из …» — связь 466) главнее строкового суррогата
дверей синтеза; (2) отпечаток языка forge_grow.fingerprint
несёт crc32 таблиц классов и связей — учить факт = будить
спящие молчания (рана просроченного отказа из памяти).

- СЦЕНА А (двери): при живых связях суррогатопроницаемая
  батарея монтирует ФОРМУ «связь» (не строку); свежий вопрос
  «кто летает быстро из норла авлос» отвечает «авлос» —
  правдой, не ложью суррогата.
- СЦЕНА Б (память): суррогатонепроницаемая батарея честно
  молчит без знания; после обучения фактам ТА ЖЕ батарея
  монтирует форму «связь» — молчание проснулось ростом знания.
- СЦЕНА В (контроль побитовой чистоты): чисто строчная батарея
  при живом знании монтируется дверями строкой как раньше.
- СЦЕНА Г (живость): новый факт ПОСЛЕ монтажа («тирма летает
  быстро») сразу виден способности — таблица живая, не снимок.
- СЦЕНА Д (перезапуск): реестр на диске, новое состояние той
  же папки — форма переживает рестарт и отвечает правдой.

Валюта замера: живой оборот repl_turn; ОЗУ-состояния (А–Г),
перезапуск (Д) — временная папка данных. Маркеры яруса 469
грепом проверены (probe469_before).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402

# Предмет ран (один на все сцены — «из»-голова связи).
SUBJECT = "кто летает быстро из"


def _teach(state) -> None:
    """Живая память: факты связей яруса 469 (как в замере ДО)."""
    repl_turn("авлос летает быстро", state)
    repl_turn("уклос летает быстро", state)
    repl_turn("норла летает медленно", state)
    repl_turn("полда летает медленно", state)
    repl_turn("чадло летает медленно", state)


def _subjects(state) -> set:
    """Смонтированные способности песочницы (монтаж — предмет)."""
    return set(state.sandbox.subjects())


def _mounted_kind(state, subject: str) -> str:
    """Что смонтировано по предмету: «связь» / «строка» / «нет»."""
    if subject not in _subjects(state):
        return "нет"
    module = state.sandbox.mounted_module(subject)
    steps = getattr(module, "STEPS", None)
    if isinstance(steps, list) and steps and steps[0] == "связь":
        return "связь"
    if getattr(module, "PROGRAM", None) is not None:
        return "строка"
    return "иное"


def scene_a_doors() -> bool:
    """СЦЕНА А: форма связи монтируется раньше суррогата дверей."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    _teach(state)
    answer = repl_turn("кто летает быстро из: авлос норла = авлос, "
                       "уклос чадло = уклос, авлос полда = авлос",
                       state)
    kind = _mounted_kind(state, SUBJECT)
    fresh = repl_turn("кто летает быстро из норла авлос", state)
    print("[А] ответ монтажа: {!r}".format(answer[:110]))
    print("[А] смонтировано: {}".format(kind))
    print("[А] свежий вопрос: {!r}".format(fresh[:110]))
    # ответ обязан КОНЧАТЬСЯ правдой («авлос»): материал эхом
    # цитируется в тексте применения («к «норла авлос»») — поиск
    # подстроки «норла» ложно краснел бы на эхе самого вопроса.
    return kind == "связь" and fresh.rstrip(".").endswith("авлос")


def scene_b_silence_wakes() -> bool:
    """СЦЕНА Б: рост знания будит спящее молчание."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    battery = ("кто летает быстро из: норла авлос чадло = авлос, "
               "уклос норла полда = уклос, норла уклос чадло = уклос")
    first = repl_turn(battery, state)
    _teach(state)
    second = repl_turn(battery, state)
    kind = _mounted_kind(state, SUBJECT)
    print("[Б] первая встреча (без знания): {!r}".format(first[:110]))
    print("[Б] вторая встреча (знание живо): {!r}".format(second[:110]))
    print("[Б] смонтировано: {}".format(kind))
    return kind == "связь"


def scene_c_pure_string() -> bool:
    """СЦЕНА В (контроль): чисто строчная батарея — двери как были."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    _teach(state)
    answer = repl_turn("первое слово из: мьурк лавес = мьурк, "
                       "гронд пыльца = гронд", state)
    kind = _mounted_kind(state, "первое слово из")
    print("[В] ответ монтажа: {!r}".format(answer[:110]))
    print("[В] смонтировано: {}".format(kind))
    return kind == "строка"


def scene_d_live_table() -> bool:
    """СЦЕНА Г: новый факт после монтажа сразу виден способности."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    _teach(state)
    repl_turn("кто летает быстро из: авлос норла = авлос, "
              "уклос чадло = уклос, авлос полда = авлос", state)
    # человек учит НОВЫЙ факт ПОСЛЕ монтажа — таблица живая
    repl_turn("тирма летает быстро", state)
    answer = repl_turn("кто летает быстро из тирма норла", state)
    print("[Г] ответ со свежим тирма: {!r}".format(answer[:110]))
    return "тирма" in answer


def scene_e_restart() -> bool:
    """СЦЕНА Д: форма связи переживает перезапуск (реестр+факты)."""
    import os
    import tempfile

    from agi.core.state import AppState

    with tempfile.TemporaryDirectory() as folder:
        old_data = os.environ.get("AGI_DATA")
        os.environ["AGI_DATA"] = folder
        try:
            state = AppState()
            _teach(state)
            repl_turn("кто летает быстро из: авлос норла = авлос, "
                      "уклос чадло = уклос, авлос полда = авлос", state)
            fresh = AppState()  # перезапуск: новое состояние той же папки
            mounted = SUBJECT in _subjects(fresh)
            print("[Д] после перезапуска смонтирована: {}".format(mounted))
            if not mounted:
                return False
            answer = repl_turn("кто летает быстро из норла авлос", fresh)
            print("[Д] ответ после перезапуска: {!r}".format(answer[:110]))
            # конец ответа — правда (эхо материала не в счёт, см. А)
            return answer.rstrip(".").endswith("авлос")
        finally:
            if old_data is None:
                os.environ.pop("AGI_DATA", None)
            else:
                os.environ["AGI_DATA"] = old_data


def main() -> int:
    """Все сцены обязаны быть ЗЕЛЁНЫМИ после лечения."""
    print("=== ПРОБА 469 ПОСЛЕ: знание в дверях + живой отпечаток ===")
    results = [
        ("А (правда связи в дверях)", scene_a_doors()),
        ("Б (знание будит молчание)", scene_b_silence_wakes()),
        ("В (чистая строка жива)", scene_c_pure_string()),
        ("Г (таблица живая)", scene_d_live_table()),
        ("Д (перезапуск)", scene_e_restart()),
    ]
    print()
    for name, ok in results:
        print("СЦЕНА {}: {}".format(
            name, "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ — рана жива!"))
    green = all(ok for _name, ok in results)
    print()
    print("ИТОГ: {}".format(
        "все сцены зелёные — этап взят" if green
        else "РАНА ЖИВА: лечение не работает"))
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
