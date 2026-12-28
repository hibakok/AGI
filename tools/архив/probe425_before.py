#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проба ДО кода: ветви опыта в мышлении — глухие к опыту (этап 425).

ШАГ 5 задачи «программа пишет программы» (Наработки/ЗАДАЧА_
программы_из_программ.md): найденные способности живут в песочнице
строк и не становятся ПОЛНОЦЕННЫМИ ветвями мышления. Монтаж этапа 255
уже ставит их в состав (mount.branches), но живой замер этой пробы
показывает, что мост — ФИШКА, а ветвь:

- РАНА А (СТАТИСТИКА НЕ РАЗЛИЧАЕТ): вид ответа ветви опыта — общий
  «кирпичик» для ВСЕХ ветвей опыта: методстат копит одну кучку,
  роутер двигает одну очередь, поглощение поднимает одну толпу.
  Десять разных способностей = одна строка статистики: опыт не может
  отличить «переверни слово» от «посчитай буквы», и рост одной
  не поднимает её над другой (требование 6: саморазвитие из опыта).
- РАНА Б (МЕСТО ПОСЛЕ ДОГАДОК): ветвь опыта яруса 0 (точное
  вычисление, зелёные проверки) встаёт В ПОСЛЕДНИЙ сегмент яруса —
  а тот в порядке мышления стоит ПОСЛЕ ярусов спроса и угаданного:
  живая ветвь «переверни слово» перебирается ПОСЛЕ «порождения»
  (догадка!) и «применения способности». Инвариант «точное главнее
  угаданного» (ORDER_DOC) нарушен для ветвей опыта: точное знание
  стоит ниже догадки — каждая реплика умения платит перебором
  ВСЕГО мышления до своей ветви.
- РАНА В (ПРИЧИНА НЕ ИМЕНУЕТ): причина ответа ветви опыта —
  «мой новый кирпичик «предмет», проверен N проверками» — та же
  валюта текстов sanstext, но вид (answerkind) — общий «кирпичик»:
  ни методстат, ни склад исходов, ни поглощение не видят, КАКАЯ
  способность отвечала.

Сцены (все — живым оборотом repl.turn, ОЗУ-состояния):

- А: две способности, один вид — методстат копит одну кучку
  (счётчик «кирпичик» = сумма, отдельного счёта нет);
- Б: индекс ветви опыта в порядке мышления — после угаданного;
- В: причина ответа — вид «кирпичик», предмет не виден;
- Г: сегмент ветви опыта — последний сегмент яруса 0 (после
  «обратный факт»), сам порядок мышления — ярус 1/2 между.

Запуск:  python tools/probe425_before.py  (секунды, ОЗУ-состояние)
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checklib import repl_turn  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from agi.core import answerkind, mount, router  # noqa: E402


def _teach_reversal(state: AppState) -> None:
    """Учит способность «переверни слово» живым оборотом."""
    repl_turn("переверни слово: дом = мод, кот = ток", state)


def _use_reversal(state: AppState, times: int = 3) -> None:
    """Прогоняет применение способности живыми репликами."""
    for word in ("дом", "кот", "лес")[:times]:
        repl_turn("переверни слово " + word, state)


def main() -> int:
    """Все сцены пробы; итог — число живых ран."""
    wounds = 0

    # СЦЕНА А: две способности — один вид статистики.
    state = AppState(ram=True)
    _teach_reversal(state)
    repl_turn("заглавные или строчные: Мама = заглавные, дом = строчные",
              state)
    _use_reversal(state, times=1)
    kinds = [kind for kind in state.stats.items()]
    brick_kinds = [kind for kind in kinds
                   if "переверни" in kind or "заглавные" in kind]
    print("[А] виды методстата после двух способностей: {}".format(kinds))
    print("[А] отдельные виды способностей: {}".format(brick_kinds))
    if not brick_kinds:
        print("[А][РАНА] методстат не различает способности — одна кучка")
        wounds += 1

    # СЦЕНА Б: место ветви опыта в порядке мышления.
    state = AppState(ram=True)
    _teach_reversal(state)
    _use_reversal(state)
    order = router.order(state)
    index = order.index("переверни слово")
    ask_before = [name for name in order[:index]
                  if router.tier_of(name, state) == 1]
    print("[Б] индекс ветви «переверни слово» в порядке: {} из {}".format(
        index, len(order)))
    print("[Б] ветви яруса спроса (1), стоящие РАНЬШЕ неё: {}".format(
        ask_before))
    if ask_before:
        print("[Б][РАНА] точная ветвь опыта перебирается после "
              "спроса/выслушивания (нарушен инвариант ярусов)")
        wounds += 1

    # СЦЕНА В: причина ответа ветви опыта — вид без предмета.
    state = AppState(ram=True)
    _teach_reversal(state)
    _use_reversal(state, times=1)
    reason = state.last_reason
    kind = answerkind.kind(reason)
    print("[В] причина: {}".format(reason))
    print("[В] вид по причине: {}".format(kind))
    if "переверни" not in kind:
        print("[В][РАНА] вид ответа не называет способность")
        wounds += 1

    # СЦЕНА Г: сегмент ветви опыта — последний сегмент яруса 0.
    state = AppState(ram=True)
    _teach_reversal(state)
    _use_reversal(state)
    segments = router.segments(state)
    home = [segment for segment in segments
            if "переверни слово" in segment][0]
    print("[Г] сегмент ветви опыта: {} (ярус {})".format(
        home, router.tier_of(home[0], state)))
    print("[Г] положение сегмента: {}".format(
        segments.index(home) + 1, ))
    if "обратный факт" in home:
        print("[Г][РАНА] ветвь опыта приютилась у хвостового сегмента "
              "яруса — после ярусов спроса и догадок")
        wounds += 1

    print("\nИтог пробы: {} жив{} ран{} из 4 сцен".format(
        wounds, "ая" if wounds == 1 else "ых",
        "а" if wounds == 1 else ""))
    return wounds


if __name__ == "__main__":
    sys.exit(main())
