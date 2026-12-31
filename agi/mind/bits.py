# -*- coding: utf-8 -*-
"""Разреженные гиперразмерные коды на больших целых Python.

Код — большое целое число (битовая маска): единица в разряде i означает, что
компонент i активен. В коде одного предмета из D = 16384 разрядов активны
K = 64 (0,4 %). Случайные коды почти не пересекаются (в среднем 0,25 общего
разряда), поэтому похожесть двух кодов измеряется числом общих разрядов.

Кирпичики (вход -> выход):
- sparse(seed) -> код: K случайных разрядов, детерминированных по семени;
- bitlist(code) -> список номеров активных разрядов;
- thin(code, k) -> код из k разрядов кода code, выбранных случайно и стабильно;
- bind(a, b) -> связка «роль со значением» (исключающее ИЛИ); повторное
  связывание с той же ролью возвращает исходное значение: bind(bind(a, b), b) == a;
- rotate(code, shift) -> тот же код, сдвинутый на shift разрядов по кругу
  (позиция в последовательности или момент времени);
- overlap(a, b) -> число общих разрядов; similar(a, b) -> похожесть от 0 до 1;
- majority(codes, theta) -> разряды, встречающиеся не меньше чем в theta кодах
  (среднее многих кодов — прототип); bundle(codes, k) -> прототип до k разрядов;
- merge(old, new, k, alpha) -> прототип, сдвинутый к new на долю (1 - alpha);
- cleanup(pattern, codes) -> номер кода в списке, ближайший к образцу.

Быстродействие: все операции — поразрядные действия над большими целыми, они
выполняются ядром Python со скоростью C; цикл Python нужен только там, где
перебираются отдельные разряды.
"""
from __future__ import annotations

import math
import random
from typing import Iterable, List, Sequence, Tuple

D = 16384          # размерность пространства кодов (число разрядов)
K = 64             # сколько разрядов активно в коде одного предмета
_MASK = (1 << D) - 1

if hasattr(int, "bit_count"):          # Python 3.10+
    def popcount(code: int) -> int:
        """Число активных разрядов кода."""
        return code.bit_count()
else:                                  # Python 3.8–3.9
    def popcount(code: int) -> int:
        """Число активных разрядов кода (медленная, но верная замена)."""
        return bin(code).count("1")


def sparse(seed: int, k: int = K, d: int = D) -> int:
    """Код из k случайных разрядов, детерминированный по целому семени."""
    rng = random.Random(seed)
    picks = set()
    while len(picks) < k:
        picks.add(rng.randrange(d))
    code = 0
    for p in picks:
        code |= 1 << p
    return code


def bitlist(code: int) -> List[int]:
    """Номера активных разрядов кода (возрастание)."""
    out = []
    while code:
        low = code & -code
        out.append(low.bit_length() - 1)
        code ^= low
    return out


def thin(code: int, k: int) -> int:
    """Оставить k разрядов кода; выбор случаен, но стабилен для этого кода."""
    if popcount(code) <= k:
        return code
    keep = random.Random(code).sample(bitlist(code), k)
    out = 0
    for p in keep:
        out |= 1 << p
    return out


def bind(a: int, b: int) -> int:
    """Связать два кода (роль со значением). Обратимо: bind(bind(a, b), b) == a."""
    return a ^ b


def rotate(code: int, shift: int, d: int = D) -> int:
    """Циклический сдвиг кода на shift разрядов (позиция или момент времени)."""
    shift %= d
    if shift == 0:
        return code
    return ((code << shift) | (code >> (d - shift))) & ((1 << d) - 1)


def overlap(a: int, b: int) -> int:
    """Число общих разрядов двух кодов — базовая мера похожести."""
    return popcount(a & b)


def similar(a: int, b: int) -> float:
    """Похожесть кодов от 0 до 1 (косинусная мера для двоичных кодов)."""
    na, nb = popcount(a), popcount(b)
    if not na or not nb:
        return 0.0
    return overlap(a, b) / math.sqrt(na * nb)


def majority(codes: Iterable[int], theta: int) -> int:
    """Разряды, встречающиеся не меньше чем в theta кодах (прототип набора)."""
    counts = {}
    for code in codes:
        while code:
            low = code & -code
            code ^= low
            counts[low] = counts.get(low, 0) + 1
    out = 0
    for low, n in counts.items():
        if n >= theta:
            out |= low
    return out


def bundle(codes: Iterable[int], k: int = 2 * K, theta: int = 1) -> int:
    """Прототип набора кодов, прореженный до k разрядов."""
    return thin(majority(codes, theta), k)


_RNG = random.Random(17)


def merge(old: int, new: int, k: int = K, alpha: float = 0.75) -> int:
    """Сдвинуть прототип old к коду new: общие разряды остаются; из прочих
    примерно три четверти берётся из old и одна — из new (alpha = 0,75).
    Все операции поразрядные, цикла по разрядам нет."""
    both = old & new
    a, b, c, d = (_RNG.getrandbits(D) for _ in range(4))
    out = both | (old & ~both & (a | b)) | (new & ~both & (c & d))
    if popcount(out) > k + 8:
        out = thin(out, k)
    return out


def cleanup(pattern: int, codes: Sequence[int]) -> Tuple[int, float]:
    """Найти в списке кодов ближайший к образцу. Возврат (номер, похожесть);
    для пустого списка — (-1, 0.0)."""
    best, score = -1, 0.0
    for i, code in enumerate(codes):
        s = similar(pattern, code)
        if s > score:
            best, score = i, s
    return best, score
