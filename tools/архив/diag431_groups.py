# -*- coding: utf-8 -*-
"""Диагностика этапа 431: группы поведения ЖИВЫХ батарей этапов 426–430.

Для каждой настоящей батареи проверок кузницы (stage426–430_check)
печатает: статус поиска ПОСЛЕ правки порядка гейтов и все группы
поведения (программа-представитель минимальной цены + её поведение
на пробах). Материал для честного перегона проверок «за фактом»:
какая батарея стала «парой» и КАКИЕ правды в ней спорят.

Запуск:  python tools/diag431_groups.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import repl_turn  # noqa: E402


def _groups(subject, examples):
    """Все группы поведения выживших правд: [(программа, поведение)]."""
    from agi.core import forge_rank, forge_search

    train = examples[:-1] if len(examples) >= 4 else examples
    consts = forge_search.consts_of(subject, examples)
    probes = forge_search._probes(train)
    tracks = tuple(g for g, _ in train) + tuple(probes)
    expected = [a for _, a in train]
    found = [steps for _st, steps in
             forge_search._enumerate(tracks, expected, consts,
                                     forge_search.MAX_DEPTH)
             if forge_search._verify_all(steps, examples)]
    found = [one for one in found
             if not forge_search._is_identity(one, examples)]
    groups = {}
    for steps in found:
        key = forge_search._behavior(steps, probes)
        groups.setdefault(key, []).append(steps)
    out = []
    for key, pool in groups.items():
        best = min(pool, key=lambda one: (forge_rank.cost(one), repr(one)))
        out.append((forge_search.describe(best), key))
    out.sort(key=lambda one: one[0])
    return out, probes


def _batteries():
    """Настоящие батареи кузницы из проверок этапов 426–430."""
    return [
        ("426-фильтр", "слова длиннее двух букв",
         "слова длиннее двух букв: кот сыр а банка = "
         "кот сыр банка, а кот банан = кот банан"),
        ("426-числа", "числа больше двух",
         "числа больше двух: 1 2 3 4 = 3 4, 9 1 2 = 9"),
        ("426-хвосты (пара)", "хвосты слов",
         "хвосты слов: а кот = кот, и ты = ты"),
        ("427-опора", "слова длиннее двух букв",
         "слова длиннее двух букв: кот сыр а банка = "
         "кот сыр банка, а кот банан = кот банан"),
        ("428-плоская", "слова длиннее двух букв",
         "слова длиннее двух букв: кот дом сыр = кот дом, "
         "а кот банан = кот банан"),
        ("428-предикат", "числа равные",
         "числа равные: 1 1 = да, 2 2 = да, 1 2 = нет, 3 3 = да"),
        ("428-развилка", "сумма или слитно",
         "сумма или слитно: 1 2 = 3, 4 5 = 9, "
         "кот дом = котдом, а б = аб, 2 7 = 9"),
        ("428-одна-сторона", "переверни или слей",
         "переверни или слей: кот = ток, дом кот = модток, дом = мод"),
        ("428-произведение", "произведение чисел больше двух",
         "произведение чисел больше двух: 1 4 5 = 20, 2 5 6 = 30"),
        ("431-рана", "сумма чисел",
         "сумма чисел: 1 2 3 = 6, 4 5 = 9"),
        ("431-с-парой", "сумма чисел",
         "сумма чисел: 1 2 3 = 6, 4 5 = 9, 10 20 = 30"),
        ("430-молчание", "длинные слова которые живут слитно",
         "длинные слова которые живут слитно: "
         "а кот дом = модток, и ты мы = ымыт, "
         "о сын = ныс, о кот мы = токым"),
    ]


def main() -> None:
    """Печатает вердикт и спорящие правды каждой батареи."""
    for label, subject, phrase in _batteries():
        from agi.core.state import AppState

        state = AppState(ram=True)
        answer = repl_turn(phrase, state)
        verdict = ("МОНТАЖ" if "НАШЛА" in answer else
                   "ПАРА" if "не одной" in answer else
                   "ОТКАЗ" if ("не нашла" in answer
                               or "перебрала" in answer
                               or "нечего" in answer) else "?")
        print("== {} [{}] -> {}".format(label, subject, verdict))
        examples = [tuple(p.split(" = ")) for p in
                    phrase.split(":", 1)[1].split(",")]
        groups, probes = _groups(subject, examples)
        print("   пробы: {}".format(probes))
        for name, behavior in groups[:6]:
            print("   правда: {} | {}".format(name, behavior))
        if len(groups) > 6:
            print("   ... и ещё {} групп".format(len(groups) - 6))
        print()


if __name__ == "__main__":
    main()
