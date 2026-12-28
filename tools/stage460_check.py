#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 460 (многословная сторона вопроса выбора).

КОРНЕВАЯ ЛОГИКА ЭТАПА (фронт «петля мысли», шаг 3 планов части 12;
замер ДО кода — tools/probe460_before.py, сцены А/Г КРАСНЫЕ):
форма 459 требовала сторону Y в ОДНО слово — живая речь говорит
«гельм или старый пембик ест рыбу», и петля отвечала «Ответ:
старый» (усечённое имя стороны: проверка «старый пембик ест рыбу»
находила факт, но кредитовала сторону «старый»).

ЛЕЧЕНИЕ: граница стороны Y — ПО ЗНАНИЮ (сплиты хвоста слева
направо, первый подтверждённый выигрывает) + ГЕЙТ СУБЪЕКТА в
обоих путях чтения: субъект найденного знания обязан быть РОВНО
стороной (связи: parse_known.subject == сторона; факты: префикс
ключа до «это» == стороне). Однословная сторона — первый сплит:
поведение 459 побитово прежнее.

МАРКЕРЫ ОКНА — выдуманные герои (урок 453, грепом проверены):
кламза, ортанс, джубр.

Проверяется (окно этапа — ВКЛАД ЭТАПА по правилу 449):

1. НОВИЗНА: маркеры окна не в чужих проверках и не в коде.
2. СВЯЗЬ-ПУТЬ: многословная сторона подтверждается целиком
   («старый кламза» — имя в ответе целиком, без усечения).
3. ГЕЙТ СУБЪЕКТА (связи): усечённая сторона НЕ подтверждается —
   знание «старый кламза ест рыбу» не кредитует «старый».
4. ФАКТ-ПУТЬ: «это»-факт с многословной стороной («джубр
   альтаирский это звезда») — имя целиком.
5. ГЕЙТ СУБЪЕКТА (факты): факт «джубр альтаирский это звезда» не
   кредитует вопрос с однословной стороной «джубр».
6. КОНТРОЛЬ 459: однословные стороны — ответы дословно прежние
   (петля один/оба/ноль).
7. ЧЕСТНОСТЬ: многословная сторона без знания — молчание.
8. ЧИСТОТА ПАМЯТИ: вопрос выбора не пишет фантомов (связи/факты).
9. ДЕТЕРМИНИЗМ: два одинаковых состояния — дословно равный ответ.
10. ПОТОЛКИ: thinkloop.py ≤ 500 строк; скорость < 0.5 с.

Запускается:  python tools/selfcheck.py --stages 460
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Маркеры окна — выдуманные герои (урок 453; чистота — сцена 1).
MARKERS = ("кламза", "ортанс", "джубр")


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _unknown(reply: str) -> bool:
    lowered = reply.lower()
    return any(m in lowered for m in
               ("не знаю", "нечего", "догад", "научи", "подскажи"))


def check_markers_new() -> None:
    """Сцена 1: стена маркеров (правило 449)."""
    from tools import exam_facts

    hits = exam_facts.marker_leaks(MARKERS, skip=("stage460_check.py",))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))
    agi = exam_facts.agi_marker_leaks(MARKERS)
    expect("новизна: маркеры окна не в коде программы",
           not agi, "; ".join(agi))


def check_relation_path() -> None:
    """Сцена 2: связь-путь — многословная сторона целиком."""
    state = _state()
    repl_turn("гельм ест траву", state)
    repl_turn("старый кламза ест рыбу", state)
    repl_turn("фрува ест траву", state)
    started = time.monotonic()
    reply = repl_turn("гельм или старый кламза ест рыбу", state)
    spent = time.monotonic() - started
    print("    ответ: {!r} ({:.3f} с)".format(reply, spent))
    expect("связь: сторона целиком в ответе",
           "ответ: старый кламза" in reply.lower(), reply)
    expect("связь: скорость < 0.5 с", spent < 0.5,
           "{:.3f} с".format(spent))


def check_subject_gate_relations() -> None:
    """Сцена 3: гейт субъекта — усечённая сторона не подтверждается."""
    state = _state()
    repl_turn("гельм ест траву", state)
    repl_turn("старый кламза ест рыбу", state)
    repl_turn("фрува ест траву", state)
    # Вопрос с однословной стороной «кламза» при знании о «старый
    # кламза»: субъект знания — «старый кламза», усечённая сторона
    # НЕ подтверждена — петля молчит (запасной ответ).
    reply = repl_turn("гельм или кламза ест рыбу", state)
    print("    ответ: {!r}".format(reply))
    expect("гейт связей: усечённая сторона не кредитуется",
           _unknown(reply), reply)


def check_fact_path() -> None:
    """Сцена 4: факт-путь — многословная сторона «это»-фактом."""
    state = _state()
    repl_turn("зурла это камень", state)
    repl_turn("джубр альтаирский это звезда", state)
    reply = repl_turn("зурла или джубр альтаирский это звезда", state)
    print("    ответ: {!r}".format(reply))
    expect("факт: сторона целиком в ответе",
           "ответ: джубр альтаирский" in reply.lower(), reply)


def check_subject_gate_facts() -> None:
    """Сцена 5: гейт субъекта фактов — префикс до «это» == стороне."""
    state = _state()
    repl_turn("джубр альтаирский это звезда", state)
    # «джубр» — усечённая сторона: субъект факта «джубр
    # альтаирский», не «джубр» — подтверждения нет.
    reply = repl_turn("зурла или джубр это звезда", state)
    print("    ответ: {!r}".format(reply))
    expect("гейт фактов: усечённая сторона не кредитуется",
           _unknown(reply), reply)


def check_control_459() -> None:
    """Сцена 6: контроль 459 — однословные стороны дословно живы."""
    state = _state()
    repl_turn("гельм ест траву", state)
    repl_turn("фрува ест рыбу", state)
    one = repl_turn("гельм или фрува ест рыбу", state)
    print("    один: {!r}".format(one))
    expect("контроль 459: однословная сторона — прежний ответ",
           "ответ: фрува" in one.lower(), one)
    state2 = _state()
    repl_turn("гельм ест рыбу", state2)
    repl_turn("фрува ест рыбу", state2)
    both = repl_turn("гельм или фрува ест рыбу", state2)
    print("    оба: {!r}".format(both))
    expect("контроль 459: обе стороны — оба честно",
           "оба" in both.lower(), both)
    state3 = _state()
    none_reply = repl_turn("гельм или фрува ест рыбу", state3)
    expect("контроль 459: без знания — молчание",
           _unknown(none_reply), none_reply)


def check_honesty() -> None:
    """Сцена 7: многословная сторона без знания — молчание."""
    state = _state()
    repl_turn("гельм ест траву", state)
    reply = repl_turn("гельм или старый кламза ест рыбу", state)
    print("    ответ: {!r}".format(reply))
    expect("честность: без знания петля молчит", _unknown(reply), reply)


def check_memory_clean() -> None:
    """Сцена 8: вопрос выбора не пишет фантомов (связи и факты)."""
    state = _state()
    repl_turn("гельм ест траву", state)
    repl_turn("старый кламза ест рыбу", state)
    repl_turn("фрува ест траву", state)
    repl_turn("гельм или старый кламза ест рыбу", state)
    expect("память: фантом-связь не записана",
           state.memory.get_fact("гельм или старый кламза ест рыбу")
           is None, "фантом в памяти!")
    expect("память: фантом-гипотеза не записана",
           state.memory.get_fact("гельм ест рыбу") is None,
           "гипотеза записана!")


def check_determinism() -> None:
    """Сцена 9: два одинаковых состояния — дословно равный ответ."""
    first, second = _state(), _state()
    for state in (first, second):
        repl_turn("гельм ест траву", state)
        repl_turn("старый кламза ест рыбу", state)
        repl_turn("фрува ест траву", state)
    one = repl_turn("гельм или старый кламза ест рыбу", first)
    two = repl_turn("гельм или старый кламза ест рыбу", second)
    expect("детерминизм: повторы дословно равны", one == two,
           "{!r} != {!r}".format(one, two))


def check_ceilings() -> None:
    """Сцена 10: потолок строк thinkloop (гигиена 500)."""
    path = Path(__file__).resolve().parent.parent / "agi/core/thinkloop.py"
    lines = len(path.read_text(encoding="utf-8").splitlines())
    expect("потолок: agi/core/thinkloop.py ≤ 500 строк",
           lines <= 500, str(lines))


def run_all() -> None:
    """Окно этапа 460: все сцены одним прогоном."""
    check_markers_new()
    check_relation_path()
    check_subject_gate_relations()
    check_fact_path()
    check_subject_gate_facts()
    check_control_459()
    check_honesty()
    check_memory_clean()
    check_determinism()
    check_ceilings()
    print("Окно этапа 460: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
