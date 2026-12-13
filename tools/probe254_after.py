# -*- coding: utf-8 -*-
"""Живая проба ПОСЛЕ кода: РОУТЕР МЫШЛЕНИЯ ЗАКРЫЛ РАЗРЫВ (этап 254).

Дополнение к пробе ДО (tools/probe254_before.py — та же сцена,
те же фразы): разрыв «методстат и исходы копятся, порядок ветвей
не читает ни один» закрыт этапом 254 — НОВЫЙ кирпичик agi/core/
router.py (порядок ветвей — функция от склада опыта; skillreg.
answer перебирает ветви в порядке роутера).

Что видит та же сцена ПОСЛЕ правки:

1. УВЕРЕННОСТЬ ВЕТВИ ВЛИЯЕТ НА ПОРЯДОК: вычисления, отвечавшие
   уверенно, поднимаются в своём сегменте вверх — методстат читает
   роутер;
2. ОСТЫВШЕЕ СЕМЕЙСТВО ОПУСКАЕТСЯ: поправки (мнение отвергали)
   опускают ветвь вниз своего сегмента — доказанный откат;
3. ЯРУСЫ НЕ ПРОДАЮТСЯ: ветвь угаданного яруса не встаёт выше
   ветвей знания при любой статистике (сегментные стены);
4. СВЕЖАЯ ПАМЯТЬ — ПОРЯДОК ВРОЖДЁННЫЙ: первый оборот роутер
   нейтрален (ответы не меняются).

Проба — измерение, не экзамен: выходной код всегда 0.
Запуск: python tools/probe254_after.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.console import repl  # noqa: E402
from agi.core.state import AppState  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ (пробы не трогают файлы)."""
    return AppState(ram=True)


def main() -> int:
    from agi.core import router, skillreg

    state = _fresh()
    print("=== 1. СВЕЖАЯ ПАМЯТЬ: ПОРЯДОК ВРОЖДЁННЫЙ ===")
    print("порядок равен реестру: {}".format(
        router.order(state) == skillreg.names()))
    print("мера молчит: {}".format(router.moved(state) == []))

    print()
    print("=== 2. ОПЫТ ДВИГАЕТ ПОРЯДОК (та же сцена, что в пробе ДО) ===")
    # Та же сцена, что в пробе ДО: факты и знакомые слова...
    for phrase in [
        "море это большое соленая вода",
        "река это большая пресная вода",
        "щука плавает в реке",
        "мы ели уху из щуки на море",
    ]:
        repl.turn(phrase, state)
    # ...плюс уверенные ответы вычислений (вид «вычислено»):
    for q in ["сколько будет 2+2", "сколько будет 3+3",
              "сколько будет 4+4", "сколько будет 5+5"]:
        repl.turn(q, state)
    order_now = router.order(state)
    innate = skillreg.names()
    changed = router.moved(state)
    print("методстат читает роутер: {}".format(bool(changed)))
    print("передвинутые ветви: {}".format(changed))
    print("«вычисление» поднялось в сегменте: {}".format(
        order_now.index("вычисление") < innate.index("вычисление")))
    print("статус: {}".format(router.status_line(state)))

    print()
    print("=== 3. ОСТЫВШЕЕ СЕМЕЙСТВО ОПУСКАЕТСЯ ===")
    # Мнения звучали (семейство «мнение») — их правили систематически:
    for p in ["кофе вкусный", "чай вкусный", "чай горячий",
              "суп горячий", "хлеб свежий", "воздух свежий"]:
        repl.turn(p, state)
    for _ in range(3):
        state.stats.note_correction("мнение")
    order_cooled = router.order(state)
    print("«выслушивание» ниже «применения способности»: {}".format(
        order_cooled.index("выслушивание")
        > order_cooled.index("применение способности")))

    print()
    print("=== 4. ЯРУСЫ НЕ ПРОДАЮТСЯ ===")
    print("порождение (ярус 2) ниже прямого факта (ярус 0): {}".format(
        order_cooled.index("порождение")
        > order_cooled.index("прямой факт")))

    print()
    ok = (router.order(_fresh()) == skillreg.names()
          and changed and order_cooled.index("выслушивание")
          > order_cooled.index("применение способности")
          and order_cooled.index("порождение")
          > order_cooled.index("прямой факт"))
    print("итог пробы: роутер закрыл разрыв — {} (свежая память — "
          "врождённый порядок; опыт двигает ветви внутри сегментов; "
          "остывшее вниз; ярусы вечны)".format(ok))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
