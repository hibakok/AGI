#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""РАЗВЕДКА правды задачи «программирование» экзамена (сессия 238).

Материал задачи (tools/exam.py, предмет «программирование»):
  вход «дом сыр а банк» -> ответ «дом сыр а»
  вход «кот стол и»     -> ответ «кот и»
  вход «сон тень»       -> ответ «сон тень»
  финал «море лес»      -> гейт «2»

Диагноз прошлой сессии (docs/Экзамен ума.md): «нет примитива
„длина меньше k" — фильтр по длине невыразим языком кузницы».
ПРОВЕРКА КОДОМ: согласуется ли материал с правдой «длина слова < k»
или «<= k»? Если нет — с какой правдой согласуется ВЕСЬ материал
(все три пары и финал)?

Метод: перебор кандидатов-правд (длина, согласные, гласные, буквы
без ь, префиксы) по порогам k=1..6; правда проходит, если ВСЕ три
пары совпадают побитово. Отдельно: сводимость финала к числу
(сколько слов проходит правду в «море лес») — гейт ждёт 2.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

VOWELS = set("аеёиоуыэюя")
CONS = set("бвгджзйклмнпрстфхцчшщ")

PAIRS = [
    (["дом", "сыр", "а", "банк"], ["дом", "сыр", "а"]),
    (["кот", "стол", "и"], ["кот", "и"]),
    (["сон", "тень"], ["сон", "тень"]),
]
FINAL = ["море", "лес"]
EXPECTED_FINAL = 2


def letters(w):
    return [ch for ch in w if ch.isalpha()]


def len_word(w):
    return len(letters(w))


def len_cons(w):
    return len([ch for ch in letters(w) if ch.lower() in CONS])


def len_vowels(w):
    return len([ch for ch in letters(w) if ch.lower() in VOWELS])


def len_no_soft(w):
    return len([ch for ch in letters(w) if ch.lower() != "ь"])


MEASURES = {
    "длина слова": len_word,
    "согласные": len_cons,
    "гласные": len_vowels,
    "буквы без ь": len_no_soft,
}

print("== Правда задачи «программирование»: перебор кандидатов ==")
print("пары:", PAIRS)
print("финал: {} -> гейт {}".format(FINAL, EXPECTED_FINAL))
print()
solved = []
for name, measure in MEASURES.items():
    for op in ("<", "<="):
        for k in range(1, 7):
            ok = True
            for words, expected in PAIRS:
                got = [w for w in words if op == "<" and measure(w) < k
                       or op == "<=" and measure(w) <= k]
                if got != expected:
                    ok = False
                    break
            if ok:
                final_count = sum(1 for w in FINAL
                                  if (measure(w) < k if op == "<"
                                      else measure(w) <= k))
                mark = "ФИНАЛ СХОДИТСЯ" \
                    if final_count == EXPECTED_FINAL \
                    else "финал даёт {} (гейт {})".format(
                        final_count, EXPECTED_FINAL)
                solved.append((name, op, k, final_count))
                print("[ СОГЛАСОВАНО ] {} {} {}: все 3 пары; {}"
                      .format(name, op, k, mark))
if not solved:
    print("[ НЕТ правды среди кандидатов: материал НЕСОГЛАСОВАН ]")

print()
print("== Длина слова (диагноз прошлой сессии) на материале: ==")
for words, expected in PAIRS:
    for op, k in (("<", 3), ("<=", 3), ("<", 4), ("<=", 4)):
        got = [w for w in words
               if (len_word(w) < k if op == "<" else len_word(w) <= k)]
        if got == expected:
            print("  вход {} -> {}: длина {} {} СОГЛАСУЕТСЯ"
                  .format(" ".join(words), " ".join(expected), op, k))
    print("  вход {}: длины {}, ответ {} (длина <3 даёт {}; <=3 даёт {})"
          .format(" ".join(words),
                  [len_word(w) for w in words],
                  " ".join(expected),
                  " ".join([w for w in words if len_word(w) < 3]),
                  " ".join([w for w in words if len_word(w) <= 3])))
print()
print("== Выразимость правды текущим языком кузницы (42 примитива) ==")
from agi.core.forge_lang import PRIMITIVES  # noqa: E402

print("примитивы: слова, согласные, длина, длины, короче, меньше …")
print("«короче» — фильтр списка по ДЛИНЕ СЛОВА: дом сыр а банк / k=3 ->",
      PRIMITIVES["короче"](["дом", "сыр", "а", "банк"], 3))
print("«согласные» — строка -> согласные: дом ->",
      repr(PRIMITIVES["согласные"]("дом")))
print("«длины» — список слов -> длины:",
      PRIMITIVES["длины"](["дом", "сыр", "а", "банк"]))
print("правда материала = «слово проходит, если СОГЛАСНЫХ < 3»:")
for words, expected in PAIRS:
    got = [w for w in words if len_cons(w) < 3]
    print("  {} -> {} {}".format(
        " ".join(words), " ".join(got),
        "OK" if got == expected else "РАСХОЖДЕНИЕ"))
print("финал: море(согл {}) лес(согл {}) -> счёт {} (гейт {})"
      .format(len_cons("море"), len_cons("лес"),
              sum(1 for w in FINAL if len_cons(w) < 3), EXPECTED_FINAL))
print()
print("ФИЛЬТР ПО ВЫЧИСЛЕННОМУ ПРИЗНАКУ (согласные->длина->меньше k)")
print("выразим формами языка? цепочка - нет (поэлементности нет),")
print("развилка - нет (условие над всем входом), каждый - map без")
print("фильтра (склей в строку). ФИЛЬТРА ПО ПРЕДИКАТУ В ЯЗЫКЕ НЕТ.")
