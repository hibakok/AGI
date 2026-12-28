# -*- coding: utf-8 -*-
r"""ЖИВАЯ ПРОБА 399 (дополнение) — КОНТРАСТНАЯ ПАРА: ЧТО ИМЕННО
ДОЛЖЕН ЛОВИТЬ ГЕЙТ (замер ПО КОДУ, сцена Б основной пробы).

Замер основной пробы: вырожденные примеры «8 3 = 2, 12 5 = 2»
проходят ДВЕ программы («остаток чисел», «частное чисел» —
8 mod 3 = 12 mod 5 = 8 // 3 = 12 // 5 = 2; сцена А нашла
«остаток» — алфавит раньше). Обе — совпадение, не смысл:
на контрастном вопросе «дом и лес» (правда смысла 3) обе
молчат (None).

ИДЕЯ ГЕЙТА: пусть ПОИСК сам строит контрастную пару — меняет
форму входа (пробные вопросы) и смотрит, ОТЛИЧАЕТСЯ ли ответ
кандидата от ответа остального словаря. Если на контрасте
кандидат одинок (все прочие молчат) — это может быть и правда
(«число слов» на «дом и лес» — 3, никто другой так не отвечает),
и ложь («остаток» на «дом и лес» — молчит). Различить их ДО
принятия может только ПРИМЕР ЧЕЛОВЕКА.

Честная же роль гейта — ДРУГАЯ: не угадывать смысл, а НЕ
ПРИНИМАТЬ вырожденные примеры как знание. Примеры все одной
формы (числа)? Любая программа по ним — совпадение, не смысл:
поиск честно просит ПРИМЕР-СЛОВО (в ответе называет, ЧТО
дать). Это и есть шаг 1 задачи: гейт разнообразия примеров.

Запуск: python tools/probe399b_before.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "tools"))

from agi.core import synthesis, synbricks  # noqa: E402

# Формы входа: числа-слова / слова-буквы / пустота — по форме
# входа видно, вырождена ли батарея примеров.
DEGENERATE = [("8 3", "2"), ("12 5", "2"), ("10 4", "2")]
HONEST = [("мама мыла раму", "3"), ("кот", "1"), ("дом и лес", "3")]


def scene_forms() -> None:
    """Форма входа: чем отличаются вырожденная и честная батареи."""
    print("ФОРМА ВХОДОВ")
    for name, examples in (("вырожденная", DEGENERATE),
                          ("честная", HONEST)):
        forms = [has_digits(given) for given, _ in examples]
        print("  {:12s}: цифры в {} из {} входов".format(
            name, sum(forms), len(forms)))


def has_digits(text: str) -> bool:
    """Правда ли, что во входе есть цифры (форма «числа»)."""
    return any(ch.isdigit() for ch in text)


def scene_alphabet() -> None:
    """Порядок перебора: почему находится «остаток», а не «число слов»."""
    names = sorted(synthesis.vocabulary.__self__ if False else [])
    bricks = sorted(synbricks.BRICKS)
    both = [n for n in bricks
           if synthesis._apply((n,), "8 3") == "2"
           and synthesis._apply((n,), "12 5") == "2"]
    print("  программ-кандидатов на вырожденной паре: {}".format(both))
    print("  первым в алфавите стоит: {} — его и возвращает поиск".format(
        both[0] if both else None))
    print("  порядок всех: {}".format(", ".join(bricks[:8])))


def scene_cost() -> None:
    """Цена различения форм: сколько стоит проверка формы входов."""
    import time

    started = time.monotonic()
    for _ in range(100):
        for name in synbricks.BRICKS:
            synthesis._apply((name,), "дом и лес")
    print("  100 x {} применений: {:.3f} с".format(
        len(synbricks.BRICKS), time.monotonic() - started))


def main() -> int:
    scene_forms()
    print()
    scene_alphabet()
    print()
    scene_cost()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
