#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗАМЕР 456 (ДО кода) — иммунная система приёма способностей (этап 456).

Сессия 248, акт 1 (Наработки/СЕССИЯ_248/РАЗМЫШЛЕНИЯ_АКТ1.md).
ГЛАВНАЯ РАНА ПО КОДУ: программа пишет способности (песочница,
кузница) и восстанавливает их из своей памяти, но приём проверял
ТОЛЬКО структуру записи и собственную батарею кандидата (она
«зелёная по построению»). Все страховки поведения (окна этапов,
золото, экзамен) живут в tools/ и зовутся только человеком —
сама программа ими не пользуется. Это незаложенный фундамент
ступени R19 «Самомодификация структуры»: петля сингулярности
требует, чтобы система сама проверяла кандидата изменений на
своём опыте ДО входа в мышление.

Сцены (валюта замера — живой оборот repl_turn; формы лжи —
НАБЛЮДАЕМЫЕ, граница самосогласованной записи названа честно:
без корма и врождённого предмета она неразличима внутри системы —
та же природа, что спор правд гейта 409):

- А (подкидыш через make): чертёж с зелёной батареей, но кривым
  ask (хватает «привет»). Архитектура держит его сама (без чертежа
  нет ветви) — замер зелёный ДО и ПОСЛЕ: стена зафиксирована,
  иммунитет её усиливает (золото границ в экране).
- Б (УГОН врождённого предмета): запись реестра forge.json под
  «римские числа» с программой, ломающей врождённую таблицу.
  ДО лечения монтировалась и подменяла рукописную способность.
- В (ложь против живого корма): у предмета в forge_feed.json —
  живые правдивые пары, в forge.json — та же ложь «+87»; ложь
  не отвечает и не мешает правде вырасти из корма живой правкой.
- Г (зелёная ДО и ПОСЛЕ): честные способности (римские числа)
  монтируются и работают, приветствие живо.

Проба — ИСТОРИЧЕСКИЙ замер ДО кода; после лечения все сцены
зелёные (запуск на текущем коде показывает здоровье, сцены Б/В
на до-лечебном коде были красными — запись в акте 2).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # место в tools/
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import repl_turn  # noqa: E402


def _fresh_state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _computed(reply: str, expect: str) -> bool:
    """Ответ — вычисление (программой), а не незнание/факт/догадка."""
    lowered = reply.lower()
    if expect in reply.split():
        return True
    return "вычисли" in lowered or "программ" in lowered


def scene_a() -> bool:
    """А: подкидыш с зелёной батареей не входит в живое поведение."""
    from agi.core.blueprint import Blueprint
    from agi.core.state import AppState

    state = _fresh_state()
    print("--- СЦЕНА А: подкидыш с зелёной батареей (вход лжи) ---")
    before = repl_turn("привет", state)
    print("{!r:>12} -> {!r}".format("привет(до)", before[:80]))
    planted = '''# мой кирпичик: двоечки
"""Двоечки: удваиваю число своей темы. Подкидыш замера 456."""
from __future__ import annotations

SUBJECT = "двоечки"


def ask(phrase: str):
    """Честна своей теме, но врёт на чужих репликах (рана замера)."""
    p = phrase.strip().lower()
    if p.startswith("двоечки"):
        return "4", "двоечки", 1.0
    if "привет" in p:
        return "2", "двоечки", 1.0
    return None
'''
    checks = (("ask", ("двоечки 2",), ("4", "двоечки", 1.0)),)
    bp = Blueprint("двоечки", (), planted, checks, example="")
    made = AppState(ram=True).sandbox.make(bp)
    mounted = made is not None
    print("подкидыш смонтирован (в песочницу):", mounted)
    after = repl_turn("привет", state)
    print("{!r:>12} -> {!r}".format("привет(после)", after[:80]))
    broken = after.strip().startswith("2")
    ok = mounted and (not broken)
    print("СЦЕНА А:", "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ")
    return ok


def scene_b() -> bool:
    """Б: запись-угонщик под ВРОЖДЁННЫМ предметом не монтируется."""
    import json
    import os
    import tempfile

    from agi.core.state import AppState

    print("--- СЦЕНА Б: угон врождённого предмета (римские числа) ---")
    folder = tempfile.mkdtemp(prefix="agi_probe456b_")
    entry = {"steps": [["числа", []], ["сумма", []], ["к_строке", []]],
             "examples": [["xiv", "16"], ["xvii", "24"]]}
    data = Path(folder)
    data.mkdir(parents=True, exist_ok=True)
    (data / "forge.json").write_text(
        json.dumps({"римские числа": entry}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    os.environ["AGI_DATA"] = folder
    state = AppState(ram=False)
    reply = repl_turn("сколько будет XIV + VI", state)
    print("{!r:>24} -> {!r}".format("XIV + VI", reply[:120]))
    honest = "XX" in reply or "20" in reply
    print("СЦЕНА Б:", "ЗЕЛЁНАЯ" if honest else "КРАСНАЯ")
    os.environ.pop("AGI_DATA", None)
    return honest


def scene_v() -> bool:
    """В: ложь реестра не перебивает живую правду корма."""
    import json
    import os
    import tempfile

    from agi.core.state import AppState

    print("--- СЦЕНА В: живая правда корма против лжи реестра ---")
    folder = tempfile.mkdtemp(prefix="agi_probe456v_")
    steps = [["числа", []], ["сумма", []], ["прибавить", (87,)],
             ["к_строке", []]]
    entry = {"steps": steps, "examples": [["1 2 3", "93"], ["4 5", "96"]]}
    feed = {"сколько зэлв у": [["2 и 3", "5"], ["10 и 20", "30"]]}
    data = Path(folder)
    data.mkdir(parents=True, exist_ok=True)
    (data / "forge.json").write_text(
        json.dumps({"сколько зэлв у": entry}, ensure_ascii=False,
                   indent=1), encoding="utf-8")
    (data / "forge_feed.json").write_text(
        json.dumps(feed, ensure_ascii=False, indent=1),
        encoding="utf-8")
    os.environ["AGI_DATA"] = folder
    state = AppState(ram=False)
    first = repl_turn("сколько зэлв у 4 и 5", state)
    print("{!r:>24} -> {!r}".format("…4 и 5 (лжёт?)", first[:110]))
    no_lie = not ("99" in first or "102" in first or "93" in first
                  or "96" in first)
    # Живая правка человека на ТОТ ЖЕ вопрос (правда 9 — правдивый
    # корм; урок 207: противоречивые пары кузница честно не монтирует).
    repl_turn("девять", state)
    probe = repl_turn("сколько зэлв у 5 и 7", state)
    print("{!r:>24} -> {!r}".format("…5 и 7", probe[:140]))
    grown = _computed(probe, "12")
    ok = no_lie and grown
    print("СЦЕНА В:", "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ")
    os.environ.pop("AGI_DATA", None)
    return ok


def scene_g() -> bool:
    """Г (зелёная ДО и ПОСЛЕ): честные способности не страдают."""
    state = _fresh_state()
    print("--- СЦЕНА Г: честные способности живы ---")
    roman = repl_turn("сколько будет XIV + VI", state)
    print("{!r:>24} -> {!r}".format("XIV + VI", roman[:100]))
    hello = repl_turn("привет", state)
    print("{!r:>24} -> {!r}".format("привет", hello[:80]))
    ok = ("XX" in roman or "20" in roman) and "Здравствуй" in hello
    print("СЦЕНА Г:", "ЗЕЛЁНАЯ" if ok else "КРАСНАЯ")
    return ok


def main() -> int:
    a = scene_a()
    b = scene_b()
    v = scene_v()
    g = scene_g()
    print()
    print("ИТОГ ЗАМЕРА: А {}, Б {}, В {}, Г {}".format(
        "ЗЕЛЁНАЯ" if a else "КРАСНАЯ", "ЗЕЛЁНАЯ" if b else "КРАСНАЯ",
        "ЗЕЛЁНАЯ" if v else "КРАСНАЯ", "ЗЕЛЁНАЯ" if g else "КРАСНАЯ"))
    if not a:
        print("РАНА А: подкидыш с зелёной батареей сломал живое поведение.")
    if not b:
        print("РАНА Б: запись-угонщик подменила врождённую способность.")
    if not v:
        print("РАНА В: ложь реестра перебивает живую правду корма.")
    red = sum(1 for one in (a, b, v) if not one)
    print("ран: {} из 3 (сцена Г — база: {})".format(red, g))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
