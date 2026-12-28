#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""РАЗВЕДКА 474: подбор батареи «цифр больших первой», убивающей
все фантомы (герпометрический перебор 3-значных входов).

Фантомы, измеренные в живых прогонах (каждый — реальный выживший
поиска на прежних материалах):

1. статическая константа: числа -> больше k -> сумма;
2. срез хвоста: числа -> с_конца 2 -> больше k -> сумма;
3. чётный круговорот: числа -> нечётные -> к_строке -> тело
   (живёт, только если ВСЕ входы-токены нечётные);
4. суффикс уникальные: тело -> к_строке -> уникальные (живёт,
   если ни один ответ без повторов цифр);
5. суффикс чётные: тело -> к_строке -> числа -> чётные (живёт,
   если все ответы чётные);
6. прибавить 54 (54 = ord('6') из пула выросшего языка) ->
   к_строке -> сумма_цифр (живёт, если все ответы < 18:
   a + 54 сохраняет сумму цифр только у маленьких a).

Батарея честна, если: правда жива на всех примерах, каждый фантом
мёртв ХОТЯ БЫ НА ОДНОМ обучающем примере (train = все, кроме
последнего), ответы различны. Свежая пара — той же правдой.
"""
from __future__ import annotations


from typing import List, Tuple


def truth(n: str) -> int:
    digits = [int(ch) for ch in n]
    return sum(d for d in digits if d > digits[0])


def phantom_static(n: str, k: int) -> int:
    digits = [int(ch) for ch in n]
    out = [d for d in digits if d > k]
    return sum(out) if out else None


def phantom_tail(n: str, k: int) -> int:
    digits = [int(ch) for ch in n]
    tail = digits[-2:]
    out = [d for d in tail if d > k]
    return sum(out) if out else None


def pool_of(battery: List[Tuple[str, int]]) -> set:
    """Пул констант поиска: токены-числа, цифры, 1..3, ord-символы."""
    out = {1, 2, 3}
    for n, _a in battery:
        out.add(int(n))
        out.update(int(ch) for ch in n)
        out.update(ord(ch) for ch in n)
    for _n, a in battery:
        out.update(int(ch) for ch in str(a))
    return out


def battery_ok(battery: List[Tuple[str, int]]) -> bool:
    answers = [a for _n, a in battery]
    if len(set(answers)) < 2 or len(set(n for n, _ in battery)) < 4:
        return False
    train = battery[:-1]
    pool = pool_of(battery)
    # правда жива и различима
    for n, a in battery:
        if truth(n) != a:
            return False
    # фантомы мертвы на train
    for k in pool:
        if all(phantom_static(n, k) == a for n, a in train):
            return False
        if all(phantom_tail(n, k) == a for n, a in train):
            return False
    if all(int(n) % 2 == 1 for n, _ in train):
        return False  # чётный круговорот жив
    if all(len(set(str(a))) == len(str(a)) for _n, a in train):
        return False  # суффикс уникальные жив
    if all(a % 2 == 0 for _n, a in train):
        return False  # суффикс чётные жив
    if all(a < 18 for _n, a in train):
        return False  # прибавить 54 -> сумма_цифр жив
    return True


def main() -> int:
    import random

    numbers = [str(100 * h + 10 * t + u)
               for h in range(1, 10)
               for t in range(10)
               for u in range(10)]
    # правда обязана быть живой (непустой отбор)
    alive = [n for n in numbers
             if any(int(ch) > int(n[0]) for ch in n)]
    rng = random.Random(474)
    found = 0
    for _attempt in range(400000):
        quad = rng.sample(alive, 4)
        battery = [(n, truth(n)) for n in quad]
        if battery_ok(battery):
            print("БАТАРЕЯ:", ", ".join(
                "{} = {}".format(n, a) for n, a in battery))
            found += 1
            if found >= 8:
                break
    print("найдено:", found)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
