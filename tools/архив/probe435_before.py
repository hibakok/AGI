# -*- coding: utf-8 -*-
"""Живая проба ДО кода этапа 435: молчание глубже ночного бюджета.

К чему относится: ступень R20 «Рекурсивное самоулучшение» (этаж 7),
фронт «генеральный синтез» (Наработки/ЗАДАЧА_генеральный_синтез.md,
шаг 5, остаток (б): мета-поиск недостающего примитива из молчаний,
переживших зоркую ночь).

КОРЕННАЯ РАНА (измеряется этой пробой ДО кода): ночная смена (этап
432) возвращает молчания глубоким поиском (глубина +1, луч ×16),
зоркий луч (этап 433) устранил слепоту ранга — но ПОТОЛОК ГЛУБИНЫ
остался стеной: правда ШЕСТЬЮ шагами существующих примитивов не
выразима ни живому потолку (глубина 4), ни ночному (глубина 5) —
и никто её не ищет: смена помечает «deep» и честно спит. Язык
содержит правду (все шесть шагов — его примитивы), поиск — нет:
предел БЮДЖЕТА, не языка. Молчание копится, способность не растёт.

Батарея пробы — правда ровно ШЕСТЬ шагов, каждый необходим
(проверка необходимости — сценой C вычитанием шага):

    числа -> больше 2 -> чётные -> произведение -> к_строке ->
    сумма_цифр

Сцены пробы (живой оборот repl_turn; файл-состояния):

- A: живое молчание — батарея шестишаговой правды учится живой
  репликой, кузница честно отказывает (живой потолок 4 < 6),
  молчание с материалом записано (память поиска жива);
- B: рана бюджета — ГЛУБОКИЙ поиск (ночной бюджет: глубина +1,
  луч ×16) тоже молчит: 6 > 5 — правда мертва для всех бюджетов,
  хотя каждый её шаг — примитив живого языка;
- C: правда выразима — рукописная цепочка шести шагов
  воспроизводит ВСЕ примеры батареи И свежие входы (генерализация
  жива), вычитание любого из четырёх средних шагов рвёт примеры
  (каждый шаг необходим — правда минимальна, короче её нет);
- D: арифметика раны — число шагов правды (6) больше ночного
  потолка (MAX_DEPTH + 1 = 5): не слепота, не шум — стена глубины.

Запускается:  python tools/probe435_before.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, flat, isolated_data_dir, repl_turn  # noqa: E402

# Батарея шестишаговой правды. «2» в первом входе делает нужным
# фильтр «больше 2» (без него: 2*4*6=48 -> 12, а не 6), «5» во
# втором — фильтр чётных (без него: 4*5*8=160 -> 7, а не 5),
# многозначность произведений (24/32/48) — пару к_строке +
# сумма_цифр (без них ответ — число, а не сумма его цифр).
SUBJECT = "сумма цифр чётного произведения"
TEACH = ("сумма цифр чётного произведения: 2 4 3 6 = 6, "
         "1 4 5 8 = 5, 9 8 3 6 = 12, 7 3 8 2 = 8")
FRESH_1 = "сумма цифр чётного произведения: 5 6 2 4"   # -> 6
FRESH_2 = "сумма цифр чётного произведения: 8 2 7 6"   # -> 12

# Рукописная правда шести шагов (сцена C): каждый шаг — примитив
# живого языка, композиция воспроизводит батарею и свежие входы.
TRUTH_STEPS = (("числа", ()), ("больше", (2,)), ("чётные", ()),
               ("произведение", ()), ("к_строке", ()),
               ("сумма_цифр", ()))

# Примеры батареи как пары (вход, ответ) — для выверки сценой C.
PAIRS = (("2 4 3 6", "6"), ("1 4 5 8", "5"),
         ("9 8 3 6", "12"), ("7 3 8 2", "8"))
FRESH_PAIRS = (("5 6 2 4", "6"), ("8 2 7 6", "12"))


def check_live_silence() -> None:
    """A: живое молчание — честный отказ, молчание записано."""
    folder = isolated_data_dir()
    try:
        state = _state()
        answer = repl_turn(TEACH, state)
        expect("435-A: живая батарея шестишаговой правды — "
               "кузница честно молчит ДО лечения",
               "НАШЛА" not in flat(answer), flat(answer)[:120])
        from agi.core import forge_grow, forge_memory

        memory = forge_memory.load(state.sandbox)
        silences = memory.silences()
        expect("435-A: молчание записано с материалом",
               any(one == SUBJECT for one, _ in silences),
               "молчания: {}".format([one for one, _ in silences]))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_budget_wound() -> None:
    """B: глубокий поиск (ночной бюджет) тоже молчит — стена глубины."""
    folder = isolated_data_dir()
    try:
        from agi.core import forge, forge_night

        state = _state()
        examples = list(PAIRS)
        answer = forge.try_subject(SUBJECT, examples, state, "",
                                   budget=forge_night.budget())
        expect("435-B: ночной бюджет (глубина +1, луч ×16) правду "
               "шести шагов не находит — 6 > 5",
               answer is None, "ответ: {}".format(flat(answer or "")[:80]))
    finally:
        os.environ.pop("AGI_DATA", None)
        import shutil

        shutil.rmtree(folder, ignore_errors=True)


def check_truth_expressible() -> None:
    """C: правда выразима — шесть шагов воспроизводят всё."""
    from agi.core.forge_lang import apply_steps, to_text

    for given, expected in PAIRS + FRESH_PAIRS:
        value = to_text(apply_steps(TRUTH_STEPS, given))
        expect("435-C: правда воспроизводит «{}» -> {}".format(
            given, expected), value == expected, "получила: {}".format(value))
    # Каждый из четырёх средних шагов необходим: вычитание рвёт
    # примеры (правда минимальна — короче её в языке нет).
    for cut in ("больше", "чётные", "к_строке", "сумма_цифр"):
        steps = tuple(one for one in TRUTH_STEPS if one[0] != cut)
        broken = any(to_text(apply_steps(steps, given)) != expected
                     for given, expected in PAIRS)
        expect("435-C: шаг «{}» необходим (вычитание рвёт батарею)"
               .format(cut), broken, "правда жива без шага")
    # Сама цепочка — шесть шагов: глубже ночного потолка.
    expect("435-C: правда — шесть шагов (ночной потолок 5)",
           len(TRUTH_STEPS) == 6, "шагов: {}".format(len(TRUTH_STEPS)))


def check_depth_arithmetics() -> None:
    """D: арифметика раны — потолки названы числами."""
    from agi.core import forge_night, forge_search

    night_depth = (forge_search.MAX_DEPTH
                   + forge_night.NIGHT_DEPTH_ADD)
    expect("435-D: ночной потолок {} < шагов правды 6".format(
        night_depth), night_depth == 5, "потолок: {}".format(night_depth))


def _state():
    """Файловое состояние на папке данных (перезапуск — новый вызов)."""
    from agi.core.state import AppState

    return AppState()


def run_all() -> None:
    """Все сцены пробы ДО кода (одним вызовом — замер раны)."""
    check_live_silence()
    check_budget_wound()
    check_truth_expressible()
    check_depth_arithmetics()


if __name__ == "__main__":
    run_all()
