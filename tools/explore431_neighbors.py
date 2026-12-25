# -*- coding: utf-8 -*-
"""Замер соседей этапа 431: вердикты всех живых батарей кузницы.

Обходит батареи кузницы из проверок этапов 426–430 (стадартные
батареи монтажа и молчаний) и печатает вердикт поиска ДО/ПОСЛЕ
правки порядка гейтов: («ок»/«пара»/«мало»/«не нашлось», число
групп поведения среди ВСЕХ выживших против групп среди
минимально-дорогих). Разница «ок -> пара» — честное проявление
лечения: замер называет каждую батарею по имени.

Запуск:  python tools/explore431_neighbors.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

# (проверки этапов зовут repl_turn из checklib; здесь обход чистым
# поиском — без оборота реплики — материал ДО/ПОСЛЕ одной валютой)


def _verdict(subject, examples):
    """Вердикт поиска + число групп поведения (все/мин-цена)."""
    from agi.core import forge_rank, forge_search

    status, payload = forge_search.find(subject, examples, skills=())
    if status != "ок" and status != "пара":
        return status, 0, 0, 0, 0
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
    all_groups = {}
    for steps in found:
        all_groups.setdefault(
            forge_search._behavior(steps, probes), []).append(steps)
    min_cost = min((forge_rank.cost(one) for one in found), default=0)
    cheap = [one for one in found
             if forge_rank.cost(one) == min_cost]
    cheap_groups = {}
    for steps in cheap:
        cheap_groups.setdefault(
            forge_search._behavior(steps, probes), []).append(steps)
    if status == "ок":
        return "ок", len(all_groups), len(found), len(cheap_groups), \
            len(cheap)
    count, names = payload
    return "пара", len(all_groups), len(found), len(cheap_groups), count


def _batteries():
    """Живые батареи кузницы этапов 426–430 (из проверок этапов)."""
    return [
        # stage426_check: монтаж фильтра/карты/свёртки (4 пары, held-out)
        ("слова длиннее двух букв",
         [("кот дом страница", "страница"), ("а б слон", "слон"),
          ("мэр дым стол", "стол"), ("мыowl тут", "мыowl")]),
        ("длины слов",
         [("кот дом", "3 3"), ("а слон", "1 4"),
          ("мы owl", "2 3"), ("мэр стол", "3 4")]),
        ("числа больше двух",
         [("1 2 3 4", "3 4"), ("5 6", "6"),
          ("9 1", "9"), ("0 3 7", "3 7")]),
        # этап 431: рана — ложная способность на тонком материале
        ("сумма чисел",
         [("1 2 3", "6"), ("4 5", "9")]),
        ("сумма чисел",
         [("1 2 3", "6"), ("4 5", "9"), ("10 20", "30")]),
        # stage427: бутстрап (каскад умений)
        ("буквы которые живут тут гласные",
         [("кот", "1"), ("дом", "1"), ("сон", "1"), ("мимо", "2")]),
        ("слова которые длиннее буквы живут",
         [("а кот", "кот"), ("и ты мы", "ты мы"), ("о а дом", "дом")]),
        # stage430: молчание, раскрываемое ростом
        ("длинные слова которые живут слитно",
         [("а кот дом", "модток"), ("и ты мы", "ымыт"),
          ("о сын", "ныс"), ("о кот мы", "токым")]),
        # stage428: развилка (судья число_ли) — стороны плоским поиском
        ("сумма или слитно",
         [("1 2", "3"), ("кот дом", "котдом"),
          ("5 5", "10"), ("мэр дым", "мэрдым")]),
        ("сумма или слитно",
         [("1 2", "3"), ("кот дом", "котдом"), ("12 3", "15"),
          ("5 5", "10"), ("мэр дым", "мэрдым")]),
    ]


def main() -> None:
    """Печатает таблицу вердиктов (ДО правки — материал перегона)."""
    for subject, examples in _batteries():
        status, groups, found, cheap_groups, payload = _verdict(
            subject, examples)
        print("{!r}: {} | выживших {}, групп поведения всех {}, "
              "групп мин-цены {}".format(
                  subject, status, found, groups, cheap_groups))
        if status == "пара":
            print("   (пара: групп названо {})".format(payload))
        if status == "ок" and groups > 1:
            print("   !!! монтирует при {} живых правдах — РАНА".format(
                groups))


if __name__ == "__main__":
    main()
