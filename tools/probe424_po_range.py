# -*- coding: utf-8 -*-
"""Зонд сессии 222: сверка «по N» против диапазона «с A по B».

Проверяет лечение po_checked (фильтр: «по N» — отдельное слово
«по» + число ЗА ним, а не любое «по» в предмете) на двух живых
сценах:
- 334-А «вырежи из каждого слова с 2 по 4» — диапазон, НЕ группы:
  po_checked обязан молчать, карта «карта слово срез символ 2 4
  пробел» живёт;
- 338-граница «растяни запятыми по 3» — группы по 3: po_checked
  обязан стрелять (ложная «голова 3» отвергнута — честный отказ).

Зонд — инструмент мастерской (tools/), не часть программы.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core import mind  # noqa: E402
from agi.core.state import AppState  # noqa: E402


def _po_group_named(subject: str) -> bool:
    """Есть ли в предмете ГРУППЫ «по N»: слово «по» + число ЗА ним.

    Диапазон «с 2 по 4» исключён: слово «с» / число ПЕРЕД «по»
    (граница диапазона, не размер группы). Число-слово («по три»)
    пока не ловится — материал будущих проб.
    """
    words = [one.rstrip(",;.") for one in subject.split()]
    for i, word in enumerate(words):
        if word.lower() != "по" or i + 1 >= len(words):
            continue
        if not words[i + 1].isdigit():
            continue  # за «по» не число — не размер группы
        before = words[i - 1].lower() if i > 0 else ""
        if before == "с" or before.isdigit():
            continue  # «с N по M» — диапазон среза, не группы
        return True
    return False


def main() -> None:
    # 1) Диапазон «с 2 по 4» — не группы: фильтр должен пропустить.
    subject_range = "вырежи из каждого слова с 2 по 4"
    print("диапазон «с 2 по 4» — группы названы:", _po_group_named(subject_range))

    # 2) Группы «по 3» — фильтр должен стрелять.
    subject_groups = "растяни запятыми по 3"
    print("группы «по 3» — группы названы:", _po_group_named(subject_groups))

    # 3) Живая сцена 334-А с текущим кодом (до лечения — красная).
    state = AppState(ram=True)
    r = mind.think("вырежи из каждого слова с 2 по 4: "
                   "паровоз молоко = аро оло, дорога берлога = оро ерл",
                   state)
    print("334-А до лечения, НАШЛА:", "НАШЛА" in r, "|", r[:110])


if __name__ == "__main__":
    main()
