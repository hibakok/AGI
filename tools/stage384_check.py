# -*- coding: utf-8 -*-
r"""Проверки этапа 384 — «ОБЪЯСНЕНИЕ ВЫВОДОМ: ПЯТЫЙ ЗАПРОС РОДА
«ПРОГРАММЫ НАД ЗНАНИЕМ»» (0.374.0).

Фронт (1) планов части 11 — новые запросы рода. Живая проба ДО
кода — tools/probe384_before.py (сцены А–Г): все четыре запроса
рода читали ТОЛЬКО прямые факты, слот с ВЫВЕДЕННЫМ классом
(«млекопитающее» через «кит это зверь» + «зверь это
млекопитающее») не наполнял ни один запрос, fit умирал — род
был слеп к выводимому знанию.

ЛЕЧЕНИЕ — два кирпичика: (1) НОВЫЙ запрос explainquery.
derived_class («вывод»: класс класса предмета, две точки правды
triples.lookup подряд — детерминизм прямого класса; ярус
честности — вывод: ПОСЛЕ всех прямых фактов, ДО языка); (2) рана
той же пробы (сцена В): apply звал оправдание переноса с
ЗАПОЛНЕННЫМ скелетом — значения слотов проверялись как литералы
(докстринг transfer_ok обещал обратное), и производное значение
«вывода» — единственное не лежащее в прямых фактах — умирало;
код приведён к обещанию (прецедент этапа 365): проверяются
только ЛИТЕРАЛЫ.

Проверки:

1. ЗАПРОС ЖИВ: класс класса предмета выводится двумя точками
   правды; предмет без тройки — None (не выдумывать);
2. СЛОТ-ВЫВОД: примеры с РАЗНЫМИ выведенными классами — fit
   собирает программу, «объясни кит» отвечает выведенным
   («млекопитающее которое дышит лёгкими»);
3. ПЕРЕНОС: свежий предмет (дельфин) получает объяснение
   выведенным классом — фраза, никем не сказанная (композиция
   над знанием работает и на производном этаже);
4. СВЯЗКА ЛИТЕРАЛА-ВЫВОДА: общий выведенный литерал («животное»)
   связывается запросом «вывод» и звучит при переносе;
5. ГЕЙТ ЧЕСТНОСТИ: у класса спрашиваемого нет своей тройки —
   вывод None, программа молчит (роли отвечают прямым классом,
   лжи нет);
6. ГЕЙТ ЧЕСТНОСТИ-2: предмет вовсе без тройки — то же молчание;
7. ПОРЯДОК ПОДГОНКИ: слот прямых классов подгоняется ЗАПРОСОМ
   «класс» (прямое главнее выведенного), а не «вывод»;
8. ПРИМЕРЫ РЕШАЮТ ИСТИНУ: программа воспроизводит оба примера
   (гейт (а) жив на новом запросе);
9. ПРИЧИНА ЧЕСТНА: причина называет слот «вывод» по имени,
   уверенность «скорее уверен»;
10. КОНТРОЛЬ ПРЯМЫХ: примеры с прямыми классами собираются
    прежним запросом «класс» (побитово, сцена Б пробы).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

LADDER = ("кит это зверь", "зверь это млекопитающее",
          "акула это рыба", "рыба это существо",
          "кит дышит лёгкими", "акула дышит жабрами",
          "дельфин это зверь", "дельфин дышит воздухом")
DERIVED_EXAMPLES = ("объясни кит = млекопитающее которое дышит лёгкими",
                    "объясни акула = существо которое дышит жабрами")
DIRECT_EXAMPLES = ("объясни кит = зверь который дышит лёгкими",
                   "объясни акула = рыба которая дышит жабрами")
SAME_LADDER = ("кит это зверь", "зверь это животное",
               "акула это рыба", "рыба это животное",
               "кит дышит лёгкими", "акула дышит жабрами",
               "дельфин это зверь", "дельфин дышит воздухом")
SAME_DERIVED = ("объясни кит = животное которое дышит лёгкими",
                "объясни акула = животное которое дышит жабрами")


def _derived_state():
    """Состояние с двумя этажами троек и примерами-выводами."""
    state = AppState(ram=True)
    for phrase in LADDER:
        repl_turn(phrase, state)
    for example in DERIVED_EXAMPLES:
        repl_turn(example, state)
    return state


def query_is_alive() -> None:
    """1: запрос «вывод» жив — и честно пуст без материала."""
    from agi.core import explainquery

    state = AppState(ram=True)
    for phrase in LADDER:
        repl_turn(phrase, state)
    expect("384-запрос: класс класса выводится",
           explainquery.derived_class("кит", state) == "млекопитающее",
           "вывод кит: {}".format(explainquery.derived_class("кит", state)))
    expect("384-запрос: у класса нет тройки — None",
           explainquery.derived_class("щука", state) is None,
           "вывод щука (нет тройки): {}".format(
               explainquery.derived_class("щука", state)))
    expect("384-запрос: предмет без тройки — None",
           explainquery.derived_class("робот", state) is None,
           "вывод робот: {}".format(explainquery.derived_class("робот", state)))


def slot_derived_answers() -> None:
    """2: слот-вывод — программа собирается, отвечает выведенным."""
    state = _derived_state()
    ask = repl_turn("объясни кит", state)
    expect("384-слот: выведенный класс звучит",
           "млекопитающее которое дышит лёгкими" in ask,
           "ответ: {}".format(ask[:90]))


def transfer_to_fresh_subject() -> None:
    """3: перенос свежему предмету — фраза никем не сказанная."""
    state = _derived_state()
    ask = repl_turn("объясни дельфин", state)
    expect("384-перенос: выведенный класс свежего предмета",
           "млекопитающее" in ask and "воздухом" in ask,
           "ответ: {}".format(ask[:90]))
    expect("384-перенос: род отвечает программой",
           "объяснение собрано программой" in ask,
           "ответ: {}".format(ask[:90]))


def literal_derivation_binds() -> None:
    """4: общий выведенный литерал связывается и звучит."""
    state = AppState(ram=True)
    for phrase in SAME_LADDER:
        repl_turn(phrase, state)
    for example in SAME_DERIVED:
        repl_turn(example, state)
    ask = repl_turn("объясни дельфин", state)
    expect("384-связка: литерал-вывод звучит при переносе",
           "животное" in ask and "воздухом" in ask,
           "ответ: {}".format(ask[:90]))


def honesty_gate_silent() -> None:
    """5: у класса спрашиваемого нет тройки — программа молчит."""
    state = _derived_state()
    # краб: прямой класс есть («рак»), второго этажа НЕТ — вывод
    # невозможен, программа обязана молчать, ложь запрещена.
    repl_turn("краб это рак", state)
    repl_turn("краб дышит жабрами", state)
    ask = repl_turn("объясни краб", state)
    expect("384-гейт: без второго этажа род молчит",
           "объяснение собрано программой" not in ask,
           "ответ: {}".format(ask[:90]))
    expect("384-гейт: лжи нет — выведенное слово не звучит",
           "существо" not in ask and "млекопитающее" not in ask,
           "ответ: {}".format(ask[:90]))


def honesty_gate_no_subject() -> None:
    """6: предмет вовсе без тройки — то же молчание."""
    state = _derived_state()
    ask = repl_turn("объясни робот", state)
    expect("384-гейт: предмет без знания — род молчит",
           "объяснение собрано программой" not in ask,
           "ответ: {}".format(ask[:90]))


def direct_preferred_over_derived() -> None:
    """7: слот прямых классов — запрос «класс», не «вывод»."""
    from agi.core import mind

    state = AppState(ram=True)
    for phrase in LADDER:
        repl_turn(phrase, state)
    for example in DIRECT_EXAMPLES:
        repl_turn(example, state)
    _reply, reason, _confidence = mind.think_with_source(
        "объясни кит", state)
    expect("384-порядок: прямой класс главнее выведенного",
           "слоты: класс" in reason and "вывод" not in reason,
           "причина: {}".format(reason[:90]))


def examples_decide_truth() -> None:
    """8: программа воспроизводит оба примера (гейт (а))."""
    from agi.core import explainmake

    state = _derived_state()
    program = explainmake.fit(list(state.explain.items()), state)
    expect("384-гейт(а): программа собрана", program is not None,
           "fit: {}".format(program))
    if program is None:
        return
    ok = explainmake.reproduce(program, list(state.explain.items()), state)
    expect("384-гейт(а): примеры воспроизводятся дословно", ok,
           "reproduce: {}".format(ok))


def reason_is_honest() -> None:
    """9: причина называет слот «вывод», уверенность честная."""
    from agi.core import mind

    state = _derived_state()
    _reply, reason, confidence = mind.think_with_source(
        "объясни кит", state)
    expect("384-причина: слот «вывод» назван по имени",
           "слоты: вывод" in reason,
           "причина: {}".format(reason[:90]))
    expect("384-причина: связь с глаголом названа",
           "связь-объект/дышит" in reason,
           "причина: {}".format(reason[:90]))
    expect("384-уверенность: «скорее уверен»",
           confidence == "скорее уверен",
           "уверенность: {}".format(confidence))


def direct_examples_still_fit() -> None:
    """10: контроль пробы — прямые классы прежним запросом."""
    state = AppState(ram=True)
    for phrase in LADDER:
        repl_turn(phrase, state)
    for example in DIRECT_EXAMPLES:
        repl_turn(example, state)
    ask = repl_turn("объясни кит", state)
    expect("384-контроль: прямые классы живут (сцена Б пробы)",
           "зверь который дышит лёгкими" in ask
           and "объяснение собрано программой" in ask,
           "ответ: {}".format(ask[:90]))


def main() -> int:
    print("= Проверки этапа 384: запрос «вывод» у рода =")
    query_is_alive()
    slot_derived_answers()
    transfer_to_fresh_subject()
    literal_derivation_binds()
    honesty_gate_silent()
    honesty_gate_no_subject()
    direct_preferred_over_derived()
    examples_decide_truth()
    reason_is_honest()
    direct_examples_still_fit()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 384 (машина ярусов зовёт без выхода)."""
    query_is_alive()
    slot_derived_answers()
    transfer_to_fresh_subject()
    literal_derivation_binds()
    honesty_gate_silent()
    honesty_gate_no_subject()
    direct_preferred_over_derived()
    examples_decide_truth()
    reason_is_honest()
    direct_examples_still_fit()


if __name__ == "__main__":
    sys.exit(main())
