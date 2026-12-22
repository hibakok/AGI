# -*- coding: utf-8 -*-
r"""Проверки этапа 383 — «ПЕРВЫЙ ПРИМЕР ОБЪЯСНЕНИЯ НЕ УМИРАЕТ
ГЛУХОТОЙ: ЧЕСТНЫЙ ОТЧЁТ О НЕДОБОРЕ МАТЕРИАЛА» (0.373.0).

Рана-сосед этапа 382, найдена той же живой разведкой сессии 196
(материал (а) Наработок): после лечения 382 (пример в свежей
памяти больше не умирает мнением) открылся случай, которого не
бывало — СВЕЖАЯ память + пример объяснения = тело НЕ отвечает
ничем (связи нет, тройки нет, склад тих), реплика умирает
запасным ответом и растит ЛОЖНУЮ слепую зону («чему научиться»
просит научить тому, что уже услышано и записано в склад).
Живая проба ДО кода — tools/probe383_before.py (сцены А–Г).

ЛЕЧЕНИЕ — кирпичик explainhear.hunger_note (одна точка текста:
«пример записан, рода мало» — тот же тон, что «мало пар»
синтеза synteach 328) + вызов из mind.think_with_source:
реплика-пример (голова спрятана) + тело осталось БЕЗ ОТВЕТА
(no_answer) — отчёт вместо запасного. Ворота: no_answer
(ответившую реплику называют дороги знания — отчёт не нужен),
склад не пуст (гейт материала). Зона НЕ растёт: материал
услышан (note_gap не зовётся — причина не запасная).

Проверки:

1. ПЕРВЫЙ ПРИМЕР В СВЕЖЕЙ ПАМЯТИ: запасного НЕТ, отчёт звучит
   («записал», «разных предметах»), зона НЕ растёт;
2. ПОВТОР ПРИМЕРА: тот же отчёт, дублей в складе нет, зона
   НЕ растёт (спрашивания не копятся);
3. КОНТРОЛЬ ПОРЯДКА: факты до примера — тело отвечает связью
   (прежний текст), отчёт НЕ звучит;
4. ПАЧКА ПРИ ЖИВЫХ ФАКТАХ: прежний мусорный «сводка про акула +
   не знаю зверь который…» (замер ДО правки) сменяется отчётом
   без потери учения (обе пары в складе);
5. НАСТОЯЩИЙ НЕДОБОР ЖИВ: реплика БЕЗ формы примера («где моя
   ложка») по-прежнему запасной + зона (гейт формы honest);
6. ТЕКСТ ОТЧЁТА: причина честная («объяснение: пример записан,
   материала мало»), уверенность «скорее уверен», склад
   называется числом;
7. РОД ЗАКРЫВАЕТ КРУГ: после отчёта второй пример + факты —
   программа собирается и отвечает новому предмету.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

EXAMPLE_WHALE = "объясни кит = зверь который дышит лёгкими"
EXAMPLE_SHARK = "объясни акула = рыба которая дышит жабрами"
FACTS = ("кит это зверь", "кит дышит лёгкими",
         "акула это рыба", "акула дышит жабрами",
         "дельфин это зверь", "дельфин дышит воздухом")
BATCH = ("объясни кит = зверь который дышит лёгкими, "
         "акула = рыба которая дышит жабрами")


def _zone_count(state) -> int:
    """Сколько слепых зон живёт в состоянии (гейт роста зоны)."""
    zones = getattr(state.gaps, "items", None)
    if zones is not None:
        try:
            return len(zones())
        except TypeError:
            return len(zones)
    return 0


def first_example_reports() -> None:
    """1: первый пример в свежей памяти — отчёт, не запасной."""
    state = AppState(ram=True)
    reply = repl_turn(EXAMPLE_WHALE, state)
    expect("383-отчёт: запасного нет — звучит отчёт о материале",
           "записал" in reply and "Мне пока нечего" not in reply,
           "ответ: {}".format(reply[:80]))
    expect("383-отчёт: зовёт пример о другом предмете",
           "разных предметах" in reply.lower()
           or "разных" in reply.lower(),
           "ответ: {}".format(reply[:80]))
    expect("383-отчёт: ложной зоны нет",
           _zone_count(state) == 0,
           "зон: {}".format(_zone_count(state)))


def repeat_keeps_calm() -> None:
    """2: повтор примера — тот же отчёт, без дублей и зоны."""
    state = AppState(ram=True)
    first = repl_turn(EXAMPLE_WHALE, state)
    second = repl_turn(EXAMPLE_WHALE, state)
    expect("383-повтор: отчёт прежний, не «скажите мне ответ»",
           "записал" in second and "уже спрашиваете" not in second,
           "ответ: {}".format(second[:80]))
    expect("383-повтор: склад без дублей",
           state.explain.count() == 1,
           "склад: {}".format(state.explain.count()))
    expect("383-повтор: зона не растёт",
           _zone_count(state) == 0,
           "зон: {}".format(_zone_count(state)))


def facts_first_stay_talkative() -> None:
    """3: факты до примера — тело отвечает, отчёта нет."""
    state = AppState(ram=True)
    for phrase in FACTS[:2]:
        repl_turn(phrase, state)
    reply = repl_turn(EXAMPLE_WHALE, state)
    expect("383-порядок: факты раньше — связь рождается (текст прежний)",
           "Услышал и запомнил" in reply,
           "ответ: {}".format(reply[:80]))
    expect("383-порядок: отчёта нет",
           "записал его" not in reply,
           "ответ: {}".format(reply[:80]))


def batch_with_facts_clean() -> None:
    """4: пачка при живых фактах — прежний мусор сменён отчётом."""
    state = AppState(ram=True)
    for phrase in FACTS[:4]:
        repl_turn(phrase, state)
    reply = repl_turn(BATCH, state)
    expect("383-пачка: прежнего мусора нет («не знаю зверь который»)",
           "не знаю" not in reply,
           "ответ: {}".format(reply[:100]))
    expect("383-пачка: обе пары в складе (учение не потеряно)",
           state.explain.count() == 2,
           "склад: {}".format(state.explain.count()))


def true_gap_stays_alive() -> None:
    """5: реплика без формы примера — прежний путь (запасной + зона)."""
    state = AppState(ram=True)
    reply = repl_turn("где моя ложка", state)
    expect("383-гейт: без формы примера — запасной ответ",
           "Мне пока нечего" in reply,
           "ответ: {}".format(reply[:70]))
    expect("383-гейт: настоящая зона растёт",
           _zone_count(state) >= 1,
           "зон: {}".format(_zone_count(state)))


def report_is_honest() -> None:
    """6: причина честная, уверенность названа, склад — числом."""
    from agi.core import mind

    state = AppState(ram=True)
    _reply, reason, confidence = mind.think_with_source(
        EXAMPLE_WHALE, state)
    expect("383-причина: род назван («объяснение: … материала мало»)",
           reason.startswith("объяснение: пример записан"),
           "причина: {}".format(reason[:80]))
    expect("383-уверенность: «скорее уверен»",
           confidence == "скорее уверен",
           "уверенность: {}".format(confidence))
    expect("383-склад: назван числом (1 пример)",
           "1 пример" in _reply and "2" not in _reply.split("складе")[-1][:2],
           "ответ: {}".format(_reply[:90]))


def kind_closes_the_circle() -> None:
    """7: после отчёта второй пример + факты — программа отвечает."""
    state = AppState(ram=True)
    repl_turn(EXAMPLE_WHALE, state)
    repl_turn(EXAMPLE_SHARK, state)
    for phrase in FACTS:
        repl_turn(phrase, state)
    ask = repl_turn("объясни дельфин", state)
    expect("383-круг: программа собралась и отвечает переносу",
           "объяснение собрано программой" in ask
           and "воздухом" in ask,
           "ответ: {}".format(ask[:90]))


def main() -> int:
    print("= Проверки этапа 383: отчёт о недоборе материала рода =")
    first_example_reports()
    repeat_keeps_calm()
    facts_first_stay_talkative()
    batch_with_facts_clean()
    true_gap_stays_alive()
    report_is_honest()
    kind_closes_the_circle()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 383 (машина ярусов зовёт без выхода)."""
    first_example_reports()
    repeat_keeps_calm()
    facts_first_stay_talkative()
    batch_with_facts_clean()
    true_gap_stays_alive()
    report_is_honest()
    kind_closes_the_circle()


if __name__ == "__main__":
    sys.exit(main())
