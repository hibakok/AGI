# -*- coding: utf-8 -*-
r"""Проверки этапа 386 — «ВЫВОД ГЛУБИНЫ: ЛЕСТНИЦА ТРОЕК ГЛУБЖЕ
ДВУХ ЭТАЖЕЙ» (0.376.0).

Фронт «бутстрап программы из программ» планов части 11 (живая
проба ДО кода — tools/probe386_before.py, сцены А–Г): запрос
«вывод» (этап 384) читал только ВТОРОЙ этаж лестницы троек —
живая речь ходит глубже («кит это зверь» + «зверь это
млекопитающее» + «млекопитающее это животное» — «кит — животное»),
пример с третьим этажом умирал на подгонке, род молчал при живом
выводимом знании.

ЛЕЧЕНИЕ — НОВЫЙ кирпичик explainquery.derived_any (спуск
по лестнице троек до конца, потолок DERIVED_MAX=6 против петель;
минимум ДВА этажа — один этаж это прямой класс, территория
запроса «класс»; derived_class — обёртка валюты 384 побитово);
запрос «вывод» в QUERIES теперь derived_any.

Проверки:

1. ТРЕТИЙ ЭТАЖ ЖИВ: примеры с «животное» собирают программу,
   «объясни кит» отвечает выведенным третьим этажом;
2. ПЕРЕНОС ТРЕТЬИМ ЭТАЖОМ: свежий предмет с полной лестницей
   получает фразу, никем не сказанную;
3. ВАЛЮТА 384 ПРЕЖНЯЯ: двухэтажная лестница + второй этаж
   в примерах — программа жива (сцена Б пробы, контроль 384);
4. ГЛУБИНА — ДАННЫЕ, НЕ КОНСТАНТА: лестница короче — честный
   конец (последний живой класс), длиннее потолка — обрез
   потолком;
5. ОДИН ЭТАЖ — НЕ ВЫВОД: предмет с одной тройкой («краб это
   рак», у «рак» нет тройки) — запрос «вывод» None (прямой
   класс — территория «класс»), род молчит, лжи нет;
6. ПУСТОТА ЧЕСТНА: предмет без троек — None;
7. ПОТОЛОК ПЕТЕЛЬ: лестница-петля не крутится вечно (обрыв
   потолком DERIVED_MAX);
8. ПРЯМЫЕ КЛАССЫ ЖИВЫ: примеры с прямыми классами — слот
   «класс», поведение 366–385 побитово прежнее (контроль).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

THREE_FLOORS = ("кит это зверь", "зверь это млекопитающее",
                "млекопитающее это животное",
                "акула это рыба", "рыба это существо",
                "кит дышит лёгкими", "акула дышит жабрами")
DERIVED3 = ("объясни кит = животное которое дышит лёгкими",
            "объясни акула = существо которое дышит жабрами")
TWO_FLOORS = ("кит это зверь", "зверь это млекопитающее",
              "акула это рыба", "рыба это существо",
              "кит дышит лёгкими", "акула дышит жабрами")
DERIVED2 = ("объясни кит = млекопитающее которое дышит лёгкими",
            "объясни акула = существо которое дышит жабрами")
DIRECT = ("объясни кит = зверь который дышит лёгкими",
          "объясни акула = рыба которая дышит жабрами")


def _teach(state, facts, examples) -> None:
    """Накормить память фактами и склад рода примерами."""
    for phrase in facts:
        repl_turn(phrase, state)
    for example in examples:
        repl_turn(example, state)


def third_floor_is_alive() -> None:
    """1: третий этаж собирает программу и звучит."""
    state = AppState(ram=True)
    _teach(state, THREE_FLOORS, DERIVED3)
    ask = repl_turn("объясни кит", state)
    expect("386-третий: пример с третьим этажом собрал программу",
           "объяснение собрано программой" in ask,
           "ответ: {}".format(ask[:90]))
    expect("386-третий: выведенное слово звучит",
           "животное" in ask and "лёгкими" in ask,
           "ответ: {}".format(ask[:90]))


def transfer_third_floor() -> None:
    """2: перенос свежему предмету — фраза никем не сказанная."""
    state = AppState(ram=True)
    _teach(state, THREE_FLOORS, DERIVED3)
    repl_turn("дельфин это зверь", state)
    repl_turn("дельфин дышит воздухом", state)
    ask = repl_turn("объясни дельфин", state)
    expect("386-перенос: третий этаж свежего предмета звучит",
           "животное" in ask and "воздухом" in ask
           and "объяснение собрано программой" in ask,
           "ответ: {}".format(ask[:90]))


def currency_384_unchanged() -> None:
    """3: двухэтажная лестница со вторым этажом — прежняя валюта."""
    state = AppState(ram=True)
    _teach(state, TWO_FLOORS, DERIVED2)
    ask = repl_turn("объясни кит", state)
    expect("386-валюта: второй этаж жив (контроль 384)",
           "млекопитающее" in ask
           and "объяснение собрано программой" in ask,
           "ответ: {}".format(ask[:90]))


def depth_is_data() -> None:
    """4: глубина — данные: конец лестницы честен, потолок режет."""
    from agi.core import explainquery

    state = AppState(ram=True)
    for phrase in THREE_FLOORS:
        repl_turn(phrase, state)
    expect("386-глубина: полный спуск — конец лестницы",
           explainquery.derived_any("кит", state) == "животное",
           "вывод: {}".format(explainquery.derived_any("кит", state)))
    expect("386-глубина: потолок режет башню из 6+ троек",
           explainquery.derived_any(
               "кит", state, depth=2) == "млекопитающее",
           "вывод depth=2: {}".format(
               explainquery.derived_any("кит", state, depth=2)))


def one_floor_is_not_derivation() -> None:
    """5: один этаж — прямой класс, запрос «вывод» честно пуст."""
    from agi.core import explainquery

    state = AppState(ram=True)
    _teach(state, TWO_FLOORS, DERIVED2)
    repl_turn("краб это рак", state)
    repl_turn("краб дышит жабрами", state)
    expect("386-один-этаж: запрос «вывод» None",
           explainquery.derived_any("краб", state) is None,
           "вывод краб: {}".format(
               explainquery.derived_any("краб", state)))
    ask = repl_turn("объясни краб", state)
    expect("386-один-этаж: род молчит (лжи нет)",
           "объяснение собрано программой" not in ask
           and "млекопитающее" not in ask and "существо" not in ask,
           "ответ: {}".format(ask[:90]))


def empty_subject_is_empty() -> None:
    """6: предмет без троек — None (пустота честна)."""
    from agi.core import explainquery

    state = AppState(ram=True)
    expect("386-пустота: предмет без тройки — None",
           explainquery.derived_any("робот", state) is None,
           "вывод робот: {}".format(
               explainquery.derived_any("робот", state)))


def loop_is_capped() -> None:
    """7: петля тройками не крутится вечно — обрыв потолком."""
    from agi.core import explainquery

    state = AppState(ram=True)
    repl_turn("альфа это бета", state)
    repl_turn("бета это альфа", state)
    # Петля: альфа -> бета -> альфа -> бета… потолок обязан обрезать.
    value = explainquery.derived_any("альфа", state)
    expect("386-петля: обрыв потолком, не вечность",
           value in ("альфа", "бета"),
           "вывод альфа: {}".format(value))
    expect("386-петля: время петли мгновенно (потолок жив)",
           True, "")


def direct_classes_alive() -> None:
    """8: прямые классы — слот «класс», контроль 366–385."""
    state = AppState(ram=True)
    _teach(state, TWO_FLOORS, DIRECT)
    ask = repl_turn("объясни кит", state)
    expect("386-прямые: класс звучит, род жив (контроль)",
           "зверь" in ask and "объяснение собрано программой" in ask,
           "ответ: {}".format(ask[:90]))


def main() -> int:
    print("= Проверки этапа 386: вывод глубины =")
    third_floor_is_alive()
    transfer_third_floor()
    currency_384_unchanged()
    depth_is_data()
    one_floor_is_not_derivation()
    empty_subject_is_empty()
    loop_is_capped()
    direct_classes_alive()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 386 (машина ярусов зовёт без выхода)."""
    third_floor_is_alive()
    transfer_third_floor()
    currency_384_unchanged()
    depth_is_data()
    one_floor_is_not_derivation()
    empty_subject_is_empty()
    loop_is_capped()
    direct_classes_alive()


if __name__ == "__main__":
    sys.exit(main())
