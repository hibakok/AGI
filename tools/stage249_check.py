# -*- coding: utf-8 -*-
"""Проверки этапа 249: план задачи — декомпозиция многошаговой просьбы.

Что проверяем (живые сценарии — AppState, настоящие обороты реплики):

1. ГЛАВНЫЙ СЦЕНАРИЙ (живая проба ДО кода — tools/probe247_reality.py,
   блокатор 6 «нет планирования»): «сначала посчитай 2+2, потом
   умножь результат на 3» — ДО правки запасной отказ; теперь план
   из 2 шагов, «результат» подставлен цифрой прошлого шага (4),
   финал — 12.
2. СВЯЗЬ ШАГОВ: результат шага передаётся дальше («подели результат
   на 3»); без слова-ссылки шаги независимы.
3. ЧЕСТНОСТЬ: шаг без ответа назван безответным (не выдуман);
   ни один шаг не ответил — план молчит, фраза живёт обычным путём
   (запасной ответ, слепая зона);
4. ГРАНИЦЫ: одна просьба («сначала посчитай 2+2») — не план;
   «что было потом» — вопрос, не задача (план молчит);
5. РЕГРЕССИЯ: составной вопрос «сколько будет 2+2 и 3+3» и обычные
   реплики прежние — план не трогает чужие фразы.

Запуск: python tools/stage249_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def check_main_scenario() -> None:
    """Главный сценарий пробы: два шага, связь «результат»."""
    state = _fresh()
    reply, reason, confidence = repl_learn(
        "сначала посчитай 2+2, потом умножь результат на 3", state)
    text = flat(reply)
    expect("249: план отвечает (не запасной отказ)",
           "План из 2 шагов" in text, text[:80])
    expect("249: шаг 1 — вычисление первого шага",
           "1) «посчитай 2+2» — Я вычислил: 2 + 2 = 4." in text, text)
    expect("249: «результат» подставлен цифрой (связь шагов)",
           "2) «умножь 4 на 3» — Я вычислил: 4 × 3 = 12." in text, text)
    expect("249: причина называет план",
           reason == "план: 2 шага", reason)
    expect("249: уверенность плана — как худший шаг",
           confidence == "уверен", confidence)
    expect("249: задача закрыта (не слепая зона)",
           state.counters.value("без ответа") == 0,
           str(state.counters.value("без ответа")))


def check_chain() -> None:
    """Связь шагов другим знаком: деление результата."""
    state = _fresh()
    reply, reason, _ = repl_learn(
        "посчитай 2+2, затем подели результат на 3", state)
    text = flat(reply)
    expect("249: «затем» — тот же разделитель шагов",
           "План из 2 шагов" in text, text[:80])
    expect("249: деление результата прошлого шага",
           "«подели 4 на 3» — Я вычислил: 4 ÷ 3 = 1, остаток 1." in text,
           text)


def check_honesty() -> None:
    """Шаг без ответа честен; пустой план молчит."""
    state = _fresh()
    reply, reason, _ = repl_learn(
        "сначала посчитай 2+2, потом спой песню", state)
    text = flat(reply)
    expect("249: часть шагов без ответа — план честен",
           "выполнила 1 из 2" in text, text[:80])
    expect("249: безответный шаг назван, не выдуман",
           "«спой песню» — мне пока нечего ответить." in text, text)
    expect("249: причина честна про пустой шаг",
           reason == "план: 2 шага (1 шаг без ответа)", reason)
    state = _fresh()
    reply, reason, _ = repl_learn(
        "сначала спой песню, потом станцуй", state)
    expect("249: ни один шаг не ответил — план молчит",
           "План" not in flat(reply), flat(reply)[:80])
    expect("249: пустой план — запасной ответ (обычный путь)",
           reason == "ничего не подошло — запасной ответ", reason)
    expect("249: пустой план — слепая зона живёт",
           state.counters.value("без ответа") == 1,
           str(state.counters.value("без ответа")))


def check_bounds() -> None:
    """Границы плана: не задача — не план."""
    from agi.core import planthink

    expect("249: одна просьба — не план",
           planthink.steps("сначала посчитай 2+2") is None,
           str(planthink.steps("сначала посчитай 2+2")))
    expect("249: «что было потом» — вопрос, не задача",
           planthink.steps("что было потом") is None)
    expect("249: деление по словам порядка",
           planthink.steps("сначала A, потом B, затем C") ==
           ["a", "b", "c"],
           str(planthink.steps("сначала A, потом B, затем C")))
    state = _fresh()
    reply, reason, _ = repl_learn("что было потом", state)
    expect("249: вопрос с «потом» живёт обычным путём",
           reason == "ничего не подошло — запасной ответ", reason)


def check_regression() -> None:
    """Чужие фразы план не трогает."""
    state = _fresh()
    reply, reason, _ = repl_learn("сколько будет 2+2 и 3+3", state)
    expect("249: составной вопрос прежний",
           reason == "составной вопрос: 2 части", reason)
    reply, reason, _ = repl_learn("акула это рыба", state)
    expect("249: выслушивание прежнее",
           reason.startswith("из разговора:"), reason)
    reply, reason, _ = repl_learn("привет", state)
    expect("249: рефлекс прежний",
           reason == "врождённый рефлекс «приветствие»", reason)


def run_all() -> None:
    check_main_scenario()
    check_chain()
    check_honesty()
    check_bounds()
    check_regression()


if __name__ == "__main__":
    run_all()
